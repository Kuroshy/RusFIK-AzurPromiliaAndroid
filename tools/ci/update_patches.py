import os,json,urllib.request,urllib.error,hashlib,subprocess,tempfile,shutil,sys,time
TOKEN=os.environ.get('GITHUB_TOKEN',''); REPO=os.environ.get('GITHUB_REPOSITORY','Kuroshy/RusFIK-AzurPromiliaAndroid')
BASE=os.environ.get('AZUR_PATCH_BASE', r'C:\AzurPromiliaPatchBase'); PY=os.environ.get('PYTHON_EXE', sys.executable)
API='https://api.github.com'
def log(*a): print(*a, flush=True)
def gh(url, method='GET', data=None, ctype='application/json', auth=True):
    h={'User-Agent':'RusFIK-CI','Accept':'application/vnd.github+json'}
    if auth and TOKEN: h['Authorization']='Bearer '+TOKEN
    if data is not None: h['Content-Type']=ctype
    r=urllib.request.Request(url,data=data,headers=h,method=method)
    try:
        with urllib.request.urlopen(r,timeout=180) as resp: return resp.status, resp.read().decode('utf-8')
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8','replace')
def download(url,dst):
    req=urllib.request.Request(url,headers={'User-Agent':'RusFIK-CI'})
    with urllib.request.urlopen(req,timeout=300) as r, open(dst,'wb') as f:
        shutil.copyfileobj(r,f,1024*1024)
def main():
    if not TOKEN: raise SystemExit('GITHUB_TOKEN is missing')
    st,body=gh(f'{API}/repos/KiboTL/text/releases/latest',auth=False)
    if st!=200: raise SystemExit('KiboTL latest release check failed: %s %s'%(st,body[:200]))
    rel=json.loads(body); ktag=rel['tag_name']
    assets={a['name']:a['browser_download_url'] for a in rel.get('assets',[])}
    log('KiboTL latest:',ktag,'assets:',sorted(assets))
    for n in ('ru.zip','en.zip'):
        if n not in assets: raise SystemExit('KiboTL release has no '+n)
    st,body=gh(f'{API}/repos/{REPO}/releases?per_page=100')
    if st!=200: raise SystemExit('Cannot list releases: %s'%st)
    releases=json.loads(body); tags=[r['tag_name'] for r in releases]
    if any(t.startswith(ktag) for t in tags):
        log('Patch release for KiboTL %s already exists (%s) — nothing to do.'%(ktag,[t for t in tags if t.startswith(ktag)]))
        return
    n=1
    while f'{ktag}-ci{n}' in tags: n+=1
    newtag=f'{ktag}-ci{n}'
    work=tempfile.mkdtemp(prefix='rusfik_ci_')
    try:
        ru=os.path.join(work,'ru.zip'); en=os.path.join(work,'en.zip')
        log('Downloading KiboTL archives…'); download(assets['ru.zip'],ru); download(assets['en.zip'],en)
        out=os.path.join(work,'out')
        env=os.environ.copy(); env['KIBOTL_TAG']=ktag
        cmd=[PY, os.path.join(os.path.dirname(os.path.abspath(__file__)),'build_patch.py'),'--base',BASE,'--ru-zip',ru,'--en-zip',en,'--tag',newtag,'--out',out]
        log('Running builder…'); rc=subprocess.run(cmd,env=env).returncode
        if rc!=0: raise SystemExit('build_patch.py failed with code %d'%rc)
        info=json.load(open(os.path.join(out,'build_info.json'),encoding='utf-8'))
        log('Build info:',json.dumps(info))
        bodytext=('Автосборка Android-патчей из релиза KiboTL %s.\n\n- android_patch.zip (RU), SHA-256: %s\n- android_patch_en.zip (EN), SHA-256: %s\n\nТребуется ресурсы игры 36345832 (клиент 1.0.0.13). Приложения RusFIK 2.3.0+ (versionCode 6).' % (ktag, info['ru']['zipSha'], info['en']['zipSha']))
        st,body=gh(f'{API}/repos/{REPO}/releases','POST',json.dumps({'tag_name':newtag,'name':'KiboTL %s — Android (автосборка)'%ktag,'body':bodytext,'draft':False,'prerelease':False}).encode('utf-8'))
        if st not in (200,201): raise SystemExit('Create release failed: %s %s'%(st,body[:300]))
        relid=json.loads(body)['id']
        up=f'https://uploads.github.com/repos/{REPO}/releases/{relid}/assets?name='
        uploads=[('android_patch.zip',os.path.join(out,'android_patch.zip'),'application/zip'),('android_patch_en.zip',os.path.join(out,'android_patch_en.zip'),'application/zip')]
        for v in ('RU','EN'):
            p=os.path.join(BASE,'apks','RusFIK-AzurPromilia-%s.apk'%v)
            if os.path.exists(p): uploads.append(('RusFIK-AzurPromilia-%s.apk'%v,p,'application/vnd.android.package-archive'))
        for name,path,ctype in uploads:
            data=open(path,'rb').read()
            st,body=gh(up+name,'POST',data,ctype)
            if st not in (200,201): raise SystemExit('Upload failed %s: %s %s'%(name,st,body[:300]))
            log('uploaded',name,len(data),json.loads(body).get('digest'))
        st,body=gh(f'{API}/repos/{REPO}/releases/latest')
        d=json.loads(body); log('RELEASE',d.get('tag_name'),d.get('html_url'))
    finally:
        shutil.rmtree(work, ignore_errors=True)
if __name__=='__main__':
    main()
