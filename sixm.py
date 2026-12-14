"""Opt-in downloader for the original SixM Windows installer. No silent execution."""
import hashlib, json, os, re, urllib.request, urllib.parse
from pathlib import Path

REPOSITORY='Vice-City-Multiplayer/VIMP'
LEGACY_REPOSITORY='rodyherrera/SixM'
CURRENT_TAG='v0.10.0'
CURRENT_DIGEST='68f968437f57bbd0ca8507926277b0b74a7b8f42192c5800598a791caafab8f7'
CURRENT_API=f'https://api.github.com/repos/{REPOSITORY}/releases/tags/{CURRENT_TAG}'
RELEASE=f'https://github.com/{REPOSITORY}/releases/tag/v0.8.1'
API=f'https://api.github.com/repos/{REPOSITORY}/releases/tags/v0.8.1'
ASSET=f'https://github.com/{REPOSITORY}/releases/download/v0.8.1/SixM-Setup.exe'
# SHA-256 independently checked against the published expanded release assets.
PINNED_DIGEST='6722093465cc46a178581c3cf3f5501a970006199f629843678f1d797c6ffbc7'
ALLOWED_ASSETS={f'https://github.com/{repo}/releases/download/v0.8.1/{name}'.casefold()
                for repo in (REPOSITORY,LEGACY_REPOSITORY)
                for name in ('SixM-Setup.exe','SixM-Setup-0.8.1.exe')}
LIMIT=250*1024*1024
HOSTS={'github.com','api.github.com','release-assets.githubusercontent.com','objects.githubusercontent.com','github-releases.githubusercontent.com'}

def check_url(url):
    p=urllib.parse.urlsplit(url)
    if p.scheme!='https' or p.hostname not in HOSTS or p.username or p.password or p.port not in (None,443):
        raise ValueError('Unexpected download host. Use the official release page manually.')
    return url

class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        check_url(newurl)
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def request(url):
    op=urllib.request.build_opener(SafeRedirect())
    return op.open(urllib.request.Request(check_url(url),headers={'User-Agent':'VODKA-Profile-Manager/0.5','Accept':'application/vnd.github+json' if urllib.parse.urlsplit(url).hostname=='api.github.com' else 'application/octet-stream'}),timeout=25)

def asset_info(payload):
    if payload.get('tag_name')!='v0.8.1' or payload.get('draft') or payload.get('prerelease'):
        raise ValueError('Unexpected SixM release metadata.')
    matches=[a for a in payload.get('assets',[]) if a.get('name')=='SixM-Setup.exe']
    if not matches:matches=[a for a in payload.get('assets',[]) if a.get('name')=='SixM-Setup-0.8.1.exe']
    if len(matches)!=1:raise ValueError('The official Windows installer is not listed.')
    a=matches[0]; u=a.get('browser_download_url','')
    if u.casefold() not in ALLOWED_ASSETS or u.rsplit('/',1)[-1]!=a['name']:raise ValueError('Unrecognized SixM installer location. Automatic installation stopped; use Official release to review the source.')
    check_url(u)
    size=a.get('size'); digest=a.get('digest') or ''
    if not isinstance(size,int) or not 1<=size<=LIMIT:raise ValueError('Unexpected installer size.')
    if not re.fullmatch(r'sha256:[a-fA-F0-9]{64}',digest):
        raise ValueError('GitHub does not publish a SHA-256 digest for this asset. Automatic installation is disabled; use the official release manually.')
    expected=digest.split(':')[1].lower()
    if expected!=PINNED_DIGEST:raise ValueError('The published installer fingerprint has changed. Automatic installation stopped; review the official release.')
    return u,size,expected

def current_asset_info(payload):
    if payload.get('tag_name')!=CURRENT_TAG or payload.get('draft') or payload.get('prerelease'):raise ValueError('Unexpected VIMP release metadata.')
    matches=[a for a in payload.get('assets',[]) if a.get('name')=='VIMP-Setup.exe']
    if not matches:matches=[a for a in payload.get('assets',[]) if a.get('name')=='VIMP-Setup-0.10.0.exe']
    if len(matches)!=1:raise ValueError('Official VIMP installer not found.')
    a=matches[0];u=a.get('browser_download_url','');size=a.get('size');digest=a.get('digest') or ''
    if u.casefold()!=f'https://github.com/{REPOSITORY}/releases/download/{CURRENT_TAG}/{a["name"]}'.casefold():raise ValueError('Unrecognized VIMP installer location.')
    check_url(u)
    if not isinstance(size,int) or not 1<=size<=LIMIT or digest.lower()!='sha256:'+CURRENT_DIGEST:raise ValueError('VIMP installer size or pinned fingerprint mismatch.')
    return u,size,CURRENT_DIGEST

