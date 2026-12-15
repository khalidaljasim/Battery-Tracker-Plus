"""Experimental local configuration transport, from APK 1.4.4.
Lx4.onScanResult 00db-0173, Lbg.l, Lo7.run 03fe-0438.
Advertisement content is not authenticated. No automatic unlock or clock writes.
"""
import asyncio
import math
import time
from datetime import datetime,timezone
from .protocol import decrypt_notification,encrypt_command,version_response
from .apk_parity import configuration_payloads,profile_byte
from .capture import capture_session

def valid_profile(value):
    return type(value) is int and value>>4 in (1,2,3) and 1<=value&15<=14

def decode_profile_block(block):
    if not isinstance(block,bytes) or len(block)!=16:
        raise ValueError('Expected sixteen encrypted manufacturer bytes')
    plain=decrypt_notification(block)
    # Lx4.onScanResult 0003/0009/0112: substring(12,16).
    voltage=int.from_bytes(plain[6:8],'big')/100
    soc,status,profile=plain[8:11]
    if not 0<voltage<=40.95 or soc>100 or status not in (0,1,2) or not valid_profile(profile):
        raise ValueError('Unrecognized advertisement candidate')
    return {'profile':profile,'profile_hex':f'{profile:02x}','voltage_v':voltage,
            'soc_percent':soc,'status_raw':status,'ciphertext_hex':block.hex(),
            'crank_voltage_v':int.from_bytes(plain[11:13],'big')/100,
            'crank_status_raw':plain[13],
            'hardware_validated':False}

def raw_profile(raw):
    """Parse AD structures, never search for a substring inside arbitrary data."""
    if not isinstance(raw,bytes) or not raw or len(raw)>1650:
        raise ValueError('Raw advertising bytes unavailable')
    pos=0
    found=[]
    while pos<len(raw):
        size=raw[pos]
        if size==0:
            if any(raw[pos:]):
                raise ValueError('Malformed AD padding')
            break
        end=pos+1+size
        if end>len(raw):
            raise ValueError('Truncated AD structure')
        if size==17 and raw[pos+1]==0xff:
            try:
                found.append(decode_profile_block(raw[pos+2:end]))
            except ValueError:
                pass
        pos=end
    if len(found)!=1:
        raise ValueError('No unique candidate profile block')
    return found[0]

def manufacturer_profile(manufacturer_data):
    """Reconstruct a 16-byte AD payload from BlueZ's company ID and 14 bytes.

    BlueZ eir_parse_msd uses get_le16(data), then copies data+2. Bleak
    exposes the resulting integer keys and byte values. The encrypted
    first two bytes are not an assigned, fixed manufacturer identifier.
    This path cannot establish freshness or verify an applied write.
    """
    if not isinstance(manufacturer_data,dict) or len(manufacturer_data)>64:
        raise ValueError('Invalid manufacturer data')
    blocks=[]
    for company,payload in manufacturer_data.items():
        if (type(company) is not int or not 0<=company<=65535
                or not isinstance(payload,bytes) or len(payload)!=14):
            continue
        try:
            blocks.append(decode_profile_block(company.to_bytes(2,'little')+payload))
        except ValueError:
            continue
    if len(blocks)!=1:
        raise ValueError('No unique decoded manufacturer candidate')
    return blocks[0]


def scanner_profile_candidates(scanners,address):
    """Read existing HA scanner records, not a scan or a BLE connection.

    Multiple candidate profiles or multiple ciphertexts within a scanner's
    manufacturer dictionary are not resolved using RSSI or arbitrary order.
    Report conflicts; never promote a cached result to a write precondition.
    """
    candidates=[]
    for scanner in scanners:
        device=getattr(scanner,'ble_device',None)
        adv=getattr(scanner,'advertisement',None)
        if (not isinstance(address,str)
                or str(getattr(device,'address','')).casefold()!=address.casefold()
                or str(getattr(adv,'local_name','')).casefold()!='battery tracker+'):
            continue
        try:
            decoded=manufacturer_profile(getattr(adv,'manufacturer_data',None))
        except ValueError:
            continue
        candidates.append({**decoded,
            'scanner':str(getattr(getattr(scanner,'scanner',None),'name','')),
            'source':'existing_scanner_manufacturer_data',
            'freshness_verified':False,'write_precondition_eligible':False,
            'cryptographically_authenticated':False})
    profiles=sorted({c['profile'] for c in candidates})
    return {'outcome':'candidate' if len(profiles)==1 else
                      'conflicting_profiles' if profiles else 'unavailable',
            'profile_candidate':profiles[0] if len(profiles)==1 else None,
            'candidates':candidates,'freshness_verified':False,
            'configuration_verified':False,'curve_readback_available':False,
            'write_precondition_eligible':False,'hardware_validated':False}


