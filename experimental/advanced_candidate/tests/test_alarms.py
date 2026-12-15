import unittest
from btr_dev.alarms import validate_settings,evaluate
class AlarmTests(unittest.TestCase):
    def test_cooldown_rearm(self):
        s=validate_settings(True,[60,80])
        e,h=evaluate(s,{},60,1000)
        self.assertEqual(len(e),1)
        self.assertEqual(e[0]['threshold_percent'],60)
        self.assertEqual(e[0]['coalesced_thresholds_percent'],[60,80])
        e,h=evaluate(s,h,90,1010)
        self.assertEqual(e,[])
        e,h=evaluate(s,h,60,1299)
        self.assertEqual(e,[])
        e,h=evaluate(s,h,60,1300)
        self.assertEqual(e,[])
        e,h=evaluate(s,h,60,1301)
        self.assertEqual(len(e),1)
        self.assertEqual(e[0]['threshold_percent'],60)
        self.assertEqual(e[0]['coalesced_thresholds_percent'],[60,80])
    def test_invalid(self):
        for pair in ([80,60],[60,60],[False,80],[60,101]):
            with self.assertRaises(ValueError): validate_settings(True,pair)
        s=validate_settings(True,[60,80])
        for value in (None,True,0,101,-1,float('nan')):
            self.assertEqual(evaluate(s,{},value,1000),([] ,{}))

    def test_upper_then_lower_escalation(self):
        s=validate_settings(True,[60,80])
        e,h=evaluate(s,{},80,1000)
        self.assertEqual([x['threshold_percent'] for x in e],[80])
        e,h=evaluate(s,h,60,1001)
        self.assertEqual([x['threshold_percent'] for x in e],[60])
        e,h=evaluate(s,h,70,1002)
        self.assertEqual(e,[])
        e,h=evaluate(s,h,60,1301)
        self.assertEqual(e,[])
        e,h=evaluate(s,h,60,1302)
        self.assertEqual([x['threshold_percent'] for x in e],[60])
        e,h=evaluate(s,h,50,2000)
        self.assertEqual(e,[])

    def test_coalesced_event_does_not_repeat_upper_on_partial_recovery(self):
        s=validate_settings(True,[60,80])
        e,h=evaluate(s,{},50,1000)
        self.assertEqual(h,{'0':1000,'1':1000})
        e,h=evaluate(s,h,70,1400)
        self.assertEqual(e,[])
        e,h=evaluate(s,h,50,1401)
        self.assertEqual([x['threshold_percent'] for x in e],[60])
