"""GUI regression: local archive counts must not imply tracker coverage."""
import unittest
from types import SimpleNamespace
from btr_dev.metrics import metric, metric_attributes
from btr_dev.dashboard import diagnostic_card
from test_dashboard import entity

class ArchiveGuiTests(unittest.TestCase):
    def fixture(self):
        return SimpleNamespace(history_candidate={},journey_points={},journey_candidate={},
            journey_barriers={},scheduled_attempts=[],scheduled_attempts_dropped=0,
            _history_ledger_save_error=None)

    def test_empty_archive_is_not_zero_device_history(self):
        m=self.fixture()
        self.assertEqual(metric(m,'history_archive_count'),0)
        self.assertIsNone(metric(m,'journey_archive_count'))
        self.assertEqual(metric(m,'scheduled_attempt_count'),0)
        self.assertIsNone(metric(m,'last_scheduled_outcome'))
        attrs=metric_attributes(m,'history_archive_count')
        self.assertEqual(attrs['source'],'local_candidate_archive')
        self.assertFalse(attrs['coverage_guaranteed'])
        self.assertFalse(attrs['hardware_validated'])

    def test_persistent_state_and_uncertainty(self):
        m=self.fixture()
        m.history_candidate={'a':{},'b':{}}
        m.journey_points={'a':{}}
        m.journey_barriers={'a/after':{}}
        m.scheduled_attempts=[{'outcome':'busy_skipped','window_end_utc':'2026-12-15T07:31:00+00:00'}]
        m.scheduled_attempts_dropped=3
        m._history_ledger_save_error='OSError'
        self.assertEqual(metric(m,'history_archive_count'),2)
        self.assertEqual(metric(m,'journey_archive_count'),0)
        self.assertEqual(metric(m,'journey_discontinuity_count'),1)
        self.assertEqual(metric(m,'last_scheduled_outcome'),'busy_skipped')
        self.assertEqual(metric(m,'scheduled_attempts_dropped'),3)
        self.assertEqual(metric_attributes(m,'last_scheduled_outcome')['save_error'],'OSError')

    def test_gui_sections_preserve_actual_registry_ids(self):
        r=diagnostic_card([entity('history_archive_count','sensor.actual_archive'),
            entity('last_scheduled_outcome','sensor.actual_outcome'),
            entity('journey_archive_count','sensor.actual_journeys',disabled='user'),
            entity('charging_ripple_mv','sensor.actual_ripple'),
            entity('cranking_voltage','sensor.other',entry='other')],'e1','AA','Ducati')
        sections=r['section_cards']
        self.assertEqual([s['title'] for s in sections],['Charging (candidate)','History and acquisition evidence'])
        self.assertEqual([e['entity'] for e in sections[1]['entities']],
                         ['sensor.actual_archive','sensor.actual_outcome'])
        self.assertEqual(r['disabled_entities'][0]['entity'],'sensor.actual_journeys')
        self.assertFalse(r['dashboard_modified'])
        self.assertFalse(r['entities_enabled'])
        self.assertFalse(r['hardware_validated'])

    def test_actual_overlay_sensor_factory_and_properties(self):
        # Execute the actual sensor class/factory with minimal HA interface
        # doubles. This tests wiring, not real HA runtime compatibility.
        import ast
        from pathlib import Path
        from btr_dev.metrics import ARCHIVE_METRICS, METRICS
        path=Path(__file__).resolve().parents[1]/'overlay/custom_components/bm7/advanced_sensor.py'
        tree=ast.parse(path.read_text(),filename=str(path))
        tree.body=[node for node in tree.body if not isinstance(node,(ast.Import,ast.ImportFrom))]
        namespace={'SensorEntity':object,'SensorDeviceClass':SimpleNamespace(VOLTAGE='voltage',DURATION='duration'),
            'UnitOfElectricPotential':SimpleNamespace(VOLT='V'),
            'DeviceInfo':lambda **kw:kw,'EntityCategory':SimpleNamespace(DIAGNOSTIC='diagnostic'),
            'DOMAIN':'bm7','METRICS':METRICS,'ARCHIVE_METRICS':ARCHIVE_METRICS,
            'metric':metric,'metric_attributes':metric_attributes}
        exec(compile(tree,str(path),'exec'),namespace)
        manager=self.fixture()
        manager.history_candidate={'a':{}}
        coordinator=SimpleNamespace(advanced_manager=manager,device_address='AA')
        sensors={s.key:s for s in namespace['candidate_sensors'](coordinator)}
        self.assertEqual(set(sensors),set(METRICS))
        for key in ARCHIVE_METRICS:
            sensor=sensors[key]
            self.assertEqual(sensor._attr_unique_id,'bm7_experimental_'+key+'_AA')
            self.assertFalse(sensor._attr_entity_registry_enabled_default)
            self.assertFalse(sensor._attr_should_poll)
            self.assertFalse(sensor.extra_state_attributes['hardware_validated'])
        self.assertEqual(sensors['history_archive_count'].native_value,1)
        self.assertTrue(sensors['history_archive_count'].available)
        self.assertFalse(sensors['last_scheduled_outcome'].available)
        manager.scheduled_attempts=[{'outcome':'busy_skipped','window_end_utc':'2026-12-15T07:31:00+00:00'}]
        self.assertTrue(sensors['last_scheduled_outcome'].available)
        self.assertEqual(sensors['last_scheduled_outcome'].native_value,'busy_skipped')
