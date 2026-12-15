import unittest
from datetime import datetime,timezone,timedelta
from btr_dev.history import decode_records,reconstruct_trips
from btr_dev.sync import apk_request_reference
from btr_dev.protocol import history_range_request,crank_header,charge_result
from btr_dev.apk_parity import profile_byte,configuration_payloads,ripple_progress,default_soc_curve

class ApkParityTests(unittest.TestCase):
    def test_even_minute_request_alignment(self):
        now=datetime(2026,1,1,0,10,34,tzinfo=timezone.utc)
        self.assertEqual(apk_request_reference(now),now.replace(minute=9,second=0))
        self.assertEqual(apk_request_reference(now+timedelta(minutes=1)),now.replace(minute=11,second=0))
    def test_flag5_both_branches_and_gap_barrier(self):
        stamp=datetime(2026,1,1,0,10,tzinfo=timezone.utc)
        base=bytes.fromhex('5325e155')+int(stamp.timestamp()).to_bytes(4,'big')
        for nextword,tail,marker,expected_count in [(bytes.fromhex('01f30004'),bytes.fromhex('5325e150'),2,2),(bytes.fromhex('01f40000'),b'',3,2),(bytes.fromhex('5325e150'),b'',3,2)]:
            # >=500 branch requires next word to be a valid measurement (SOC 0).
            rows=decode_records(base+nextword+tail,newest_first=True,first_timestamp=stamp+timedelta(minutes=4),gap_observed_at=stamp+timedelta(minutes=6))
            self.assertEqual(len(rows),expected_count)
            self.assertEqual(rows[0].apk_journey_marker_candidate,marker)
            self.assertEqual(rows[0].timestamp,stamp-timedelta(minutes=1))
            self.assertEqual(rows[1].timestamp,stamp-timedelta(minutes=3))
            self.assertEqual(rows[0].motion_a_raw,499 if marker==2 else None)
            self.assertEqual(reconstruct_trips(rows),())
        with self.assertRaises(ValueError):
            decode_records(base,newest_first=True,first_timestamp=stamp+timedelta(minutes=4),gap_observed_at=stamp+timedelta(minutes=6))
    def test_units_and_range(self):
        self.assertEqual(crank_header(bytes.fromhex('d155030003e8007800000001'))['duration_ms'],120)
        self.assertEqual(charge_result(bytes.fromhex('d15504030005640578001f'))['ripple_mv'],31)
        self.assertEqual(history_range_request(720,2160).hex(),'d155050002d0000870')
        self.assertEqual(history_range_request(0,720).hex(),'d155050000000002d0')
        for a,b in [(1,1),(-1,10),(0,0x1000000),(0,51841)]:
            with self.assertRaises(ValueError): history_range_request(a,b)
    def test_all_profile_branches(self):
        branches=[(1,1,0),(1,2,0),(1,3,1),(1,3,2),(2,1,0),(2,2,1),(2,2,2)]
        for voltage,high in [(6,1),(12,2),(24,3)]:
            for n,(bt,lead,soc) in enumerate(branches,1):
                self.assertEqual(profile_byte(voltage,bt,lead,soc,1),high*16+n)
                self.assertEqual(profile_byte(voltage,bt,lead,soc,7),high*16+n+7)
        self.assertEqual(configuration_payloads(12,1,1,0,1),(bytes.fromhex('d1550821'),))
        a,b=configuration_payloads(12,1,3,1,1)
        self.assertEqual(len(a),14)
        self.assertEqual(len(b),14)
        self.assertTrue(a.startswith(bytes.fromhex('d155082301')))
        self.assertTrue(b.startswith(bytes.fromhex('d155082302')))
        self.assertEqual(len(default_soc_curve(24)),11)
        with self.assertRaises(ValueError): configuration_payloads(12,1,3,1,1,[12]*11)
    def test_ripple_exact_boundaries(self):
        for mv,raw in [(0,0),(29,58),(30,60),(31,676),(100,2056),(200,4056),(201,80),(205,81),(300,100)]:
            self.assertEqual(ripple_progress(mv)['raw_progress'],raw)
            self.assertEqual(ripple_progress(mv)['display_progress'],min(100,raw))

    def test_configuration_preview_is_not_verification(self):
        from btr_dev.apk_parity import configuration_preview
        for observed,status in [(None,'not_observed'),(0x23,'matches'),(0x22,'mismatch')]:
            p=configuration_preview(12,1,3,1,1,observed_profile=observed)
            self.assertEqual(p['profile_comparison'],status)
            self.assertEqual(p['expected_profile'],0x23)
            self.assertEqual(len(p['payloads_hex']),2)
            self.assertEqual(p['inter_packet_delay_ms'],500)
            self.assertEqual(p['curve_verification'],'unavailable')
            for key in ('configuration_submitted','acknowledgement_received','configuration_verified','hardware_validated'):
                self.assertIs(p[key],False)
        p=configuration_preview(12,1,1,0,1)
        self.assertEqual(p['payloads_hex'],['d1550821'])
        self.assertIsNone(p['inter_packet_delay_ms'])
        self.assertEqual(p['curve_verification'],'not_applicable')
        for observed in (-1,256,True,'23'):
            with self.assertRaises(ValueError):
                configuration_preview(12,1,1,0,1,observed_profile=observed)
