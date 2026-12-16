"""Collect exact-name candidate images; fail closed on missing assets."""
import concurrent.futures as cf
import io, json, re, time, urllib.request, urllib.parse, functools, unicodedata
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
data=json.loads((ROOT/'pokemon.json').read_text())
app=(ROOT/'app.js').read_text()
# Read existing explicit URL and folder mappings, not arbitrary JavaScript.
folders=dict(re.findall(r'"([^"\n]+)"\s*:\s*"([^"\n]+)"',app.split('const uniteDbSkillFolders = {',1)[1].split('};',1)[0]))
direct=json.loads(re.sub(r',\s*([}])',r'\1',app.split('const directMoveIconUrls=',1)[1].split(';',1)[0]))
out=ROOT/'assets/moves'; out.mkdir(parents=True,exist_ok=True)
q=urllib.parse.quote
aliases={'終極吸取':'Giga Drain','飛葉快刀':'Razor Leaf','葉刃':'Leaf Blade','燕返':'Aerial Ace','日光刃':'Solar Blade'}


# Per-character overrides avoid changing shared translations or saved combo IDs.
OVERRIDES={('卡比獸','抓狂'):'Flail',('班基拉斯','尖石攻擊'):'Stone Edge',('巨鍛匠','巨力錘'):'Gigaton Hammer',('火伊布','大字爆焰'):'Fire Blast',('鳳王','神鳥猛擊'):'Sky Attack',('火焰鳥','神鳥猛擊'):'Sky Attack'}
# Only exact normalized file titles are accepted; no fuzzy image matching.
def norm(s):
 return ''.join(c for c in unicodedata.normalize('NFKD',s).casefold() if c.isalnum())
@functools.lru_cache(maxsize=256)
def index(prefix):
 params={'action':'query','format':'json','list':'allimages','aiprefix':prefix,'ailimit':'500','aiprop':'url'}
 items=[]
 while True:
  url='https://archives.bulbagarden.net/w/api.php?'+urllib.parse.urlencode(params)
  req=urllib.request.Request(url,headers={'User-Agent':'UniteTrackerIconCollector/1.1 (GitHub Actions; fan tracker)'})
  with urllib.request.urlopen(req,timeout=15) as r: obj=json.load(r)
  items.extend(obj.get('query',{}).get('allimages',[]))
  if 'continue' not in obj: return items
  params.update(obj['continue'])

def indexed_candidates(pokemon,en):
 for prefix in ['UNITE '+pokemon,pokemon+' ']:
  try: items=index(prefix)
  except Exception: continue
  expected={norm('UNITE '+pokemon+' '+en),norm(pokemon+' '+en+' UNITE')}
  for item in items:
   stem=Path(item['name']).stem
   if norm(stem) in expected and item.get('url'): yield item['url']

def tasks():
 for name,cfg in data['movesets'].items():
  moves=set()
  for raw in cfg.get('move1',[])+cfg.get('move2',[]):
   if cfg['mode']=='paths': raw=raw.split(':',1)[-1]
   moves.update(s.strip() for s in re.split('[＋+]',raw) if s.strip())
  for move in sorted(moves): yield name,move

def candidates(name,move):
 en=OVERRIDES.get((name,move)) or data['moveIcons'].get(name,{}).get(move) or data['moveNames'].get(move,{}).get('en') or aliases.get(move)
 pokemon=data['nameMap'].get(name,''); folder=folders.get(name,pokemon)
 if direct.get(name,{}).get(move): yield direct[name][move]
 if not en or not pokemon or not en.isascii(): return
 for prefix in ['UNITE_'+pokemon.replace(' ','_')+'_'+en.replace(' ','_'),pokemon.replace(' ','_')+'_'+en.replace(' ','_')+'_UNITE']:
  yield 'https://archives.bulbagarden.net/wiki/Special:Redirect/file/'+q(prefix+'.png',safe='')
 variants=[pokemon]
 if pokemon.startswith('Mega '): variants.append(pokemon[5:])
 if pokemon.startswith('Mega Mewtwo '): variants.append('Mewtwo '+pokemon[-1])
 if pokemon=='Mr. Mime': variants.append('Mr Mime')
 if pokemon=="Sirfetch'd": variants.append('Sirfetchd')
 for variant in dict.fromkeys(variants):
  yield from indexed_candidates(variant,en)
  for title in ['UNITE '+variant+' '+en,variant+' '+en+' UNITE']:
   yield 'https://archives.bulbagarden.net/wiki/Special:Redirect/file/'+q(title.replace(' ','_')+'.png',safe='')

def validate(raw):
 with Image.open(io.BytesIO(raw)) as im:
  im.load()
  if min(im.size)<16 or max(im.size)>2048: raise ValueError('unexpected dimensions')
  buf=io.BytesIO(); im.convert('RGBA').save(buf,format='PNG'); return buf.getvalue()

def collect(pair):
 name,move=pair; path=out/(name+'--'+move+'.png'); errors=[]
 if path.exists():
  try: validate(path.read_bytes()); return dict(pokemon=name,move=move,status='existing',file=str(path.relative_to(ROOT)))
  except Exception: path.unlink()
 for url in candidates(name,move):
  try:
   req=urllib.request.Request(url,headers={'User-Agent':'UniteTrackerIconCollector/1.0 (GitHub Actions; fan tracker)','Accept':'image/*'})
   with urllib.request.urlopen(req,timeout=12) as r:
    raw=r.read(5_000_001)
   if len(raw)>5_000_000: raise ValueError('oversized image')
   png=validate(raw); path.write_bytes(png)
   return dict(pokemon=name,move=move,status='downloaded',file=str(path.relative_to(ROOT)),source=url)
  except Exception as e: errors.append({'url':url,'error':str(e)})
 return dict(pokemon=name,move=move,status='missing',attempts=errors)

if __name__=='__main__':
 pairs=list(tasks())
 with cf.ThreadPoolExecutor(max_workers=4) as pool: results=list(pool.map(collect,pairs))
 missing=[r for r in results if r['status']=='missing']
 report={'total':len(results),'available':len(results)-len(missing),'missing':missing,'results':results}
 (ROOT/'move-icon-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
 print(f"Available: {report['available']}/{report['total']}; missing: {len(missing)}")
 raise SystemExit(bool(missing))
