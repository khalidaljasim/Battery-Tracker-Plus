"""APK-style ten-minute parking reminder, local HA adaptation.

The APK's precise maximum/presets are unresolved. HA imposes an explicit
10–1440 minute limit. No tracker commands, location acquisition or implicit
start. The caller owns persistent state and reminder delivery.
"""
from datetime import datetime,timezone
import math
from uuid import uuid4

MINUTES_MIN=10
MINUTES_MAX=1440
REMINDER_SECONDS=600


def create_timer(minutes,now):
    if type(minutes) is not int or not MINUTES_MIN<=minutes<=MINUTES_MAX:
        raise ValueError('Parking duration must be 10–1440 minutes (HA limit)')
    if type(now) not in (int,float) or not math.isfinite(now):
        raise ValueError('Invalid current time')
    end=now+minutes*60
    return {'id':uuid4().hex,'state':'active','minutes':minutes,
            'started_epoch':now,'reminder_epoch':end-REMINDER_SECONDS,
            'ends_epoch':end,'reminder_state':'pending'}


def restore_timer(raw):
    if not isinstance(raw,dict): return None
    try:
        if (not isinstance(raw['id'],str) or len(raw['id'])!=32 or
                any(c not in '0123456789abcdef' for c in raw['id']) or
                raw['state'] not in ('active','expired','cancelled') or
                type(raw['minutes']) is not int or not MINUTES_MIN<=raw['minutes']<=MINUTES_MAX or
                raw['reminder_state'] not in ('pending','dispatched','missed','cancelled')):
            return None
        for key in ('started_epoch','reminder_epoch','ends_epoch'):
            if type(raw[key]) not in (int,float) or not math.isfinite(raw[key]) or not 0<=raw[key]<253402300000:
                return None
        if abs(raw['ends_epoch']-raw['started_epoch']-60*raw['minutes'])>.001 or abs(raw['ends_epoch']-raw['reminder_epoch']-REMINDER_SECONDS)>.001:
            return None
        return {key:raw[key] for key in ('id','state','minutes','started_epoch','reminder_epoch','ends_epoch','reminder_state')}
    except (KeyError,TypeError,ValueError):
        return None


def status(timer,now):
    result={'state':'idle','remaining_seconds':0,'reminder_lead_seconds':REMINDER_SECONDS,
            'minimum_minutes':MINUTES_MIN,'maximum_minutes_HA_limit':MINUTES_MAX,
            'apk_maximum_verified':False,'tracker_write_performed':False,'location_collection_active':False}
    if timer is None: return result
    def utc(value): return datetime.fromtimestamp(value,timezone.utc).isoformat()
    actual='expired' if timer['state']=='active' and timer['ends_epoch']<=now else timer['state']
    return {**result,'timer_id':timer['id'],'state':actual,'minutes':timer['minutes'],
            'started_at_utc':utc(timer['started_epoch']),'reminder_at_utc':utc(timer['reminder_epoch']),
            'ends_at_utc':utc(timer['ends_epoch']),'reminder_state':timer['reminder_state'],
            'remaining_seconds':max(0,math.ceil(timer['ends_epoch']-now)) if actual=='active' else 0,
            'delivery':'HA event, not a guaranteed phone notification'}
