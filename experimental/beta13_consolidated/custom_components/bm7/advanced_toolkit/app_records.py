"""Local app-equivalent metadata, trip accounting and bounded exports.
No GPS acquisition, BLE, recorder writes, implicit currency/unit conversions or
Android/cloud calls. Currency and distance snapshots preserve historical costs.
"""
import csv
import io
import math
from datetime import datetime, timezone, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from .app_catalog import CURRENCIES, TRIP_TYPES, TRIP_PURPOSES

DEFAULTS={'device_name':'','distance_unit':'km','fuel_unit':'L/100KM','currency':'USD',
          'fuel_price':None,'fuel_consumption':None,'gps_preference':False,
          'mpg_convention':None,'chart_days':1,'chart_series':('voltage','soc','temperature')}
# APK has MPG but the gallon convention is unresolved. Explicit HA extension
# requires choosing a convention before calculating MPG fuel costs.
GALLONS_L={'US':Decimal('3.785411784'),'Imperial':Decimal('4.54609')}
MAX_TRIP_METADATA=51840


def decimal_value(value,max_chars):
    if value is None or value=='':
        return None
    if type(value) not in (int,float,str):
        raise ValueError('Expected a nonnegative decimal')
    text=str(value).strip()
    if len(text)>max_chars or not text or any(c not in '0123456789.' for c in text):
        raise ValueError(f'Expected a nonnegative decimal of at most {max_chars} characters')
    try:
        n=Decimal(text)
    except InvalidOperation as exc:
        raise ValueError('Invalid decimal') from exc
    if not n.is_finite() or n<0:
        raise ValueError('Expected finite nonnegative decimal')
    return format(n,'f')


def device_settings(previous=None,**changes):
    if set(changes)-set(DEFAULTS):
        raise ValueError('Unknown local preference')
    old={**DEFAULTS,**(previous or {})}
    if set(old)-set(DEFAULTS):
        raise ValueError('Unknown saved preference')
    result={**old,**changes}
    name=result['device_name']
    if not isinstance(name,str) or len(name.strip())>16:
        raise ValueError('Device name must be at most 16 characters')
    result['device_name']=name.strip()
    if result['distance_unit'] not in ('km','mi') or result['fuel_unit'] not in ('L/100KM','MPG'):
        raise ValueError('Unsupported distance/fuel unit')
    if result['currency'] not in CURRENCIES:
        raise ValueError('Unsupported APK currency')
    if type(result['gps_preference']) is not bool or type(result['chart_days']) is not int or result['chart_days'] not in (1,3,5):
        raise ValueError('Invalid GPS preference or chart period')
    series=result['chart_series']
    if (not isinstance(series,(list,tuple)) or not 1<=len(series)<=3
            or any(x not in ('voltage','soc','temperature') for x in series)
            or len(set(series))!=len(series)):
        raise ValueError('Choose one or more distinct chart series')
    result['chart_series']=list(series)
    if result['mpg_convention'] not in (None,'US','Imperial'):
        raise ValueError('Explicit MPG gallon convention required when calculating MPG')
    if result['fuel_unit']!='MPG':
        result['mpg_convention']=None
    # No silently reinterpreting saved cost/rate numbers after unit changes.
    if previous is not None:
        if old['currency']!=result['currency'] and old['fuel_price'] is not None and 'fuel_price' not in changes:
            raise ValueError('Currency change requires explicit new fuel price or clearing it')
        if (old['fuel_unit'],old['mpg_convention'])!=(result['fuel_unit'],result['mpg_convention']):
            if old['fuel_consumption'] is not None and 'fuel_consumption' not in changes:
                raise ValueError('Fuel unit/convention change requires explicit new consumption or clearing it')
            if old['fuel_price'] is not None and 'fuel_price' not in changes:
                raise ValueError('Fuel unit/convention change requires explicit new fuel price or clearing it')
    result['fuel_price']=decimal_value(result['fuel_price'],8)
    result['fuel_consumption']=decimal_value(result['fuel_consumption'],8)
    return result


