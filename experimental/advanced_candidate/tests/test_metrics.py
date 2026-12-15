import unittest
from btr_dev.metrics import metric
class Manager:
    def __init__(self,value):self.value=value
    def read(self,kind,*,candidate=False):return self.value
class MetricTests(unittest.TestCase):
    def test_no_fabricated_zero(self):
        self.assertIsNone(metric(Manager(None),'cranking_voltage'))
        self.assertIsNone(metric(Manager({'report':{'decoded':None}}),'cranking_voltage'))
    def test_raw_units(self):
        m=Manager({'report':{'decoded':{'voltage_v':10.0,'duration_raw':120}}})
        self.assertEqual(metric(m,'cranking_voltage'),10.0)
        self.assertEqual(metric(m,'cranking_duration_raw'),120)
    def test_count(self):
        self.assertEqual(metric(Manager({'report':{'decoded':{'trips':[]}}}),'history_trip_count'),0)
    def test_transport_failure_not_published(self):
        record={'capture':{'outcome':'transport_error'},'report':{'decoded':{'voltage_v':10}}}
        self.assertIsNone(metric(Manager(record),'cranking_voltage'))

    def test_firmware_version_candidate(self):
        record={'capture':{'outcome':'response_candidate'},'report':{'decoded':{'version_candidate':'2.1'}}}
        self.assertEqual(metric(Manager(record),'firmware_version_candidate'),'2.1')
        record['capture']['outcome']='timeout'
        self.assertIsNone(metric(Manager(record),'firmware_version_candidate'))

    def test_firmware_retains_success_after_failure(self):
        class Archive:
            def read(self,kind,*,candidate=False):
                if candidate:
                    return {'capture':{'outcome':'response_candidate'},'report':{'decoded':{'version_candidate':'2.1'}}}
                return {'capture':{'outcome':'timeout'}}
        self.assertEqual(metric(Archive(),'firmware_version_candidate'),'2.1')

    def test_audited_units_and_curve_metrics(self):
        m=Manager({'report':{'decoded':{'duration_ms':120,'ripple_mv':31,'curve_min_v':9.5,'curve_max_v':13.2}}})
        self.assertEqual(metric(m,'cranking_duration_ms'),120)
        self.assertEqual(metric(m,'charging_ripple_mv'),31)
        self.assertEqual(metric(m,'cranking_curve_min_voltage'),9.5)
        self.assertEqual(metric(m,'cranking_curve_max_voltage'),13.2)
        self.assertIsNone(metric(Manager({'report':{'decoded':{'duration_raw':120}}}),'cranking_duration_ms'))
