"""Explicit candidate-only recomputation from existing history and event evidence.

No BLE, recorder backfill, clock correction or fabricated event records. Respect
all persisted discontinuity barriers. Ordinary history fills known slots only;
it cannot create start/stop events or establish a trustworthy clock.
"""
from dataclasses import asdict, fields
from datetime import datetime, timezone
from .history import Record, decode_records, reconstruct_trips
from .protocol import MAX_HISTORY_RECORDS


def rebuild(points, barriers, history, previous_journeys):
    result={'accepted':False,'reason':None,'inserted_ordinary_points':0,
            'conflicts':[],'points':dict(points),'journeys':dict(previous_journeys),
            'timestamps_hardware_validated':False,'automatic_execution':False}
    if not points and not history:
        return {**result,'reason':'no_anchored_candidate_points'}
    merged=dict(points)
    for key,row in history.items():
        stamp=datetime.fromisoformat(key)
        if stamp.utcoffset() is None or stamp.astimezone(timezone.utc).isoformat()!=key:
            raise ValueError('Noncanonical archive timestamp')
        if not isinstance(row,dict) or row.get('kind')!='measurement' or row.get('timestamp')!=key:
            raise ValueError('Unrecognized ordinary candidate archive record')
        raw=bytes.fromhex(row['raw_hex'])
        if len(raw)!=4:
            raise ValueError('Nonordinary archive payload')
        item=decode_records(raw,newest_first=True,first_timestamp=stamp)[0]
        if item.kind!='measurement':
            raise ValueError('Nonordinary candidate')
        existing=merged.get(key)
        if existing is not None:
            if existing.get('raw_hex')!=item.raw_hex:
                result['conflicts'].append({'timestamp':key,'existing_raw_hex':existing.get('raw_hex'),
                                            'ordinary_raw_hex':item.raw_hex})
            continue
        value=asdict(item)
        value['timestamp']=key
        merged[key]=value
        result['inserted_ordinary_points']+=1
    if result['conflicts']:
        return {**result,'inserted_ordinary_points':0,'reason':'candidate_conflict'}
    if len(merged)>MAX_HISTORY_RECORDS or len(barriers)>MAX_HISTORY_RECORDS:
        return {**result,'inserted_ordinary_points':0,'reason':'archive_capacity'}
    known={f.name for f in fields(Record)}
    ordered=[]
    for key,row in sorted(merged.items()):
        stamp=datetime.fromisoformat(key)
        if stamp.utcoffset() is None or stamp.astimezone(timezone.utc).isoformat()!=key:
            raise ValueError('Noncanonical event candidate timestamp')
        item={k:v for k,v in row.items() if k in known}
        item['timestamp']=stamp
        if item.get('gap_timestamp_candidate'):
            item['gap_timestamp_candidate']=datetime.fromisoformat(item['gap_timestamp_candidate'])
        if key+'/before' in barriers:
            ordered.append(Record(-1,'','unresolved_discontinuity'))
        ordered.append(Record(**item))
        if key+'/after' in barriers:
            ordered.append(Record(-1,'','unresolved_discontinuity'))
    journeys={}
    for trip in reconstruct_trips(tuple(ordered)):
        start,end=trip.start.isoformat(),trip.end.isoformat()
        key=start+'/'+end
        journeys[key]=previous_journeys.get(key,{'start':start,'end':end,
            'duration_seconds':trip.duration_seconds,'source':'explicit_candidate_archive_rebuild',
            'timestamps_hardware_validated':False})
    if len(journeys)>MAX_HISTORY_RECORDS:
        return {**result,'inserted_ordinary_points':0,'reason':'journey_capacity'}
    return {**result,'accepted':True,'reason':'candidate_only','points':merged,'journeys':journeys}