def aware(value):
    stamp=datetime.fromisoformat(value) if isinstance(value,str) else value
    if not isinstance(stamp,datetime) or stamp.utcoffset() is None:
        raise ValueError('Explicit timezone-aware timestamp required')
    return stamp.astimezone(timezone.utc)


def trip_metadata(previous,settings,**changes):
    allowed={'trip_type','purpose','parking_fee','toll_fee','remarks','distance','distance_unit','distance_source','refresh_cost_basis'}
    if set(changes)-allowed:
        raise ValueError('Unknown journey metadata field')
    previous=previous or {}
    row={**{'trip_type':'Unsorted','purpose':None,'parking_fee':None,'toll_fee':None,
           'remarks':'','distance':None,'distance_unit':None,'distance_source':None,
           'cost_basis':None},**previous}
    refresh=changes.pop('refresh_cost_basis',False)
    if type(refresh) is not bool:
        raise ValueError('Invalid cost-basis flag')
    row.update(changes)
    if row['trip_type'] not in TRIP_TYPES or row['purpose'] not in (None,*TRIP_PURPOSES):
        raise ValueError('Invalid trip type or purpose')
    if not isinstance(row['remarks'],str) or len(row['remarks'])>2048:
        raise ValueError('Remarks must be text up to 2048 characters (HA limit)')
    for k in ('parking_fee','toll_fee'):
        row[k]=decimal_value(row[k],7)
    if row['distance'] is None or row['distance']=='':
        row.update(distance=None,distance_unit=None,distance_source=None)
    else:
        if type(row['distance']) not in (int,float) or not math.isfinite(row['distance']) or not 0<=row['distance']<=1e7:
            raise ValueError('Distance must be a finite nonnegative value')
        if row['distance_unit'] not in ('km','mi') or not isinstance(row['distance_source'],str) or not row['distance_source'].strip() or len(row['distance_source'])>256:
            raise ValueError('Distance requires units and explicit external provenance')
        if 'distance' not in changes and ('distance_unit' in changes or 'distance_source' in changes):
            raise ValueError('Distance unit/source changes require explicit distance')
    if row['cost_basis'] is None or refresh:
        # An explicit refresh must not re-denominate saved tolls/parking fees.
        if (row['cost_basis'] is not None and row['cost_basis']['currency']!=settings['currency']
                and any(row[k] is not None and k not in changes for k in ('parking_fee','toll_fee'))):
            raise ValueError('New cost currency requires explicit replacement or clearing of expense values')
        row['cost_basis']={k:settings[k] for k in ('fuel_price','fuel_consumption','fuel_unit','mpg_convention','currency')}
    return row


def cost_breakdown(row):
    b=row['cost_basis']; distance=row['distance']
    fuel=None; quantity=None; quantity_unit=None; reason=None
    if distance is None:
        reason='distance_unavailable'
    elif b['fuel_consumption'] is None or b['fuel_price'] is None:
        reason='fuel_inputs_unavailable'
    else:
        d=Decimal(str(distance)); rate=Decimal(b['fuel_consumption']); price=Decimal(b['fuel_price'])
        km=d if row['distance_unit']=='km' else d*Decimal('1.609344')
        if b['fuel_unit']=='L/100KM':
            quantity=km*rate/100; quantity_unit='L'
        elif b['mpg_convention'] not in GALLONS_L or rate<=0:
            reason='mpg_convention_or_positive_rate_required'
        else:
            quantity=km/Decimal('1.609344')/rate
            quantity_unit=b['mpg_convention']+' gallon'
        if quantity is not None:
            fuel=quantity*price
    parking=Decimal(row['parking_fee']) if row['parking_fee'] is not None else None
    toll=Decimal(row['toll_fee']) if row['toll_fee'] is not None else None
    # Missing expenses are unknown, not silently zero. Explicit zero is valid.
    total=fuel+parking+toll if all(x is not None for x in (fuel,parking,toll)) else None
    def display(n):
        return str(n.quantize(Decimal('.01'),rounding=ROUND_HALF_UP)) if n is not None else None
    return {'currency':b['currency'],'fuel_quantity':display(quantity),'fuel_quantity_unit':quantity_unit,
            'fuel_cost_candidate':display(fuel),'parking_fee':display(parking),'toll_fee':display(toll),
            'total_cost_candidate':display(total),'fuel_unavailable_reason':reason,
            'cost_source':'explicit_external_distance_and_saved_user_inputs','apk_mpg_convention_verified':False,
            'price_basis':'per_litre' if b['fuel_unit']=='L/100KM' else 'per_selected_gallon'}


