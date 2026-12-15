import asyncio
import time
import unittest
from contextlib import asynccontextmanager
from types import SimpleNamespace
from btr_dev.configuration import (decode_profile_block,raw_profile,observation,wait_profile,
    prepare_write,submit_configuration,configuration_transaction)
from btr_dev.protocol import encrypt_command,decrypt_notification
from test_local import FakeClient,encode_blocks

def ad(profile=0x21):
    p=bytearray(16);p[6:8]=(1329).to_bytes(2,'big');p[8:11]=bytes([94,1,profile])
    return bytes.fromhex('02010611ff')+encrypt_command(bytes(p))

def opts(**kwargs):
    return dict(nominal_voltage=12,battery_type=1,lead_type=1,soc_type=0,scene=1,
        curve=None,expected_current_profile=0x22,confirm_profile=0x21,enable=True)|kwargs

class ProfileTests(unittest.TestCase):
    def test_raw_and_fresh(self):
        self.assertEqual(raw_profile(ad())['profile'],0x21)
        self.assertEqual(raw_profile(ad())['voltage_v'],13.29)
        info=SimpleNamespace(raw=ad(),address='AA:BB',name='Battery Tracker+',time=11)
        self.assertEqual(observation(info,'aa:bb',10,12)['profile'],0x21)
        self.assertIsNone(observation(info,'aa:bc',10,12))
        self.assertIsNone(observation(info,'aa:bb',11,12))
        self.assertIsNone(observation(info,'aa:bb',10,10.5))
        info.raw=None
        self.assertIsNone(observation(info,'aa:bb',10,12))
    def test_invalid_and_ambiguous(self):
        for raw in (b'',ad()[:-1],ad()+ad(),ad(0x20),b'\x01\xff'):
            with self.assertRaises(ValueError): raw_profile(raw)
    def test_guard(self):
        self.assertEqual(prepare_write(**opts()),(bytes.fromhex('d1550821'),))
        for kw in ({'enable':False},{'confirm_profile':0x22},{'expected_current_profile':0x11},
                   {'lead_type':3,'soc_type':1,'confirm_profile':0x23}):
            with self.assertRaises((PermissionError,ValueError)): prepare_write(**opts(**kw))

class TransportTests(unittest.IsolatedAsyncioTestCase):
    async def test_fresh_wait_unsubscribes(self):
        unsub=[]
        def register(callback):
            def fresh():
                callback(SimpleNamespace(raw=ad(),address='AA',name='Battery Tracker+',time=time.monotonic()))
            asyncio.get_running_loop().call_soon(fresh)
            return lambda:unsub.append(True)
        self.assertEqual((await wait_profile(register,'AA',timeout=.1))['profile'],0x21)
        self.assertEqual(unsub,[True])
    async def test_submit_ack_is_prefix_only(self):
        c=FakeClient([encode_blocks(bytes.fromhex('d1550800'))])
        result=await submit_configuration(c,prepare_write(**opts()),ack_timeout=.01)
        self.assertTrue(result['configuration_submitted'])
        self.assertTrue(result['response_prefix_observed'])
        self.assertEqual(c.operations,['subscribe',('write',bytes.fromhex('d1550821'),True),'unsubscribe'])
    async def test_no_ack_and_partial_write(self):
        c=FakeClient([])
        result=await submit_configuration(c,prepare_write(**opts()),ack_timeout=.01)
        self.assertTrue(result['configuration_submitted'])
        self.assertFalse(result['response_prefix_observed'])
        c.properties=['write-without-response']
        with self.assertRaises(ValueError):
            await submit_configuration(c,prepare_write(**opts()))
    async def test_transaction_precondition(self):
        @asynccontextmanager
        async def connect():
            raise AssertionError('No connection on failed precondition')
            yield
        async def observe(): return {'profile':0x23}
        result=await configuration_transaction(connect,observe,prepare_write(**opts()),0x22)
        self.assertEqual(result['outcome'],'precondition_not_met')
    async def test_transaction_match_mismatch(self):
        class Client(FakeClient):
            async def write_gatt_char(self,char,data,*,response):
                p=decrypt_notification(data)
                self.frames=[encode_blocks(bytes.fromhex('d155010107')) if p[2]==1 else
                             encode_blocks(bytes.fromhex('d1550800'))]
                await super().write_gatt_char(char,data,response=response)
        for after,outcome in [(0x21,'profile_match_candidate'),(0x22,'profile_mismatch')]:
            c=Client([])
            @asynccontextmanager
            async def connect(): yield c
            profiles=iter([0x22,after])
            async def observe(): return {'profile':next(profiles)}
            result=await configuration_transaction(connect,observe,prepare_write(**opts()),0x22)
            self.assertEqual(result['outcome'],outcome)
            self.assertFalse(result['configuration_verified'])

    async def test_two_packets_and_partial_failure(self):
        curve=[13.8,13.6,13.5,13.4,13.3,13.2,13.1,13.0,12.9,12.8,12.7]
        packets=prepare_write(**opts(lead_type=3,soc_type=1,confirm_profile=0x23,curve=curve))
        class Client(FakeClient):
            def __init__(self,fail):
                super().__init__([encode_blocks(bytes.fromhex('d1550800'))])
                self.times=[]
                self.fail=fail
            async def write_gatt_char(self,char,data,*,response):
                self.times.append(time.monotonic())
                if self.fail and len(self.times)==2:
                    raise OSError('synthetic failure')
                await super().write_gatt_char(char,data,response=response)
        for fail in (False,True):
            c=Client(fail)
            r=await submit_configuration(c,packets,ack_timeout=.01)
            self.assertEqual(r['packets_attempted'],2)
            self.assertEqual(r['packets_submitted'],1 if fail else 2)
            self.assertGreaterEqual(c.times[1]-c.times[0],.49)
            self.assertEqual(r['configuration_submitted'],not fail)
            self.assertEqual(c.operations[-1],'unsubscribe')

    async def test_custom_curve_never_verified_from_profile_match(self):
        curve=[13.8,13.6,13.5,13.4,13.3,13.2,13.1,13.0,12.9,12.8,12.7]
        packets=prepare_write(**opts(lead_type=3,soc_type=1,confirm_profile=0x23,curve=curve))
        class Client(FakeClient):
            async def write_gatt_char(self,char,data,*,response):
                p=decrypt_notification(data)
                self.frames=[encode_blocks(bytes.fromhex('d155010107')) if p[2]==1 else encode_blocks(bytes.fromhex('d1550800'))]
                await super().write_gatt_char(char,data,response=response)
        c=Client([])
        @asynccontextmanager
        async def connect(): yield c
        profiles=iter([0x22,0x23])
        async def observe(): return {'profile':next(profiles)}
        r=await configuration_transaction(connect,observe,packets,0x22)
        self.assertTrue(r['profile_match_candidate'])
        self.assertEqual(r['curve_verification'],'unavailable')
        self.assertFalse(r['configuration_verified'])


