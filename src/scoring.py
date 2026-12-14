"""Local educational decision protocol. No real payments, model or fraud thresholds."""
import json
import sqlite3
from pathlib import Path

class DecisionStore:
    def __init__(self, path=':memory:'):
        self.db = sqlite3.connect(path)
        self.db.executescript('''CREATE TABLE IF NOT EXISTS decisions (
            transaction_id TEXT PRIMARY KEY, request TEXT NOT NULL, result TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS outbox (event_id TEXT PRIMARY KEY, payload TEXT NOT NULL);''')

    def decide(self, transaction, features, model, policy):
        """Adapters return synthetic verdicts, not estimated fraud probabilities.
        SQLite serializes local writes; a production design needs a bounded durable commit.
        """
        tid = transaction['transaction_id']
        if not isinstance(tid, str) or not tid.strip():
            raise ValueError('Missing transaction identifier')
        if type(transaction['amount_minor']) is not int or transaction['amount_minor'] <= 0:
            raise ValueError('Positive integer minor-unit amount required')
        request = json.dumps(transaction, sort_keys=True, separators=(',', ':'))
        self.db.execute('BEGIN IMMEDIATE')
        try:
            old = self.db.execute('SELECT request,result FROM decisions WHERE transaction_id=?',(tid,)).fetchone()
            if old:
                if old[0] != request:
                    raise ValueError('Conflicting transaction identifier')
                self.db.commit()
                return json.loads(old[1])
            verdict = policy(transaction)
            model_version = None
            feature_version = None
            if verdict == 'BLOCK':
                decision, reason = 'DECLINE', 'DEMO_POLICY_BLOCK'
            elif verdict != 'PASS':
                decision, reason = 'REVIEW', 'POLICY_UNAVAILABLE_OR_REVIEW'
            elif not features or features.get('fresh') is not True or not features.get('version'):
                decision, reason = 'REVIEW', 'FEATURES_UNAVAILABLE_OR_STALE'
            else:
                feature_version = features['version']
                try:
                    output = model(transaction, features)
                    model_version = output['version']
                    decision = {'LOW':'APPROVE','UNCERTAIN':'REVIEW','HIGH':'DECLINE'}[output['verdict']]
                    reason = 'DEMO_MODEL_VERDICT'
                except (TimeoutError, ConnectionError, KeyError, TypeError):
                    decision, reason = 'REVIEW', 'MODEL_UNAVAILABLE'
                    model_version = None
            result = dict(transaction_id=tid, decision=decision, reason=reason,
                          policy_version='demo-v1', feature_version=feature_version,
                          model_version=model_version, demo=True)
            payload = json.dumps(result, sort_keys=True)
            self.db.execute('INSERT INTO decisions VALUES (?,?,?)',(tid,request,payload))
            self.db.execute('INSERT INTO outbox VALUES (?,?)',(tid,payload))
            self.db.commit()
            return result
        except BaseException:
            self.db.rollback()
            raise

    def close(self):
        self.db.close()


def run_demo(path):
    store = DecisionStore()
    try:
        output = []
        for line in Path(path).read_text().splitlines():
            row = json.loads(line)
            def model(t,f):
                if row['model_verdict'] == 'TIMEOUT':
                    raise TimeoutError('simulated timeout')
                return {'version':'mock-v1','verdict':row['model_verdict']}
            output.append(store.decide(row['transaction'],row['features'],model,lambda t:row['policy_verdict']))
        return {'responses':output,'unique_decisions':store.db.execute('SELECT COUNT(*) FROM decisions').fetchone()[0],
                'outbox_rows':store.db.execute('SELECT COUNT(*) FROM outbox').fetchone()[0]}
    finally:
        store.close()

if __name__ == '__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input'); p.add_argument('--output')
    args=p.parse_args(); text=json.dumps(run_demo(args.input),indent=2)+'\n'
    if args.output: Path(args.output).write_text(text)
    else: print(text,end='')
