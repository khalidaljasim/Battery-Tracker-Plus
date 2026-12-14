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
