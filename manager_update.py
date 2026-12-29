"""Opt-in installation of a verified, published VODKA Profile Manager release.

The copied current executable applies the replacement only after the manager
exits. It never runs a downloaded binary to install itself, never elevates,
and leaves a copy of the previous executable beside the installation.
"""
import hashlib, json, os, re, shutil, sys, time, uuid
from dataclasses import dataclass
from pathlib import Path
from core import safe_tree, link, keyname, readjson, writejson
from sixm import request
import win_runtime

REPOSITORY='Premium-Slice/VODKA-Profile-Manager'
API=f'https://api.github.com/repos/{REPOSITORY}/releases?per_page=100'
RELEASES=f'https://github.com/{REPOSITORY}/releases'
ASSET='VODKA-Profile-Manager.exe'
LIMIT=128*1024*1024
PREFIX='.vpm-update-'
HELPER='previous.exe'
CANDIDATE='candidate.exe'
PLAN='plan.json'
FLAG='--apply-manager-update'

@dataclass(frozen=True)
class Release:
    tag: str
    url: str
    size: int
    sha256: str
    @property
    def page(self):return RELEASES+'/tag/'+self.tag

def version_key(value):
    # Numeric RC ordering (rc.10 > rc.9), then stable; no unknown channels.
    if not isinstance(value,str):return None
    m=re.fullmatch(r'v?(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-rc\.(0|[1-9]\d*))?',value)
    if not m:return None
    a,b,c,rc=m.groups()
    return int(a),int(b),int(c),rc is None,int(rc or 0)

def release_info(release):
    tag=release.get('tag_name')
    if not version_key(tag) or not tag.startswith('v') or release.get('draft') is not False:
        raise ValueError('Invalid or unpublished manager release.')
    assets=[a for a in release.get('assets',[]) if a.get('name')==ASSET]
    if len(assets)!=1:raise ValueError('The published release does not contain one Windows executable.')
    a=assets[0];url=a.get('browser_download_url');size=a.get('size');digest=a.get('digest')
    expected=f'{RELEASES}/download/{tag}/{ASSET}'
    if url!=expected or type(size) is not int or not 2<=size<=LIMIT or not isinstance(digest,str) or not re.fullmatch(r'sha256:[0-9a-fA-F]{64}',digest):
        raise ValueError('Release executable lacks a valid official URL, size or SHA-256 digest. Use GitHub Releases manually.')
    return Release(tag,url,size,digest[7:].lower())

def select_release(payload,current):
    installed=version_key(current)
    if not installed:raise ValueError('Unknown installed manager version.')
    if not isinstance(payload,list):raise ValueError('Unexpected GitHub release response.')
    eligible=[]
    for r in payload:
        if not isinstance(r,dict) or r.get('draft') is not False:continue
        key=version_key(r.get('tag_name'))
        if not key or key<=installed:continue
        # Stable installations stay on stable; RC testers may receive RCs and stable.
        if installed[3] and (not key[3] or r.get('prerelease') is not False):continue
        eligible.append((key,r))
    if not eligible:return None
    return release_info(max(eligible,key=lambda x:x[0])[1])

def check(current):
    with request(API) as r:raw=r.read(8*1024*1024+1)
    if len(raw)>8*1024*1024:raise ValueError('Release response too large.')
    return select_release(json.loads(raw),current)

def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()

def verify(path,release):
    safe_tree(path)
    if not path.is_file() or path.stat().st_size!=release.size or digest(path)!=release.sha256:
        raise ValueError('Update download size or SHA-256 does not match GitHub.')
    with path.open('rb') as f:
        if f.read(2)!=b'MZ':raise ValueError('The update is not a Windows executable.')

def download(release,dest,progress=lambda n,t:None):
    # Reject forged Release objects as well as bad metadata.
    release_info({'tag_name':release.tag,'draft':False,'assets':[{'name':ASSET,'browser_download_url':release.url,'size':release.size,'digest':'sha256:'+release.sha256}]})
    total=0;h=hashlib.sha256()
    with request(release.url) as inp, dest.open('xb') as out:
        while True:
            block=inp.read(128*1024)
            if not block:break
            total+=len(block)
            if total>release.size:raise ValueError('Update exceeds published size.')
            h.update(block);out.write(block);progress(total,release.size)
        out.flush();os.fsync(out.fileno())
    if total!=release.size or h.hexdigest()!=release.sha256:raise ValueError('Update size or SHA-256 verification failed.')
    verify(dest,release)

