"""Static JNI and app-reference inventory. Does not execute Android or native code."""
from apk_inventory import Dex, P, uleb
import collections, hashlib, io, json, pathlib, re, struct as s, subprocess, tempfile, zipfile
ROOT=pathlib.Path(__file__).parent
PRE='Lcom/dc/bm7_tracker/'
prior={r['class']:r for r in json.loads((ROOT/'full_dex_index.json').read_text())['classes']}
source=P/'Battery-Tracker-Plus_1.4.4_apkcube.apks'
summary={'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'native_declarations':[], 'native_load_sites':[], 'libraries':[], 'direct_app_type_field_references':[], 'scan_errors':[]}
with zipfile.ZipFile(source) as z, tempfile.TemporaryDirectory() as td:
 for name in z.namelist():
  if not name.endswith('.apk'):continue
  with zipfile.ZipFile(io.BytesIO(z.read(name))) as a:
   for n in a.namelist():
    if not n.endswith('.so'):continue
    data=a.read(n);p=pathlib.Path(td)/n.split('/')[-1];p.write_bytes(data)
    sym=subprocess.check_output(['readelf','-W','--dyn-syms',str(p)],text=True)
    dyn=subprocess.check_output(['readelf','-W','-d',str(p)],text=True)
    st=subprocess.check_output(['strings','-a',str(p)],text=True,errors='replace').splitlines()
    jni=[line.split()[-1].split('@')[0] for line in sym.splitlines() if re.search(r'\b(Java_|JNI_OnLoad)',line) and ' UND ' not in line]
    summary['libraries'].append({'split':name,'name':p.name,'sha256':hashlib.sha256(data).hexdigest(),'jni_exports':jni,'needed':re.findall(r'Shared library: \[([^]]+)\]',dyn),'domain_string_matches':[v[:160] for v in st if re.search(r'bm7_tracker|D1550[1-9a-f]|battery tracker\+|rapidAcce|rapidDece|BluetoothGatt|GATT_CHARACTERISTIC',v,re.I)],'webp_jni_class_strings':sorted(set(v for v in st if v.startswith('com/bumptech/glide/integration/webp/')))})
for path in [P/'classes.dex',P/'classes2.dex']:
 d=Dex(path);b=d.b;h=d.h
 fields=[]
 for i in range(h[12]):
  c,t,n=s.unpack_from('<HHI',b,h[13]+i*8);fields.append((d.types[c],d.types[t],d.strings[n]))
 for i in range(h[16]):
  c,access,sup,inter,source_id,ann,data,static=s.unpack_from('<8I',b,h[17]+32*i);cl=d.types[c]
  if not data:continue
  counts=[]
  for _ in range(4):n,data=uleb(b,data);counts.append(n)
  for k in counts[:2]:
   for _ in range(k):_,data=uleb(b,data);_,data=uleb(b,data)
  for k in counts[2:]:
   idx=0
   for _ in range(k):
    n,data=uleb(b,data);idx+=n;flags,data=uleb(b,data);o,data=uleb(b,data);m=d.methods[idx][1]
    if flags&0x100:summary['native_declarations'].append([d.name,cl,m])
    if not o:continue
    r,t=d.scan(o)
    if any(y in ('Ljava/lang/System;','Ljava/lang/Runtime;') and z in ('load','loadLibrary') for _,y,z in r):summary['native_load_sites'].append({'dex':d.name,'class':cl,'method':m,'offset':hex(o),'literal_candidates':[v for _,v in t if len(v)<80]})
    size=s.unpack_from('<I',b,o+12)[0];a=s.unpack_from('<%dH'%size,b,o+16);j=0
    while j<size:
     w=a[j];op=w&255;target=None;kind=None
     if op==0:
      if w==0x100:n=4+2*a[j+1]
      elif w==0x200:n=2+4*a[j+1]
      elif w==0x300:n=4+(a[j+1]*(a[j+2]|a[j+3]<<16)+1)//2
      else:n=1
     elif 0x52<=op<=0x6d:
      n=2;fc,ft,fn=fields[a[j+1]]
      if fc.startswith(PRE) or ft.lstrip('[').startswith(PRE):target=[fc,ft,fn];kind='field'
     elif op in (0x1c,0x1f,0x20,0x22,0x23,0x24,0x25):
      n=3 if op in (0x24,0x25) else 2;ty=d.types[a[j+1]]
      if ty.lstrip('[').startswith(PRE):target=[ty];kind='type'
     elif op in (0xfa,0xfb):n=4
     elif op==0x18:n=5
     elif op in (0x03,0x06,0x09,0x14,0x17,0x1b,0x26,0x2a,0x2b,0x2c,0xfc,0xfd) or 0x6e<=op<=0x72 or 0x74<=op<=0x78:n=3
     elif op in (0x02,0x05,0x08,0x13,0x15,0x16,0x19,0x1a,0x29,0xfe,0xff) or 0x2d<=op<=0x3d or 0x44<=op<=0x51 or 0x90<=op<=0xaf or 0xd0<=op<=0xe2:n=2
     else:n=1
     if target:summary['direct_app_type_field_references'].append([d.name,cl,m,hex(o),hex(j),kind,target])
     j+=n
    if j!=size:summary['scan_errors'].append([d.name,cl,m,hex(o),j,size])
new={x[1] for x in summary['direct_app_type_field_references'] if prior[x[1]]['review_scope'].endswith('unattributed')};summary['newly_linked_classes']=[{'class':c,'previous_scope':prior[c]['review_scope'],'references':[x for x in summary['direct_app_type_field_references'] if x[1]==c]} for c in sorted(new)]
summary['summary']={'native_libraries':len(summary['libraries']),'native_methods':len(summary['native_declarations']),'native_method_classes':len({x[1] for x in summary['native_declarations']}),'direct_load_sites':len(summary['native_load_sites']),'app_field_type_sites':len(summary['direct_app_type_field_references']),'new_class_candidates':len(new),'new_class_categories':dict(collections.Counter(prior[c]['review_scope'] for c in new)),'errors':len(summary['scan_errors'])}
(ROOT/'native_and_reference_audit.json').write_text(json.dumps(summary,indent=2)+'\n');print(summary['summary']);print('new',[(x['class'],[(r[5],r[6]) for r in x['references']][:8]) for x in summary['newly_linked_classes']])