def observation(info,address,after,now):
    """Require per-packet bytes, known address/name and strictly fresh scanner time."""
    if not isinstance(address,str) or str(getattr(info,'address','')).casefold()!=address.casefold():
        return None
    if str(getattr(info,'name','')).casefold()!='battery tracker+':
        return None
    stamp=getattr(info,'time',None)
    if type(stamp) not in (int,float) or not math.isfinite(stamp) or not after<stamp<=now:
        return None
    try:
        result=raw_profile(getattr(info,'raw',None))
    except ValueError:
        return None
    return {**result,'observed_at':datetime.now(timezone.utc).isoformat(),
            'source':'fresh_raw_advertisement','address':address,
            'scanner_source':str(getattr(info,'source','')),
            'observed_monotonic':stamp,'cryptographically_authenticated':False}

async def wait_profile(register,address,*,timeout=15,after=None):
    if not 0<timeout<=30:
        raise ValueError('Invalid advertisement wait')
    boundary=time.monotonic() if after is None else max(after,time.monotonic())
    loop=asyncio.get_running_loop()
    future=loop.create_future()
    def on_ad(info):
        if future.done():
            return
        value=observation(info,address,boundary,time.monotonic())
        if value is not None:
            future.set_result(value)
    unsubscribe=register(on_ad)
    try:
        try:
            return await asyncio.wait_for(future,timeout)
        except TimeoutError:
            return None
    finally:
        unsubscribe()

def prepare_write(*,nominal_voltage,battery_type,lead_type,soc_type,scene,curve,
                  expected_current_profile,confirm_profile,enable=False):
    if enable is not True:
        raise PermissionError('Explicit configuration write approval required')
    if not valid_profile(expected_current_profile) or not valid_profile(confirm_profile):
        raise ValueError('Expected and confirmed profiles must be valid bytes')
    from .app_catalog import validate_profile, validate_curve
    validate_profile(nominal_voltage,battery_type,lead_type,soc_type,scene)
    if curve is not None:
        curve=validate_curve(nominal_voltage,curve)
    target=profile_byte(nominal_voltage,battery_type,lead_type,soc_type,scene)
    if target!=confirm_profile:
        raise ValueError('Target profile confirmation mismatch')
    if target>>4 != expected_current_profile>>4:
        raise ValueError('Nominal voltage change is not enabled in this candidate')
    packets=configuration_payloads(nominal_voltage,battery_type,lead_type,soc_type,scene,curve)
    if len(packets)==2 and curve is None:
        raise ValueError('Custom curve must be explicitly supplied, never defaulted')
    return packets