def prepare(target,release,current,progress=lambda n,t:None):
    """Stage on the same volume; failure leaves the running executable untouched."""
    target=Path(target)
    if not target.is_absolute() or target.suffix.casefold()!='.exe' or not target.is_file() or link(target):
        raise ValueError('Automatic installation requires a real standalone Windows executable.')
    if version_key(release.tag)<=version_key(current):raise ValueError('Refusing a downgrade or same-version update.')
    folder=target.parent/(PREFIX+uuid.uuid4().hex);folder.mkdir()
    try:
        original=digest(target)
        shutil.copy2(target,folder/HELPER)
        if digest(folder/HELPER)!=original:raise ValueError('Cannot verify the previous executable.')
        download(release,folder/CANDIDATE,progress)
        writejson(folder/PLAN,{'target':target.name,'current':current,'original':original,'release':dict(tag=release.tag,url=release.url,size=release.size,sha256=release.sha256)})
        return folder
    except Exception:
        shutil.rmtree(folder);raise

def inspect_plan(helper,current):
    helper=Path(helper)
    folder=helper.parent
    if helper.name!=HELPER or not re.fullmatch(re.escape(PREFIX)+r'[0-9a-f]{32}',folder.name) or link(folder) or link(helper):
        raise ValueError('Invalid update helper location.')
    safe_tree(folder)
    p=readjson(folder/PLAN,{})
    name=p.get('target','')
    if not isinstance(name,str) or keyname(name)!=name or not name.lower().endswith('.exe'):raise ValueError('Invalid update target.')
    target=folder.parent/name;candidate=folder/CANDIDATE
    release=Release(**p['release'])
    release_info({'tag_name':release.tag,'draft':False,'assets':[{'name':ASSET,'browser_download_url':release.url,'size':release.size,'digest':'sha256:'+release.sha256}]})
    if p['current']!=current or version_key(release.tag)<=version_key(current):raise ValueError('Unexpected update version.')
    if not target.is_file() or link(target) or digest(helper)!=p['original'] or digest(target)!=p['original']:
        raise ValueError('The installed executable changed; no replacement was made.')
    verify(candidate,release)
    return target,candidate,release

def launch_helper(folder):
    win_runtime.launch_external(Path(folder)/HELPER,os.environ,args=(FLAG,))

def replace_verified(helper,current,check_closed=lambda:None,timeout=60):
    """Called with the instance lock held. Atomic replace, no in-place writes."""
    target,candidate,release=inspect_plan(helper,current)
    end=time.monotonic()+timeout
    while True:
        check_closed()
        try:os.replace(candidate,target);return target
        except PermissionError:
            # A PyInstaller one-file bootloader can hold the original image briefly.
            if time.monotonic()>=end:raise ValueError('The previous executable is still in use. Close it and retry.')
            time.sleep(.25)

def restore_previous(helper,target):
    """Restore the previous executable if starting the replacement fails."""
    stage=Path(helper).parent/'restore.part'
    try:
        shutil.copy2(helper,stage);os.replace(stage,target)
    finally:
        if stage.exists():stage.unlink()

def apply_helper(root,current,check_closed):
    """Windows-only: wait for the original manager to release its instance lock."""
    if os.name!='nt' or not getattr(sys,'frozen',False):raise ValueError('Automatic installation is available in the Windows EXE only.')
    import msvcrt
    helper=Path(sys.executable);inspect_plan(helper,current)
    lock_path=Path(root)/'instance.lock'
    deadline=time.monotonic()+60
    with lock_path.open('r+b') as lock:
        while True:
            try:lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1);break
            except OSError:
                if time.monotonic()>=deadline:raise ValueError('Close Profile Manager before applying the update.')
                time.sleep(.25)
        try:
            if (Path(root)/'transaction.json').exists():raise ValueError('Recover interrupted deployment before updating.')
            target=replace_verified(helper,current,check_closed)
        finally:
            lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)
    try:win_runtime.launch_external(target,os.environ)
    except Exception:
        restore_previous(helper,target)
        raise ValueError('The new version could not start. The previous executable was restored.')
    # The previous executable is intentionally retained for manual recovery.
