import asyncio
from datetime import datetime, timezone, timedelta
import tempfile
import unittest
from pathlib import Path
from btr_dev.protocol import encrypt_command, decrypt_notification, telemetry
from btr_dev.history import decode_records, reconstruct_trips, decode_crank_transfer
from btr_dev.capture import capture_session, Capture
from btr_dev.store import CaptureStore


def encode_blocks(raw):
    raw = raw + bytes((-len(raw)) % 16)
    return b''.join(encrypt_command(raw[i:i+16]) for i in range(0,len(raw),16))

class ProtocolTests(unittest.TestCase):
    def test_observed_live(self):
        for encrypted,voltage,soc,temp in [('8981b8da342ae43c31e9f08a546fc0ff',13.29,94,24),('0f20d70c3d0bbb1183374e48cd8a3939',13.27,90,21)]:
            data=telemetry(decrypt_notification(bytes.fromhex(encrypted)))
            self.assertEqual((data['voltage_v'],data['soc_percent'],data['temperature_c']),(voltage,soc,temp))

    def test_history_flags_and_trip(self):
        now=datetime(2026,1,1,tzinfo=timezone.utc)
        # Synthetic: start, ordinary reading, stop, two raw motion counters.
        records=decode_records(bytes.fromhex('5325e1525325e1505325e15400030005'), newest_first=False,first_timestamp=now)
        self.assertEqual([x.kind for x in records],['engine_start','measurement','engine_stop'])
        self.assertEqual((records[-1].motion_a_raw,records[-1].motion_b_raw),(3,5))
        self.assertEqual(reconstruct_trips(records)[0].duration_seconds,240)

    def test_newest_first(self):
        now=datetime(2026,1,1,tzinfo=timezone.utc)
        records=decode_records(bytes.fromhex('5325e154000300055325e1505325e152'), newest_first=True,first_timestamp=now)
        self.assertEqual(reconstruct_trips(records)[0].start,now-timedelta(minutes=4))

    def test_power_gap_preserves_raw(self):
        raw=bytes.fromhex('5325e1525325e151123456785325e15400030005')
        records=decode_records(raw,newest_first=False,first_timestamp=datetime.now(timezone.utc))
        self.assertEqual(records[-1].kind,'power_gap')
        self.assertEqual(records[-1].raw_hex,raw[4:].hex())
        self.assertEqual(records[-1].gap_epoch_seconds_raw,0x12345678)
        self.assertEqual(records[-1].gap_timestamp_candidate.timestamp(),(0x12345678//60)*60)
        self.assertEqual(reconstruct_trips(records),())

    def test_invalid_history(self):
        for raw in ('1234','5325e154','532ff150'):
            with self.subTest(raw=raw),self.assertRaises(ValueError):
                decode_records(bytes.fromhex(raw),newest_first=True)

    def test_crank(self):
        data=bytes.fromhex('d155030003e8007800000001fffffe3e8532200000fffefe')
        decoded=decode_crank_transfer(data)
        self.assertEqual(decoded['curve_voltage_v'],[10,13.3,5.12])
        self.assertEqual(decoded['duration_raw'],120)
        self.assertEqual(decoded['zero_samples_removed'],1)
        self.assertEqual(decode_crank_transfer(bytes.fromhex('d15503ff')),{'no_data':True})
        with self.assertRaises(ValueError): decode_crank_transfer(data[:-3])

    def test_capture_limit(self):
        capture=Capture('history',max_bytes=16)
        capture.feed(encode_blocks(bytes.fromhex('d155050001')))
        capture.feed(bytes(16))
        self.assertEqual(capture.outcome,'limit')

    def test_store(self):
        capture=Capture('history')
        capture.feed(encode_blocks(bytes.fromhex('d155050001')))
        capture.feed(encode_blocks(bytes.fromhex('5325e150fffefe')))
        with tempfile.TemporaryDirectory() as d:
            store=CaptureStore(Path(d)/'captures.sqlite')
            self.assertTrue(store.save('Ducati',capture.export()))
            self.assertFalse(store.save('Ducati',capture.export()))
            self.assertTrue(store.save('Honda',capture.export()))
            store.close()
            store=CaptureStore(Path(d)/'captures.sqlite')
            self.assertEqual(len(store.list('Ducati')),1)
            self.assertEqual(len(store.list('Honda')),1)
            store.close()

class FakeClient:
    def __init__(self,frames):
        self.frames=frames
        self.services=self
        self.properties=['write']
        self.operations=[]
    def get_characteristic(self,uuid): return self
    async def start_notify(self,uuid,callback):
        self.operations.append('subscribe')
        self.callback=callback
        # A startup notification that must not start an experimental session.
        callback(None,encode_blocks(bytes.fromhex('d155050000')))
    async def write_gatt_char(self,char,data,*,response):
        self.operations.append(('write',decrypt_notification(data).rstrip(b'\0'),response))
        for frame in self.frames: self.callback(None,frame)
    async def stop_notify(self,uuid): self.operations.append('unsubscribe')

class TransportTests(unittest.IsolatedAsyncioTestCase):
    async def test_capture(self):
        client=FakeClient([encode_blocks(bytes.fromhex('d155050001')),encode_blocks(bytes.fromhex('5325e150fffefe'))])
        report=await capture_session(client,'history',explicitly_enabled=True,history_records=10,timeout=.1)
        self.assertEqual(report['outcome'],'end_marker_candidate')
        self.assertEqual(client.operations,['subscribe',('write',bytes.fromhex('d1550500000000000a'),True),'unsubscribe'])
        self.assertEqual(len(report['frames_hex']),2)
    async def test_timeout(self):
        client=FakeClient([])
        report=await capture_session(client,'history',explicitly_enabled=True,history_records=10,timeout=.01)
        self.assertEqual(report['outcome'],'timeout')
        self.assertEqual(client.operations[-1],'unsubscribe')
    async def test_opt_in(self):
        client=FakeClient([])
        with self.assertRaises(PermissionError): await capture_session(client,'history')
        self.assertEqual(client.operations,[])
    async def test_crank_empty(self):
        client=FakeClient([encode_blocks(bytes.fromhex('d15503ff'))])
        report=await capture_session(client,'cranking',explicitly_enabled=True,timeout=.1)
        self.assertEqual(report['outcome'],'no_data_candidate')
    async def test_cancellation_cleanup(self):
        client=FakeClient([])
        task=asyncio.create_task(capture_session(client,'history',explicitly_enabled=True,history_records=10,timeout=5))
        await asyncio.sleep(.01)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError): await task
        self.assertEqual(client.operations[-1],'unsubscribe')

if __name__=='__main__': unittest.main()

class GapCorrectionTests(unittest.TestCase):
    def test_apk_even_minute_correction_and_future_rejection(self):
        from btr_dev.history import apk_gap_reference
        stamp=datetime(2026,1,1,0,10,tzinfo=timezone.utc)
        self.assertEqual(apk_gap_reference(int(stamp.timestamp())+20,stamp+timedelta(minutes=2),timezone.utc),stamp-timedelta(minutes=1))
        with self.assertRaises(ValueError):
            apk_gap_reference(int(stamp.timestamp()),stamp,timezone.utc)

    def test_gap_reanchor_and_continue(self):
        stamp=datetime(2026,1,1,0,10,tzinfo=timezone.utc)
        raw=bytes.fromhex('5325e1505325e151')+int(stamp.timestamp()).to_bytes(4,'big')+bytes.fromhex('5325e150')
        rows=decode_records(raw,newest_first=True,first_timestamp=stamp+timedelta(minutes=10),gap_observed_at=stamp+timedelta(minutes=12))
        self.assertEqual(len(rows),3)
        self.assertEqual(rows[1].timestamp,stamp-timedelta(minutes=1))
        self.assertEqual(rows[2].timestamp,stamp-timedelta(minutes=3))
        self.assertEqual(reconstruct_trips(rows),())

## APK audit parity correction
Read-only candidate history handles flag 5's motion discriminator (below 500 consumes extension, otherwise leaves next measurement), and corrects even-local-minute request alignment. Gap records remain journey barriers. Capture bounds allow 12-byte records. Cranking duration ms and ripple mV are exposed alongside legacy raw keys. Offline profile, SOC-curve and range encoders and app ripple gauge calculations are tested against the 1.4.4 audit; no tracker configuration writes or nonzero-offset requests are enabled by these helpers. Existing anchors created by the old alignment rule must not be silently retimestamped or merged as verified history. Physical validation remains pending.

## Local alarm and guided charging integration
Per-entry opt-in SOC events use fresh device SOC, default 60/80 thresholds, persistent rearming and a 300-second cooldown. This is an HA adaptation (one event per threshold per low episode). Simultaneous crossings produce one event at the lower threshold, with `coalesced_thresholds_percent` listing both; both cooldown latches are persisted. An earlier upper-threshold event does not prevent later lower-threshold escalation. Exact APK alarm branch priority is not independently verified; Android daily/abnormal notifications are not replicated. Event type bm7_soc_alarm includes entry_id and threshold. No notification automations are installed. The guided charging action requires explicit approval for every stage, resets on failed/direct charging commands or a 180-second expiry, and never treats a response as verified test success. The timeout is a local guard, not an APK constant. Normal polling remains independent. No tracker writes.

## Bounded nonzero history range acquisition
Use bm7.experimental_capture_history_range only with explicit opt-in, start_offset >= 1, record_count <= 60 and end offset <= 51840. The request records its starting offset; it is excluded from scheduled automatic imports and does not derive a request-time record anchor. Explicit caller-verified first-record timestamp is required for manual reconciliation. No automatic backfill or hardware validation is claimed.

## Fresh profile observation and guarded configuration transport
The app's Lx4.onScanResult searches 11FF then decrypts 16 bytes; the profile is byte 10, voltage bytes 1–2, SOC byte 8, status byte 9. HA observation parses actual AD length/type, requires fresh raw per-packet bytes, matching address and advertised Battery Tracker+ name, and rejects ambiguous/invalid blocks. Merged manufacturer data is not a fresh readback and is not used. This is candidate evidence, not cryptographic authentication. The admin-only experimental_write_configuration service requires enable=true, expected current and confirmed target profile, fresh matching advertisement, fresh D15501 response with APK UI gate >=1.7, write-with-response, and explicitly supplied curve for custom profiles. Nominal voltage changes are deliberately blocked. No automatic unlock, clock write, retries, upgrade or startup configuration. A 500ms delay separates two packets. D15508 response prefixes, submission counts, cleanup and post-disconnect fresh profile are reported separately. Matching profile is not proof of custom curve application or full hardware validation. No physical writes are performed by CI; validate fresh raw readback on both trackers before using writes. If HA backend lacks raw data or callback API, service fails closed without configuration writes.

The last configuration attempt is persisted before BLE activity and updated afterwards. A power loss or cancelled operation leaves uncertain state; the manager never retries automatically. Configuration status can be read without contacting the tracker. Tests cover partial second-packet failure, the 500ms interval and profile match without curve verification.

## Notification parity and HA delivery
Original APK SHA256 353477dc9286e3e227abf0eb9b5e7cb87befbb3cc839aac4c28d9d5431d05cd2; all 749 code units of Lyh0.k at classes.dex 0x231b5c checked against original bytes. Lbg.c 0x1c4080 units 00c0–00ca calls it with SOC=-1, status=-1, CrankVoltBean.status and voltage. Both interval arrays are [1,3,6,9,12,24] hours, default index 3; strict elapsed > interval. Abnormal status 2 with 6 < voltage < 18; periodic status 0/1/2 and nonnegative SOC. The HA service experimental_battery_notifications exposes independent opt-in settings (default off) and persisted interval timestamps. Fresh successful polls produce periodic events, suppressed when the same sample emits a SOC alarm. Explicit successful cranking captures produce abnormal candidate events; repeat/out-of-order raw timestamps are suppressed. This latter guard is an HA adaptation, and raw tracker time is not independently verified. Both use bm7_battery_notification with entry_id, no push destination or additional polling. APK's abnormal notification can also occur through advertising, which HA does not yet use for notifications; no automatic cranking requests. No battery-health claims.

## Alternative automatic abnormal-cranking acquisition: existing GATT scheduler
Passive raw advertisement delivery was not relied upon. The existing D15503 request and encrypted FFF3/FFF4 transport are used; the APK cranking parser and Lyh0.k abnormal condition remain unchanged. Optional `scheduled_crank_enabled: true` in `bm7.experimental_battery_notifications` requires abnormal_enabled=true and an explicitly running history schedule. One additional read-only GATT session follows a clean history transfer, including a clean no-data response. It skips busy operations, charging sequences, failed history transfers, disabled settings and stopped schedules. No separate timer, no catch-up burst, no retry, no raw advertisement dependence. Existing event deduplication, persistence and cooldown apply. The cadence is the administrator's existing history interval (minimum 900 seconds), an HA scheduling choice, not an APK timing assertion. Notification delivery requires a valid complete cranking response; no-data is not an abnormal result. Existing devices have returned no-data to this command; positive-event delivery has synthetic coverage only. Configuration readback remains separately gated and unavailable without verified source data. No HA deployment or tracker setting change is implied.

## Alternative profile inspection without raw advertisements
APK 1.4.4 Lo7.run 03fe–0438 logs D15508 write result without decoding applied configuration. The previously audited advertisement path Lx4.onScanResult decodes all 16 bytes after 11FF. No dedicated GATT profile or custom-curve read command is established, and no speculative command is sent. BlueZ src/eir.c eir_parse_msd uses get_le16(data), then copies data+2; Bleak bluezdbus/scanner.py exposes ManufacturerData keys and byte payloads. Therefore reconstruct the exact encrypted block as company_id.to_bytes(2,'little') + the 14-byte payload. HA 2026.12.2 bluetooth/api.py async_scanner_devices_by_address returns existing BluetoothScannerDevice records. experimental_inspect_scanner_profile reads these with connectable=False; it rejects wrong name/address, invalid lengths and ambiguous or conflicting profiles. This is cached candidate evidence, not freshness-verified or authenticated; never used by the guarded write transaction. The method is independent of the raw-advertisement callback and makes no new BLE request. The alternative is synthetic-tested; scanner payload availability on the actual trackers remains to be established. Custom-curve readback remains unavailable. No change to polling, schedules or physical tracker settings.

## TG2 GUI preparation
The admin-only bm7.experimental_dashboard_card action returns a native Lovelace entities card using exact AdvancedCandidateSensor unique IDs and the actual entity registry IDs for the chosen config entry (HA 2026.12.2 entity_registry.async_entries_for_config_entry). It lists missing, ambiguous and disabled sensors separately; does not guess entity IDs, enable entities or modify dashboards. Only existing enabled experimental metrics appear, and raw duplicate duration/ripple metrics are omitted. Use it separately for Ducati and Honda after validating the actual HA entries. Merge the returned card only into the existing TG2 motorcycle section, preserving its layout and all unrelated views. Inspect TG2 before editing; back up its existing configuration and use the supported Lovelace editor or storage API. No live TG2 configuration is present here, so no layout or physical validation is claimed. No active-test or write controls are placed on the card.

## Consolidated source-evidence review — corrections before packaging
Reopened original APK SHA256 353477dc9286e3e227abf0eb9b5e7cb87befbb3cc839aac4c28d9d5431d05cd2, classes.dex. Corrections supersede earlier prose: Lx4.onScanResult 0x194118: units 0003/0009 load 12/16; 0112 invokes substring(12,16), so voltage is decrypted bytes 6–7, NOT 1–2. 0122/0130/013e/0144/0155 map SOC, status, profile, crank voltage and crank status. Lne0.q 0x21fcec uses AES/CBC/NoPadding with zero IV; key from <clinit> 0x220378 matches existing protocol. Lyh0.k 0x231b5c: 0042 cmpl-float compares voltage against 6, 0044 if-ltz skips; 0048 cmpg-float compares voltage against 18, 004a if-gtz skips. Both endpoints are INCLUDED. 00df if-le excludes SOC <=0, 0145/0197 if-lez exclude elapsed <=300000 ms. Corrected decoder and boundary tests; the notification latch/coalescing remains intentionally HA-specific. Raw or cached manufacturer data is not a verified GATT readback; no speculative command added. Positive-offset retrieval, positive cranking events, charging, applied configuration and custom-curve readback remain physical or unsupported gates. Firmware UI/upgrade behavior, app-only voltage gauges, cloud and Android presentation are not full local parity. Prior tests were synthetic and duplicated incorrect fixture assumptions; added a fixed independently encrypted vector with a misleading value at the old offset. Build test exercises actual checkout and verifies ZIP layout and compile, without deployment. No production stability claim or HA changes.
