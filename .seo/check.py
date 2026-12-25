"""Rebuilds sitemap.xml and checks the site. Run from the repo root: python3 .seo/check.py
Exit code 1 means something must be fixed before publishing."""
import re,glob,os,sys,json,subprocess
SITE='https://repreach.app'; SKIP={'404.html','support (1).html'}
files=sorted(f for f in glob.glob('**/*.html',recursive=True) if f not in SKIP)
rd=lambda f:open(f,encoding='utf-8').read()
def exists(u):
    p=u.split('#')[0].split('?')[0].replace(SITE,'').strip('/')
    return p=='' or any(os.path.isfile(x) for x in (p,p+'.html',p+'/index.html'))
err=[]; titles={}; urls=[]
for f in files:
    s=rd(f); t=re.search(r'<title>(.*?)</title>',s,re.S); c=re.search(r'rel="canonical"\s+href="(.*?)"',s)
    if not t: err.append(f'{f}: no title')
    elif t[1] in titles: err.append(f'{f}: same title as {titles[t[1]]}')
    else: titles[t[1]]=f
    if not re.search(r'name="description"\s+content="[^"]{40,}"',s) and f.startswith(('faq','issues','index')): err.append(f'{f}: missing or short description')
    if c and not exists(c[1]): err.append(f'{f}: canonical goes nowhere: {c[1]}')
    for h in re.findall(r'(?:href|src)="([^"]+)"',s):
        if h.startswith(('mailto:','tel:','#','data:')) or (h.startswith('http') and not h.startswith(SITE)): continue
        if h.startswith(('/','http')): ok=exists(h)
        else: ok=exists('/'+os.path.normpath(os.path.join(os.path.dirname(f),h.split('#')[0].split('?')[0] or '.')))
        if not ok: err.append(f'{f}: broken link {h}')
    for j in re.findall(r'<script type="application/ld\+json">(.*?)</script>',s,re.S):
        try: json.loads(j)
        except Exception as e: err.append(f'{f}: bad structured data ({e})')
    if re.search(r'(?i)download free|free to download|free trial(?! )|in under 60 seconds',re.sub(r'no free trial','',s,flags=re.I)): err.append(f'{f}: banned claim (free / 60 seconds)')
    u=c[1] if c else SITE+'/'+f
    d=subprocess.run(['git','log','-1','--format=%cs','--',f],capture_output=True,text=True).stdout.strip()
    if not d or subprocess.run(['git','status','--porcelain','--',f],capture_output=True,text=True).stdout: d=subprocess.run(['date','+%F'],capture_output=True,text=True).stdout.strip()
    urls.append((u,d))
open('sitemap.xml','w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'  <url><loc>{u}</loc><lastmod>{d}</lastmod></url>\n' for u,d in sorted(set(urls)))+'</urlset>\n')
print(len(files),'pages,',len(set(urls)),'in sitemap,',len(err),'problems'); print('\n'.join(err[:60])); sys.exit(bool(err))
