import unittest
from dataclasses import replace
from greencluster.core import *
from greencluster.scenario import synthetic
from greencluster.telemetry import integrate_samples

class SchedulerTests(unittest.TestCase):
    def setUp(self):
        self.gpu=GPU('g','kind',24,1,100,1,'r')
        self.trace=CarbonTrace({'r':[500,100,300,300]},{'r':[100,500,300,300]})
    def test_integration(self):
        self.assertAlmostEqual(self.trace.integrate('r',.5,1.5,.1),30)
    def test_carbon_delay(self):
        j=Job('j',0,3,1,8)
        p,_=schedule([self.gpu],[j],self.trace,'carbon'); self.assertEqual(p[0].start,1)
        self.assertAlmostEqual(p[0].forecast_carbon_g,10); self.assertAlmostEqual(p[0].actual_carbon_g,50)
    def test_no_future_actual_leakage(self):
        jobs=[Job('j',0,3,1,8)]
        p,_=schedule([self.gpu],jobs,self.trace,'greencluster')
        other=CarbonTrace(self.trace.forecast,{'r':[999,1,999,1]})
        q,_=schedule([self.gpu],jobs,other,'greencluster')
        self.assertEqual((p[0].gpu_id,p[0].start),(q[0].gpu_id,q[0].start))
    def test_budget_crossing(self):
        p,r=schedule([self.gpu],[Job('j',0,2,1,8,max_carbon_g=30)],self.trace,'fifo')
        self.assertFalse(r); self.assertAlmostEqual(p[0].start,.5)
    def test_memory_and_cost_constraints(self):
        jobs=[Job('memory',0,3,1,25),Job('cost',0,3,1,8,max_cost_usd=.2)]
        p,r=schedule([self.gpu],jobs,self.trace); self.assertEqual(len(r),2); self.assertFalse(p)
    def test_gap_backfill(self):
        jobs=[Job('a',0,3,1,8),Job('b',.1,.9,.5,8)]
        p,r=schedule([self.gpu],jobs,self.trace,'carbon'); self.assertFalse(r); self.assertLessEqual(p[1].end,p[0].start)
    def test_profile_override(self):
        j=Job('j',0,3,1,8,profiles={'kind':{'runtime_hours':.5,'power_w':200}})
        p,_=schedule([self.gpu],[j],self.trace,'fastest'); self.assertAlmostEqual(p[0].end,.5); self.assertAlmostEqual(p[0].energy_kwh,.1)
    def test_all_policies_invariants(self):
        g,j,t=synthetic(42,100); jobs={x.id:x for x in j}; gpu={x.id:x for x in g}
        for policy in POLICIES:
            with self.subTest(policy=policy):
                p,r=schedule(g,j,t,policy); self.assertEqual(len(p)+len(r),len(j)); self.assertEqual(len({x.job_id for x in p}),len(p))
                for x in p:
                    self.assertGreaterEqual(x.start+EPS,jobs[x.job_id].arrival); self.assertLessEqual(x.end,jobs[x.job_id].deadline+EPS); self.assertGreaterEqual(gpu[x.gpu_id].memory_gb,jobs[x.job_id].memory_gb)
                for a in g:
                    seq=sorted((x for x in p if x.gpu_id==a.id),key=lambda x:x.start)
                    self.assertTrue(all(x.end<=y.start+EPS for x,y in zip(seq,seq[1:])))
    def test_sampling_integration(self):
        self.assertAlmostEqual(integrate_samples([{'seconds':0,'power_w':100},{'seconds':3600,'power_w':300}]),.2)
    def test_bad_inputs(self):
        with self.assertRaises(ValueError): schedule([self.gpu],[Job('j',0,1,-1,8)],self.trace)
        with self.assertRaises(ValueError): Weights(0,0,0,0)

if __name__=='__main__': unittest.main()
