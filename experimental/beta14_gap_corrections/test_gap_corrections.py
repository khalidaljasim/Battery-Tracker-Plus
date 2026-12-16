"""Isolated source checks, no HA runtime or tracker operations."""
import sys, types, pathlib, ast, math, struct
import pytest
ROOT=pathlib.Path(__file__).resolve().parents[1]/'custom_components'/'bm7'
for name,where in [('bm7',ROOT),('bm7.advanced_toolkit',ROOT/'advanced_toolkit')]:
    mod=types.ModuleType(name); mod.__path__=[str(where)]; sys.modules[name]=mod
from bm7.advanced_toolkit import notifications as n, presentation as p, protocol as proto, history as h

@pytest.mark.parametrize('status,label',[(0,'normal'),(1,'low'),(2,'charging'),(3,None),(255,None),(True,None)])
def test_daily_status(status,label):
    events,state=n.periodic(n.settings(daily_enabled=True),{},90,status,13.2,10000)
    if label is None: assert not events and state=={}
    else: assert events[0]['status_candidate']==label and events[0]['status_raw']==status

def test_notification_cooldown_and_abnormal_unchanged():
    cfg=n.settings(daily_enabled=True,abnormal_enabled=True)
    assert not n.periodic(cfg,{'daily_epoch':0},90,0,13.2,9*3600)[0]
    assert n.abnormal(cfg,{},dict(status_raw=2,voltage_v=9,timestamp_raw=1),100)[0]

def f(v): return struct.unpack('>f',struct.pack('>f',v))[0]
def reference(v,bounds,loaded):
    # Independent step-by-step reference from audited DEX operations.
    x=f(v); a,b,*tail=map(f,bounds)
    if x<=a:
        q=f(x/a)
        if loaded: return int(q*0.6*100.0)
        return int(f(f(q*f(0.6))*100.0))
    if tail and x>b: lo,hi,base=b,tail[0],80
    else: lo,hi,base=a,b,60
    diff=f(x-lo); span=f(hi-lo); ratio=f(diff/span); percent=f(ratio*100)
    if loaded: return int(percent*0.2+base)
    return int(f(f(percent*f(0.2))+base))

@pytest.mark.parametrize('voltage,battery',[(12,1),(12,2),(24,1),(24,2)])
def test_gauge_grid(voltage,battery):
    charge,crank=p.thresholds(voltage,battery)
    for bounds,loaded,fn in [(charge,False,p.charge_gauge),(charge,True,lambda x,b:p.charge_gauge(x,b,loaded=True)),(crank,False,p.crank_gauge)]:
        for cents in range(bounds[-1]*100+1):
            x=cents/100; result=fn(x,bounds); expected=reference(x,bounds,loaded)
            assert result['raw_progress_candidate']==expected
            assert result['display_progress_candidate']==max(0,min(expected,100))
            assert result['voltage_v']==x

def test_assessment_loaded_distinct():
    result=p.assessment(12,2,charging={'no_load_v':9.75,'load_v':9.75,'ripple_mv':10})['charging']
    assert result['load']['raw_progress_candidate']==44
    assert result['no_load']['raw_progress_candidate']==45

@pytest.mark.parametrize('values',[(0,0,900,910),(900,0,910,0),(900,910),(0,0)])
def test_crank_curve(values):
    packed=''.join(f'{v:03x}' for v in values)
    payload=bytes.fromhex('d15503010384012c00000001')+h.CRANK_CURVE_START+bytes.fromhex(packed)+h.END
    r=h.decode_crank_transfer(payload); expected=list(values)
    if 0 in expected: expected.remove(0)
    assert r['curve_samples_raw']==list(values)
    assert r['apk_curve_voltage_candidate_v']==[v/100 for v in expected]
    assert r['curve_voltage_v']==[v/100 for v in values if v]
    assert r['duration_ms']==300

def test_no_data_and_truncated():
    assert h.decode_crank_transfer(bytes.fromhex('d15503ff'))=={'no_data':True}
    with pytest.raises(ValueError): h.decode_crank_transfer(bytes.fromhex('d15503010384012c00000001'))

@pytest.mark.parametrize('a,b',[(1,2),(2,1),(3,3),(0,65535),(65535,0),(0,0)])
def test_motion(a,b):
    payload=bytes.fromhex('d155070015005e0532')+a.to_bytes(2,'big')+b.to_bytes(2,'big')+bytes(3)
    decoded=proto.telemetry(payload)
    assert {k:decoded[k] for k in ('motion_a_raw','motion_b_raw','rapid_acce','rapid_dece')}==proto.motion_fields(a,b)
    assert decoded['rapid_acce']==max(a,b) and decoded['rapid_dece']==min(a,b)

def test_motion_invalid():
    for a,b in ((-1,0),(0,65536),(True,1)):
        with pytest.raises(ValueError): proto.motion_fields(a,b)

def test_live_source_contract():
    # Syntax and wiring only: HA is not installed in this environment.
    co=(ROOT/'coordinator.py').read_text(); sensor=(ROOT/'sensor.py').read_text()
    ast.parse(co);ast.parse(sensor)
    assert '"apk_motion_candidate": motion_fields(data.RealTime.RapidAcceleration,' in co
    assert 'KEY_RAPID_ACCELERATION: data.RealTime.RapidAcceleration' in co
    assert 'KEY_RAPID_DECELERATION: data.RealTime.RapidDeceleration' in co
    assert sensor.count('"state_semantics": "legacy_wire_order"')==2
