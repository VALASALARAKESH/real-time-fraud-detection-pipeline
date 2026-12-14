import unittest, tempfile
from pathlib import Path
from src.scoring import DecisionStore

class TestScoring(unittest.TestCase):
    def setUp(self):
        self.s=DecisionStore(); self.t={'transaction_id':'demo-1','amount_minor':1000,'currency':'USD'}
        self.f={'fresh':True,'version':'f1'}
        self.m=lambda t,f:{'version':'mock','verdict':'LOW'}
        self.p=lambda t:'PASS'
    def tearDown(self): self.s.close()
    def decide(self, **kw):
        return self.s.decide(kw.get('t',self.t),kw.get('f',self.f),kw.get('m',self.m),kw.get('p',self.p))
    def test_low(self): self.assertEqual(self.decide()['decision'],'APPROVE')
    def test_block_before_model(self):
        def never(*a): self.fail('model must not be called')
        self.assertEqual(self.decide(p=lambda t:'BLOCK',m=never)['decision'],'DECLINE')
    def test_stale(self): self.assertEqual(self.decide(f={'fresh':False})['decision'],'REVIEW')
    def test_missing(self): self.assertEqual(self.decide(f=None)['decision'],'REVIEW')
    def test_timeout(self):
        def timeout(*a): raise TimeoutError()
        self.assertEqual(self.decide(m=timeout)['decision'],'REVIEW')
    def test_policy_unavailable(self): self.assertEqual(self.decide(p=lambda t:None)['decision'],'REVIEW')
    def test_retry(self):
        a=self.decide(); b=self.decide(p=lambda t:'BLOCK'); self.assertEqual(a,b)
        self.assertEqual(self.s.db.execute('SELECT COUNT(*) FROM outbox').fetchone()[0],1)
    def test_conflict(self):
        self.decide()
        with self.assertRaises(ValueError): self.decide(t=dict(self.t,amount_minor=999))
    def test_atomic_rollback(self):
        self.s.db.execute("CREATE TRIGGER fail_outbox BEFORE INSERT ON outbox BEGIN SELECT RAISE(ABORT,'simulated failure'); END;")
        import sqlite3
        with self.assertRaises(sqlite3.IntegrityError): self.decide()
        self.assertEqual(self.s.db.execute('SELECT COUNT(*) FROM decisions').fetchone()[0],0)
    def test_restart(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'demo.db'; s=DecisionStore(path)
            a=s.decide(self.t,self.f,self.m,self.p); s.close(); s=DecisionStore(path)
            self.assertEqual(a,s.decide(self.t,None,self.m,self.p)); s.close()
    def test_bad_amount(self):
        with self.assertRaises(ValueError): self.decide(t=dict(self.t,amount_minor=-1))
    def test_invalid_model_verdict(self): self.assertEqual(self.decide(m=lambda t,f:{'version':'mock','verdict':'INVALID'})['decision'],'REVIEW')

if __name__=='__main__': unittest.main()