class ManufacturerProfileTests(unittest.TestCase):
    def fixture(self,profile=0x21):
        return ad(profile)[5:]

    def test_company_id_roundtrip_little_endian(self):
        from btr_dev.configuration import manufacturer_profile,raw_profile
        b=self.fixture()
        self.assertEqual(len(b),16)
        key=int.from_bytes(b[:2],'little')
        self.assertEqual(manufacturer_profile({key:b[2:]}),raw_profile(ad()))
        # In particular, no fixed company ID is assumed.
        other=self.fixture(0x22)
        self.assertEqual(manufacturer_profile({int.from_bytes(other[:2],'little'):other[2:]})['profile'],0x22)
        for bad in ({key:b[2:-1]},{True:b[2:]},{65536:b[2:]},{key:b},None):
            with self.assertRaises(ValueError): manufacturer_profile(bad)

    def test_scanner_identity_conflict_and_unverified_freshness(self):
        from btr_dev.configuration import scanner_profile_candidates,manufacturer_profile
        def scanner(profile,address='AA',name='Battery Tracker+'):
            b=self.fixture(profile)
            return SimpleNamespace(ble_device=SimpleNamespace(address=address),
                advertisement=SimpleNamespace(local_name=name,manufacturer_data={int.from_bytes(b[:2],'little'):b[2:]}),
                scanner=SimpleNamespace(name='fixture'))
        r=scanner_profile_candidates([scanner(0x21),scanner(0x21,'BB'),scanner(0x22,name='Other')],'AA')
        self.assertEqual(r['profile_candidate'],0x21)
        self.assertEqual(len(r['candidates']),1)
        self.assertFalse(r['freshness_verified'])
        self.assertFalse(r['write_precondition_eligible'])
        self.assertFalse(r['configuration_verified'])
        r=scanner_profile_candidates([scanner(0x21),scanner(0x22)],'AA')
        self.assertEqual(r['outcome'],'conflicting_profiles')
        self.assertIsNone(r['profile_candidate'])
        self.assertEqual(scanner_profile_candidates([],'AA')['outcome'],'unavailable')
        a,b=self.fixture(0x21),self.fixture(0x22)
        d={int.from_bytes(a[:2],'little'):a[2:],int.from_bytes(b[:2],'little'):b[2:]}
        self.assertEqual(len(d),2)
        with self.assertRaises(ValueError): manufacturer_profile(d)


class OriginalDexOffsetRegressionTests(unittest.TestCase):
    def test_fixed_independent_ciphertext(self):
        # Constructed reference, not hardware: plaintext
        # 00000100000005315e012103cf02ffff, AES/CBC/NoPadding
        # Key and zero IV checked against Lne0.<clinit>/q.
        # Bytes 1:3 deliberately differ from the actual voltage.
        r=decode_profile_block(bytes.fromhex('234c0b32a73abccd553b2c0a6d9d6eb0'))
        self.assertEqual(r['voltage_v'],13.29)
        self.assertEqual(r['soc_percent'],94)
        self.assertEqual(r['profile'],0x21)
        self.assertEqual(r['crank_voltage_v'],9.75)
        self.assertEqual(r['crank_status_raw'],2)