def trip_rows(journeys,metadata,start,end,limit,offset=0):
    start,end=aware(start),aware(end)
    if end<=start or type(limit) is not int or not 1<=limit<=500:
        raise ValueError('Invalid range or page limit (1–500)')
    all_rows=[]
    for key,trip in journeys.items():
        stamp=aware(trip['start'])
        if start<=stamp<end:
            row={'journey_id':key,**trip,'timestamps_hardware_validated':False,'metadata':metadata.get(key)}
            row['cost']=cost_breakdown(row['metadata']) if row['metadata'] else None
            all_rows.append(row)
    all_rows.sort(key=lambda x:(aware(x['start']),x['journey_id']))
    return all_rows[offset:offset+limit],len(all_rows)


def history_rows(history,start,end,limit,offset=0):
    start,end=aware(start),aware(end)
    if end<=start or type(limit) is not int or not 1<=limit<=500:
        raise ValueError('Invalid range or page limit (1–500)')
    found=sorted(((aware(key),row) for key,row in history.items() if start<=aware(key)<end),key=lambda item:item[0])
    return [{**row,'timestamps_hardware_validated':False} for _,row in found[offset:offset+limit]],len(found)


def csv_text(rows,fields):
    # Never turn user notes or external provenance into spreadsheet formulas.
    def cell(v):
        if v is None: return ''
        if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@','\t','\r','\n')):
            return "'"+v
        return v
    out=io.StringIO(newline=''); writer=csv.DictWriter(out,fieldnames=fields,extrasaction='ignore')
    writer.writeheader()
    for row in rows:
        writer.writerow({k:cell(row.get(k)) for k in fields})
    return out.getvalue()


def report(history,journeys,metadata,*,kind,start,end,limit=500,offset=0,format='json'):
    if type(offset) is not int or not 0<=offset<=51840:
        raise ValueError('Invalid export offset')
    if format not in ('json','csv'):
        raise ValueError('Supported export formats are JSON and CSV (HA adaptation, not APK XLS)')
    if kind=='history':
        rows,count=history_rows(history,start,end,limit,offset)
        fields=('timestamp','kind','voltage_v','soc_percent','temperature_c','raw_hex','reference_source','timestamps_hardware_validated')
        flat=rows
    elif kind=='journeys':
        rows,count=trip_rows(journeys,metadata,start,end,limit,offset)
        fields=('journey_id','start','end','duration_seconds','trip_type','purpose','remarks','distance','distance_unit','distance_source','currency','fuel_cost_candidate','parking_fee','toll_fee','total_cost_candidate','timestamps_hardware_validated')
        flat=[{**r,**(r['metadata'] or {}),**(r['cost'] or {})} for r in rows]
    else:
        raise ValueError('Choose history or journeys')
    return {'kind':kind,'format':format,'start_utc':aware(start).isoformat(),'end_utc_exclusive':aware(end).isoformat(),
        'matched_count':count,'returned_count':len(rows),'offset':offset,
        'next_offset':offset+len(rows) if offset+len(rows)<count else None,
        'truncated':offset+len(rows)<count,'pagination_snapshot_locked':False,
        'data':csv_text(flat,fields) if format=='csv' else rows,
        'source':'local_candidate_archive','timestamps_hardware_validated':False,'complete_device_history':False,
        'tracker_write_performed':False,'file_written':False}