async def submit_configuration(client,packets,*,ack_timeout=5):
    """One submission per packet, no retries. Prefix is not an applied-state ACK."""
    if not 0<ack_timeout<=10:
        raise ValueError('Invalid acknowledgement timeout')
    packets=tuple(packets)
    if (len(packets) not in (1,2) or any(not isinstance(p,bytes) or p[:3]!=b'\xd1U\x08' for p in packets)
            or any(len(p)<4 or not valid_profile(p[3]) or p[3]!=packets[0][3] for p in packets)
            or (len(packets)==1 and (len(packets[0])!=4 or packets[0][3]&15 not in (1,2,5,8,9,12)))
            or (len(packets)==2 and (packets[0][3]&15 in (1,2,5,8,9,12)
                 or any(len(p)!=14 or p[4]!=i for i,p in enumerate(packets,1))))):
        raise ValueError('Unexpected configuration payloads')
    char=client.services.get_characteristic('FFF3')
    if char is None or 'write' not in char.properties:
        raise ValueError('Configuration requires write-with-response')
    responses=[]
    event=asyncio.Event()
    armed=False
    phase=0
    result={'packets_attempted':0,'packets_submitted':0,'response_prefix_observed':False,
            'responses':responses,'transport_error':None,'cleanup_error':None}
    def notify(_sender, data):
        if not armed or len(data)!=16 or len(responses)>=8:
            return
        try:
            plain=decrypt_notification(bytes(data))
        except ValueError:
            return
        if plain[:3]==b'\xd1U\x08':
            responses.append({'packet_phase':phase,'raw_hex':plain.hex()})
            event.set()
    subscribed=False
    try:
        await asyncio.wait_for(client.start_notify('FFF4',notify),10)
        subscribed=True
        for phase,packet in enumerate(packets,1):
            if phase>1:
                await asyncio.sleep(.5)
            armed=True
            result['packets_attempted']+=1
            await asyncio.wait_for(client.write_gatt_char(char,encrypt_command(packet),response=True),10)
            result['packets_submitted']+=1
        try:
            await asyncio.wait_for(event.wait(),ack_timeout)
        except TimeoutError:
            pass
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        result['transport_error']=type(exc).__name__
    finally:
        armed=False
        if subscribed:
            try:
                await asyncio.wait_for(client.stop_notify('FFF4'),10)
            except Exception as exc:
                result['cleanup_error']=type(exc).__name__
    result['response_prefix_observed']=bool(responses)
    result['configuration_submitted']=result['packets_submitted']==len(packets)
    return result

async def configuration_transaction(connect,observe,packets,expected_current_profile):
    """Precondition -> fresh firmware read -> guarded write -> fresh post-readback."""
    target=packets[0][3]
    result={'expected_current_profile':expected_current_profile,'target_profile':target,
            'before':None,'after':None,'firmware_candidate':None,'submission':None,
            'profile_comparison':'not_observed','profile_match_candidate':False,
            'curve_verification':'unavailable' if len(packets)==2 else 'not_applicable',
            'configuration_verified':False,'hardware_validated':False}
    try:
        before=await observe()
    except Exception as exc:
        return {**result,'outcome':'precondition_observation_error','error':type(exc).__name__}
    result['before']=before
    if before is None or before['profile']!=expected_current_profile:
        return {**result,'outcome':'precondition_not_met'}
    try:
        async with connect() as client:
            version=await capture_session(client,'version',explicitly_enabled=True,timeout=10)
            if (version['outcome']!='response_candidate' or version.get('transport_error')
                    or version.get('notification_cleanup_error') or version.get('invalid_frames')):
                return {**result,'outcome':'firmware_read_unavailable'}
            raw=bytes.fromhex(version['candidate_payload_hex'])
            result['firmware_candidate']=version_response(raw)['version_candidate']
            if raw[3]+raw[4]/10<1.7 or raw[4]>9:
                return {**result,'outcome':'firmware_ui_gate_not_met'}
            result['submission']=await submit_configuration(client,packets)
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        return {**result,'outcome':'connection_or_transport_error','error':type(exc).__name__}
    submission=result['submission']
    if submission['packets_attempted']:
        try:
            result['after']=await observe()
        except Exception as exc:
            result['readback_error']=type(exc).__name__
    after=result['after']
    if after is not None:
        result['profile_comparison']='matches' if after['profile']==target else 'mismatch'
        result['profile_match_candidate']=bool(after['profile']==target)
    if not submission['configuration_submitted'] or submission['transport_error'] or submission['cleanup_error']:
        outcome='submission_incomplete_or_uncertain'
    elif not submission['response_prefix_observed']:
        outcome='submitted_no_response'
    elif after is None:
        outcome='response_without_readback'
    elif after['profile']!=target:
        outcome='profile_mismatch'
    else:
        outcome='profile_match_candidate'
    return {**result,'outcome':outcome}
