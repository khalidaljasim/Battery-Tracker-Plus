"""Read-only second-hop and literal audit of previously unattributed DEX classes."""
from apk_inventory import Dex, P
import json, pathlib, collections, re, struct as s, hashlib
ROOT=pathlib.Path(__file__).parent
idx={x['class']:x for x in json.loads((ROOT/'full_dex_index.json').read_text())['classes']}
new={x['class'] for x in json.loads((ROOT/'native_and_reference_audit.json').read_text())['newly_linked_classes']}
U={c for c,x in idx.items() if x['review_scope']=='obfuscated_unattributed'}-new
anchors={'Lbg;','Lo7;','Llv1;','Lnf;','Lwg1;','Lbo1;','Lqg1;'}
pat=re.compile(r'bm7|battery.?tracker|d155|rapidacce|rapiddece|socvoltage|crank|parkbean|tripdao|chargebean|historybean|batteryinfo|stalltime|avgfuel|parkingrate|diode.?ripple|lifepo4|batteryvolt|batterypower|historyupload|gps_switch|power_alarm',re.I)
flags={'fire_gradle_time_','first_tip_edit_parameter'}
result={'sources':{},'domain_literal_pattern':pat.pattern,'anchors':sorted(anchors),'classes':[],'flag_sites':[],'errors':[]}
for d in [Dex(P/n) for n in ['classes.dex','classes2.dex']]:
 result['sources'][d.name]=hashlib.sha256(d.b).hexdigest()
 interfaces={}
 for i in range(d.h[16]):
  c,a,sup,inter,source,ann,data,static=s.unpack_from('<8I',d.b,d.h[17]+32*i);c=d.types[c]
  if inter:
   n=s.unpack_from('<I',d.b,inter)[0];interfaces[c]=[d.types[t] for t in s.unpack_from('<%dH'%n,d.b,inter+4)]
 for c,x in d.classes.items():
  row={'class':c,'dex':d.name,'code_methods':0,'literal_hits':[],'direct_app_interfaces':[v for v in interfaces.get(c,[]) if v.startswith('Lcom/dc/bm7_tracker/')],'outbound_anchor_sites':[],'inbound_anchor_sites':[]}
  for i,o in x['methods']:
   if not o:continue
   if c in U:row['code_methods']+=1
   try:r,t=d.scan(o)
   except Exception as e:result['errors'].append([d.name,c,hex(o),str(e)]);continue
   m=d.methods[i][1]
   if c in U:
    row['literal_hits'] += [[m,hex(o),hex(u),v] for u,v in t if pat.search(v)]
    row['outbound_anchor_sites'] += [[m,hex(o),hex(u),y,z] for u,y,z in r if y in anchors]
   if c in anchors:
    row['inbound_anchor_sites'] += [[m,hex(o),hex(u),y,z] for u,y,z in r if y in U]
   if any(v in flags for _,v in t):
    result['flag_sites'].append({'dex':d.name,'class':c,'method':m,'offset':hex(o),'flags':[[hex(u),v] for u,v in t if v in flags],'calls':[[hex(u),y,z] for u,y,z in r if 'SPUtils' in y or z in ('currentTimeMillis','dismiss','r')]})
  if c in U or c in anchors:result['classes'].append(row)
unknown=[r for r in result['classes'] if r['class'] in U]
linked={r['class'] for r in unknown if r['outbound_anchor_sites']}|{v[3] for r in result['classes'] if r['class'] in anchors for v in r['inbound_anchor_sites']}
result['summary']={'unattributed_classes_scanned':len(unknown),'code_methods_scanned_in_unattributed':sum(r['code_methods'] for r in unknown),'literal_hits':sum(len(r['literal_hits']) for r in unknown),'app_interface_hits':sum(len(r['direct_app_interfaces']) for r in unknown),'second_hop_candidates':sorted(linked),'flag_sites':len(result['flag_sites']),'errors':len(result['errors'])}
(ROOT/'remaining_reference_audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result['summary'],indent=2))
