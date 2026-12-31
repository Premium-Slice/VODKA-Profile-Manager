"""FasterMP's official manual Windows client, isolated in Multiplayer.

No bundled binaries, installer execution, game patches or unverified downloads.
The official HTTPS checksum list authenticates integrity relative to that site;
it is not an independent publisher signature.
"""
import hashlib, os, re, shutil, stat, tempfile, urllib.request, urllib.parse, zipfile
from pathlib import Path
from secure_http import open_verified
from core import MULTI, safe_tree, link, readjson, writejson, stamp

SITE='https://fastermp.app'
PAGE=SITE+'/download'
GUIDE=SITE+'/docs/install'
BASE=SITE+'/downloads/'
ARCHIVE='sixm-mod-p11.zip'
SUMS='SHA256SUMS.txt'
FILES=('sixm.dll','sixm_host.dll')
PACKAGE='FasterMP'
RECORD='fastermp.json'
LIMIT=128*1024**2

def official_url(url):
    p=urllib.parse.urlsplit(url)
    if p.scheme!='https' or p.hostname!='fastermp.app' or p.port not in (None,443) or p.username or p.password or p.query or p.fragment or p.path not in ('/downloads/'+SUMS,'/downloads/'+ARCHIVE):
        raise ValueError('Unexpected FasterMP download URL. Use the official download page.')
    return url

class OfficialRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        official_url(newurl)
        if newurl!=req.full_url:raise ValueError('Unexpected FasterMP download redirect.')
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def request(name):
    return open_verified(urllib.request.Request(official_url(BASE+name),headers={'User-Agent':'VODKA-Profile-Manager/1.0','Accept':'application/octet-stream'}),OfficialRedirect())

def checksums(raw):
    if len(raw)>65536:raise ValueError('FasterMP checksum list too large.')
    found={}
    for line in raw.decode('ascii').splitlines():
        m=re.fullmatch(r'([0-9a-fA-F]{64})[ \t]+\*?([^\r\n]+)',line.strip())
        if not m:continue
        h,name=m.groups()
        if name in (ARCHIVE,*FILES):
            if name in found:raise ValueError('Duplicate FasterMP checksum.')
            found[name]=h.lower()
    if set(found)!={ARCHIVE,*FILES}:raise ValueError('Official FasterMP ZIP or DLL checksums are missing. Review the official download page.')
    return found

def latest():
    with request(SUMS) as r:return checksums(r.read(65537))

def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()

def download(dest,expected):
    h=hashlib.sha256();n=0
    with request(ARCHIVE) as inp, Path(dest).open('xb') as out:
        while True:
            chunk=inp.read(128*1024)
            if not chunk:break
            n+=len(chunk)
            if n>LIMIT:raise ValueError('FasterMP archive exceeds the download limit.')
            h.update(chunk);out.write(chunk)
    if h.hexdigest()!=expected[ARCHIVE]:raise ValueError('FasterMP archive checksum mismatch. No package installed; retry from the official site.')

def validate_package(package,verify=False):
    """Only the two known DLLs can enter the managed runtime. No extra payload."""
    root=Path(package);mods=root/'mods';record=root/RECORD
    if not root.is_dir() or link(root) or not mods.is_dir() or link(mods) or not record.is_file() or link(record) or record.stat().st_size>16384:
        raise ValueError('Install the verified FasterMP client first.')
    if {p.name for p in root.iterdir()}!={'mods',RECORD} or {p.name for p in mods.iterdir()}!=set(FILES):
        raise ValueError('Unexpected files in the FasterMP package. Reinstall from the official source.')
    expected=readjson(record,{})
    if not isinstance(expected,dict) or set(expected)!={ARCHIVE,*FILES} or any(not isinstance(h,str) or not re.fullmatch(r'[0-9a-f]{64}',h) for h in expected.values()):
        raise ValueError('Invalid FasterMP checksum record.')
    for name in FILES:
        p=mods/name
        if not p.is_file() or link(p) or not 2<=p.stat().st_size<=LIMIT:
            raise ValueError('FasterMP DLL missing or invalid: '+name)
        if verify:
            with p.open('rb') as f:
                if f.read(2)!=b'MZ':raise ValueError('Invalid Windows DLL: '+name)
            if digest(p)!=expected[name]:raise ValueError('FasterMP package checksum mismatch: '+name+'. Reinstall from the official source.')
    return expected

def package_path(store):return store.profile(MULTI)/'mods'/PACKAGE

def installed(store):
    try:validate_package(package_path(store));return True
    except (OSError,ValueError,TypeError,KeyError):return False

def extract(archive,stage,expected):
    if Path(archive).stat().st_size>LIMIT or digest(archive)!=expected[ARCHIVE]:
        raise ValueError('FasterMP archive checksum mismatch.')
    stage.mkdir();mods=stage/'mods';mods.mkdir()
    with zipfile.ZipFile(archive) as z:
        for name in FILES:
            entries=[i for i in z.infolist() if not i.is_dir() and i.filename.replace('\\','/').split('/')[-1].casefold()==name]
            if len(entries)!=1:raise ValueError('FasterMP archive must contain exactly one '+name)
            i=entries[0]
            if stat.S_ISLNK(i.external_attr>>16) or not 2<=i.file_size<=LIMIT:raise ValueError('Invalid FasterMP DLL in archive.')
            with z.open(i) as inp,(mods/name).open('xb') as out:
                shutil.copyfileobj(inp,out,128*1024)
    writejson(stage/RECORD,expected)
    validate_package(stage,verify=True)

def install(store,source=None,check_closed=lambda:None):
    """Download/import current official ZIP, verify, then stage and archive old package."""
    check_closed()
    if (store.root/'transaction.json').exists():raise ValueError('Recover the interrupted deployment first.')
    dest=package_path(store);safe_tree(dest.parent)
    expected=latest()
    if source is None and installed(store):
        try:
            if validate_package(dest,verify=True)==expected:return 'already current'
        except (ValueError,OSError):pass
    with tempfile.TemporaryDirectory(dir=store.root) as tmp:
        src=Path(source) if source else Path(tmp)/ARCHIVE
        if source:
            safe_tree(src)
            if not src.is_file():raise ValueError('Choose the official FasterMP Windows ZIP.')
        else:download(src,expected)
        stage=dest.parent/('.fastermp-'+stamp())
        try:
            extract(src,stage,expected);check_closed()
            if (store.root/'transaction.json').exists():raise ValueError('Recover the interrupted deployment first.')
            store.commit_mod(MULTI,stage,dest,replace=True)
        finally:
            if stage.is_dir():shutil.rmtree(stage)
    return 'installed'
