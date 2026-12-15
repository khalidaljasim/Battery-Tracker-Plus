import unittest
from types import SimpleNamespace
from btr_dev.dashboard import diagnostic_card,FIELDS

def entity(key,entity_id='sensor.user_renamed',entry='e1',address='AA',platform='bm7',disabled=None):
    return SimpleNamespace(unique_id=f'bm7_experimental_{key}_{address}',config_entry_id=entry,
        platform=platform,entity_id=entity_id,disabled_by=disabled)

class DashboardTests(unittest.TestCase):
    def test_only_exact_registry_entries_and_renames(self):
        entries=[entity('cranking_duration_ms','sensor.actual_duration'),
            entity('charging_ripple_mv','sensor.actual_ripple',disabled='integration'),
            entity('charging_load_voltage','sensor.wrong_bike',entry='e2'),
            entity('cranking_voltage','sensor.wrong_platform',platform='other'),
            entity('history_record_count','sensor.wrong_address',address='BB'),
            entity('firmware_version_candidate','sensor.fw1'),
            entity('firmware_version_candidate','sensor.fw2'),
            entity('history_trip_count','switch.invalid')]
        r=diagnostic_card(entries,'e1','AA','Ducati')
        self.assertEqual(r['card']['entities'],[{'entity':'sensor.actual_duration','name':'Cranking duration'}])
        self.assertEqual(r['disabled_entities'][0]['entity'],'sensor.actual_ripple')
        self.assertEqual(r['ambiguous_metrics'],['firmware_version_candidate'])
        self.assertIn('history_trip_count',r['missing_metrics'])
        self.assertFalse(r['dashboard_modified'])
        self.assertFalse(r['entities_enabled'])
    def test_empty_or_disabled_does_not_invent_entities(self):
        r=diagnostic_card([],'e1','AA','Honda')
        self.assertIsNone(r['card'])
        self.assertEqual(r['missing_metrics'],list(FIELDS))
        r=diagnostic_card([entity('cranking_voltage',disabled='user')],'e1','AA','Honda')
        self.assertIsNone(r['card'])
        self.assertEqual(len(r['disabled_entities']),1)
