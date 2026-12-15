import unittest
from btr_dev.alarms import validate_settings,evaluate
class AlarmTests(unittest.TestCase):
    def test_cooldown_rearm(self):
        s=validate_settings(True,[60,80])
        e,h=evaluate(s,{},60,1000)
        self.assertEqual(len(e),2)
        e,h=evaluate(s,h,90,1010)
        self.assertEqual(e,[])
        e,h=evaluate(s,h,60,1299)
        self.assertEqual(e,[])
        e,h=evaluate(s,h,60,1300)
        self.assertEqual(len(e),2)
    def test_invalid(self):
        for pair in ([80,60],[60,60],[False,80],[60,101]):
            with self.assertRaises(ValueError): validate_settings(True,pair)
        s=validate_settings(True,[60,80])
        for value in (None,True,101,-1,float('nan')):
            self.assertEqual(evaluate(s,{},value,1000),([] ,{}))