def latest_asset_info(payload):
    """Allow new official stable releases only with exact asset URL and published digest.
    Known pinned release retains its stronger fixed-digest check.
    """
    tag=payload.get('tag_name','')
    if not re.fullmatch(r'v\d+\.\d+\.\d+',tag) or payload.get('draft') or payload.get('prerelease'):raise ValueError('Unexpected VIMP release metadata.')
    if tag==CURRENT_TAG:
        u,size,digest=current_asset_info(payload);return u,size,digest,tag
    if tag=='v0.8.1':
        u,size,digest=asset_info(payload);return u,size,digest,tag
    names={'VIMP-Setup.exe',f'VIMP-Setup-{tag[1:]}.exe'};matches=[a for a in payload.get('assets',[]) if a.get('name') in names]
    if len(matches)!=1:raise ValueError('Official VIMP installer not uniquely identified.')
    a=matches[0];u=a.get('browser_download_url','');size=a.get('size');digest=a.get('digest') or ''
    if u.casefold()!=f'https://github.com/{REPOSITORY}/releases/download/{tag}/{a["name"]}'.casefold():raise ValueError('Unrecognized installer location.')
    check_url(u)
    if not isinstance(size,int) or not 0<size<=LIMIT or not re.fullmatch(r'sha256:[a-fA-F0-9]{64}',digest):raise ValueError('No verified installer digest or valid size; use the official release manually.')
    return u,size,digest.split(':')[1].lower(),tag

def download_latest(folder,progress=lambda n,t:None,cancel=lambda:False):
    with request(f'https://api.github.com/repos/{REPOSITORY}/releases/latest') as response:payload=json.loads(response.read(2*1024*1024))
    u,size,digest,tag=latest_asset_info(payload)
    return _download(u,size,digest,tag,folder,progress,cancel)

def download(folder,progress=lambda n,t:None,cancel=lambda:False):
    with request(CURRENT_API) as response:payload=json.loads(response.read(2*1024*1024))
    url,size,expected=current_asset_info(payload)
    return _download(url,size,expected,CURRENT_TAG,folder,progress,cancel)

def _download(url,size,expected,tag,folder,progress,cancel):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    dest=folder/f'VIMP-Setup-{tag}.exe';part=folder/f'VIMP-Setup-{tag}.part'
    h=hashlib.sha256();total=0
    try:
        with request(url) as response, part.open('wb') as out:
            while True:
                if cancel():raise InterruptedError('Download canceled.')
                b=response.read(128*1024)
                if not b:break
                total+=len(b)
                if total>size:raise ValueError('Download is larger than expected.')
                h.update(b);out.write(b);progress(total,size)
        if cancel():raise InterruptedError('Download canceled.')
        if total!=size or h.hexdigest()!=expected:raise ValueError('Installer size or SHA-256 verification failed.')
        with part.open('rb') as f:
            if f.read(2)!=b'MZ':raise ValueError('Not a Windows executable.')
        os.replace(part,dest);return dest,expected
    finally:
        if part.exists():part.unlink()

def locate():
    roots=[]
    for k in ('LOCALAPPDATA','ProgramFiles','ProgramFiles(x86)'):
        if os.environ.get(k):
            p=Path(os.environ[k]);roots.extend([p/'SixM',p/'Programs'/'SixM',p/'sixm-launcher',p/'Programs'/'sixm-launcher',p/'VIMP',p/'Programs'/'VIMP',p/'vimp-launcher',p/'Programs'/'vimp-launcher'])
    if os.name=='nt':
        import winreg
        for hive in (winreg.HKEY_CURRENT_USER,winreg.HKEY_LOCAL_MACHINE):
            for sub in (r'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall',r'SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall'):
                try:
                    with winreg.OpenKey(hive,sub) as k:
                        for i in range(winreg.QueryInfoKey(k)[0]):
                            try:
                                with winreg.OpenKey(k,winreg.EnumKey(k,i)) as e:
                                    if not any(n in str(winreg.QueryValueEx(e,'DisplayName')[0]).casefold() for n in ('sixm','vimp')):continue
                                    for key in ('InstallLocation','DisplayIcon'):
                                        try:
                                            v=str(winreg.QueryValueEx(e,key)[0]);p=Path(re.sub(r',-?\d+$','',v).strip('"'));roots.append(p.parent if p.suffix.lower()=='.exe' else p)
                                        except OSError:pass
                            except OSError:pass
                except OSError:pass
    out=[]
    for p in roots:
        for n in ('SixM.exe','sixm-launcher.exe','SixM Launcher.exe','VIMP.exe','vimp-launcher.exe','VIMP Launcher.exe'):
            x=p/n
            if x.is_file() and x not in out:out.append(x)
    return out
