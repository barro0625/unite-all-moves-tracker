"""Collect exact-name candidate images; fail closed on missing assets."""
import concurrent.futures as cf
import io, json, re, time, urllib.request, urllib.parse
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

def tasks():
 for name,cfg in data['movesets'].items():
  moves=set()
  for raw in cfg.get('move1',[])+cfg.get('move2',[]):
   if cfg['mode']=='paths': raw=raw.split(':',1)[-1]
   moves.update(s.strip() for s in re.split('[＋+]',raw) if s.strip())
  for move in sorted(moves): yield name,move

def candidates(name,move):
 en=data['moveIcons'].get(name,{}).get(move) or data['moveNames'].get(move,{}).get('en') or aliases.get(move)
 pokemon=data['nameMap'].get(name,''); folder=folders.get(name,pokemon)
 if direct.get(name,{}).get(move): yield direct[name][move]
 if not en or not pokemon or not en.isascii(): return
 for f in dict.fromkeys([folder,pokemon]):
  base='https://d275t8dp8rxb42.cloudfront.net/assets/skills/'+q(f,safe='')+'/'
  for s in dict.fromkeys([q(en,safe=''),urllib.parse.quote_plus(en),q(en.replace(' ','_'),safe='')]): yield base+s+'.png'
 for prefix in ['UNITE_'+pokemon.replace(' ','_')+'_'+en.replace(' ','_'),pokemon.replace(' ','_')+'_'+en.replace(' ','_')+'_UNITE']:
  yield 'https://archives.bulbagarden.net/wiki/Special:Redirect/file/'+q(prefix+'.png',safe='')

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
