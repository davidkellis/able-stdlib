from pathlib import Path
import argparse,hashlib,json
root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description="Generate the pinned Unicode 16 grapheme property classifiers.")
parser.add_argument("--unicode-data",required=True,type=Path,help="directory containing the three original Unicode 16 property files")
data=parser.parse_args().unicode_data
expected={'GraphemeBreakProperty.txt': 'c29360bd6f7132811d701d29069541e827eb44bfc4c8fbde8c370d6982689dc1', 'emoji-data.txt': 'f1365a5173eee18e1f98b240cdc492e84a25f1ce7e0c9d1094eb29c41a22696a', 'DerivedCoreProperties.txt': '39d35161f2954497f69e08bdb9e701493f476a3d30222de20028feda36c1dabd'}
for name,digest in expected.items():
 if hashlib.sha256((data/name).read_bytes()).hexdigest()!=digest:raise ValueError("Unicode input differs from pinned version: "+name)
names={'CR':1,'LF':2,'Control':3,'Extend':4,'ZWJ':5,'Regional_Indicator':6,'Prepend':7,'SpacingMark':8,'L':9,'V':10,'T':11,'LV':12,'LVT':13}
flags=[0]*0x110000
for filename in ['GraphemeBreakProperty.txt','emoji-data.txt','DerivedCoreProperties.txt']:
 for line in (data/filename).read_text().splitlines():
  fields=[x.strip() for x in line.split('#')[0].split(';')]
  if len(fields)<2:continue
  if filename=='GraphemeBreakProperty.txt':value=names[fields[1]];mask=15
  elif filename=='emoji-data.txt':
   if fields[1]!='Extended_Pictographic':continue
   value=16;mask=16
  else:
   if len(fields)<3 or fields[1]!='InCB':continue
   value={'Extend':32,'Linker':64,'Consonant':128}[fields[2]];mask=value
  parts=fields[0].split('..');lo=int(parts[0],16);hi=int(parts[-1],16)
  for cp in range(lo,hi+1):flags[cp]=(flags[cp]&~mask)|value
for cp in range(0xAC00,0xD7A4):flags[cp]=0
ranges=[];i=0
while i<len(flags):
 value=flags[i];j=i+1
 while j<len(flags) and flags[j]==value:j+=1
 if value:ranges.append((i,j-1,value))
 i=j
header="package string\n## Generated Unicode 16.0.0. Copyright 2024 Unicode, Inc.; see unicode.LICENSE.txt.\n## Provenance and original inputs: unicode_grapheme_sources.json.\n\n"
def tree(rows,indent="  "):
 if not rows:return indent+"return 0\n"
 mid=len(rows)//2;lo,hi,value=rows[mid]
 out=indent+f"if code < {lo} {{\n"+tree(rows[:mid],indent+"  ")+indent+"}\n"
 out+=indent+f"if code <= {hi} {{ return {value} }}\n"
 return out+tree(rows[mid+1:],indent)
groups=[ranges[i:i+86] for i in range(0,len(ranges),86)]
for i,rows in enumerate(groups):
 text=header+f"private fn grapheme_class_{i}(code:i32)->i32 {{\n"+tree(rows)+"}\n"
 assert len(text.splitlines())<1000
 (root/f"src/text/string_grapheme_ranges_{i}.able").write_text(text)
def route(lo,hi,indent="  "):
 if hi-lo==1:return indent+f"return grapheme_class_{lo}(code)\n"
 mid=(lo+hi)//2;boundary=groups[mid-1][-1][1]
 return indent+f"if code <= {boundary} {{\n"+route(lo,mid,indent+"  ")+indent+"}\n"+route(mid,hi,indent)
text=header+'''private fn grapheme_class(code:i32)->i32 {
  if code < 128 {
    if code == 13 { return 1 }
    if code == 10 { return 2 }
    if code < 32 || code == 127 { return 3 }
    return 0
  }
  if code >= 0xAC00 && code <= 0xD7A3 {
    if (code - 0xAC00) % 28 == 0 { return 12 }
    return 13
  }
'''+route(0,len(groups))+"}\n"
(root/'src/text/string_grapheme_data.able').write_text(text)
manifest=dict(version='16.0.0',generator_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),ranges=len(ranges),sources={name:dict(url='https://www.unicode.org/Public/16.0.0/ucd/'+('auxiliary/' if name=='GraphemeBreakProperty.txt' else 'emoji/' if name=='emoji-data.txt' else '')+name,sha256=hashlib.sha256((data/name).read_bytes()).hexdigest()) for name in ['GraphemeBreakProperty.txt','emoji-data.txt','DerivedCoreProperties.txt']})
(root/'src/text/unicode_grapheme_sources.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('generated',len(ranges),'ranges in',len(groups),'private classifiers')
