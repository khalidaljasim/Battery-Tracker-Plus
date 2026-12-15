import unittest
from btr_dev.notifications import settings,periodic,abnormal,restore_state

class NotificationTests(unittest.TestCase):
    def test_periodic_strict_interval_and_status(self):
        cfg=settings(daily_enabled=True)
        for status in (0,1,2):
            events,state=periodic(cfg,{},0,status,13.2,1000)
            self.assertEqual(len(events),1)
            self.assertEqual(events[0]['status_raw'],status)
            self.assertEqual(periodic(cfg,state,50,status,13.2,33400)[0],[])
            self.assertEqual(len(periodic(cfg,state,50,status,13.2,33401)[0]),1)
        for soc,status in ((-1,1),(101,1),(50,3),(50,True),(None,1)):
            self.assertEqual(periodic(cfg,{},soc,status,13,1000)[0],[])
        self.assertEqual(periodic(cfg,{},50,1,13,1000,soc_alarm=True)[0],[])
    def test_abnormal_exact_voltage_and_status(self):
        cfg=settings(abnormal_enabled=True,abnormal_hours=1)
        for v,s in ((5.99,2),(18.01,2),(10,1),(10,0),(10,True),(float('nan'),2)):
            self.assertEqual(abnormal(cfg,{},dict(status_raw=s,voltage_v=v,timestamp_raw=1),1000)[0],[])
        for v in (6,18):
            self.assertEqual(len(abnormal(cfg,{},dict(status_raw=2,voltage_v=v,timestamp_raw=1),1000)[0]),1)
        sample=dict(status_raw=2,voltage_v=6.01,timestamp_raw=1)
        e,h=abnormal(cfg,{},sample,1000)
        self.assertEqual(len(e),1)
        self.assertEqual(abnormal(cfg,h,sample,5000)[0],[])
        e,h=abnormal(cfg,h,{**sample,'timestamp_raw':2},4600)
        self.assertEqual(e,[])
        self.assertEqual(abnormal(cfg,h,{**sample,'timestamp_raw':2},4601)[0],[])
        e,h=abnormal(cfg,h,{**sample,'timestamp_raw':3},4601)
        self.assertEqual(len(e),1)
        self.assertEqual(restore_state(h),h)
    def test_defaults_and_validation(self):
        cfg=settings()
        self.assertEqual(cfg['daily_hours'],9)
        self.assertEqual(cfg['abnormal_hours'],9)
        self.assertEqual(periodic(cfg,{},50,1,13,1000)[0],[])
        for h in (0,2,25,True,9.0):
            with self.assertRaises(ValueError):settings(daily_hours=h)

    def test_scheduled_crank_opt_in(self):
        self.assertFalse(settings()['scheduled_crank_enabled'])
        self.assertTrue(settings(abnormal_enabled=True,scheduled_crank_enabled=True)['scheduled_crank_enabled'])
        with self.assertRaises(ValueError): settings(scheduled_crank_enabled=True)
        with self.assertRaises(ValueError): settings(abnormal_enabled=True,scheduled_crank_enabled=1)
