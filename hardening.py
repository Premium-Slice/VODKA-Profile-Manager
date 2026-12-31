"""Release safeguards; no game format changes."""
import hashlib, json, os, re, shutil, tempfile
from datetime import datetime
from pathlib import Path
from core import safe_tree, stamp, copytree, unpack, keyname, readjson, writejson, PINNED

VERSION='1.0.0-rc.9'

def size(path):
    path=Path(path);safe_tree(path)
    if path.is_file():return path.stat().st_size
    return sum(p.stat().st_size for p in path.rglob('*') if p.is_file()) if path.exists() else 0

def space(requirements):
    """Aggregate requirements per filesystem, including simultaneous staged copies."""
    volumes={}
    for path,needed in requirements:
        p=Path(path)
        while not p.exists():p=p.parent
        key=(p.stat().st_dev,p.drive.casefold())
        old=volumes.get(key,(p,0));volumes[key]=(p,old[1]+needed)
    for p,needed in volumes.values():
        reserve=64*1024**2
        if shutil.disk_usage(p).free < needed+reserve:
            raise ValueError(f'Insufficient free disk space. Need approximately {(needed+reserve)/1048576:.0f} MiB on the affected drive (including safety reserve). No live files changed.')

def preflight(store,n,sn):
    title,_,runtime=store.paths();live=sum(size(title/k) for k in ('saves','storage'));mods=sum(size(runtime/k) for k in ('mods','xinput1_4.dll'))
    incoming=0 if n==PINNED[1] else size(store.data(n,sn))
    packages=sum(size(q) for q in store.mods(n))
    # Manager: initial capture, sync staging, backup, and prepared incoming tree.
    # Destination: staged new files; existing live bytes already occupy disk.
    space([(store.root,live*3+mods*2+incoming+packages),(title,incoming+live),(runtime,packages)])

def inventory(p):
    """Fast metadata signature for pending UI state; not a security checksum."""
    p=Path(p);safe_tree(p)
    if not p.exists():return []
    if p.is_file():return [[p.name,p.stat().st_size,p.stat().st_mtime_ns]]
    return [[q.relative_to(p).as_posix(),q.stat().st_size,q.stat().st_mtime_ns] for q in sorted(p.rglob('*')) if q.is_file()]

def desired(store,n,snapshot):
    return {'profile':n,'snapshot':snapshot,'mods':[[q.name,inventory(q)] for q in store.mods(n) if n==PINNED[1] or q.name not in store.cfg['profiles'][n].get('disabled',[])]}

def runtime_state(store):
    _,_,runtime=store.paths()
    return {k:inventory(runtime/k) for k in ('mods','xinput1_4.dll')}

def path_state(store):
    title,exe,runtime=store.paths()
    return {'title':str(title),'launcher':str(exe),'runtime':str(runtime),'executables':[[p.name,p.stat().st_size,p.stat().st_mtime_ns] for p in (exe,runtime/'vodka.exe')]}

def native_multiplayer(runtime):
    """Detect FasterMP and retired VIMP native files outside Multiplayer."""
    mods=Path(runtime)/'mods'
    if not mods.is_dir():return False
    names={q.name.casefold() for q in mods.iterdir()}
    return bool(names & {'vimp.asi','sixm.asi','vodkamp.asi','sixm.dll','sixm_host.dll','sixm.dll.new','sixm_host.dll.new','.sixm-launcher-state.json','.sixm-launcher.lock'} or
                (mods/'VIMP'/'mods-state.json').is_file() or
                (mods/'SixM'/'mods-state.json').is_file() or '.vimp-disabled' in names)

def review_reason(store):
    """Check only at rest; never automatically trust new executables or foreign saves."""
    a=store.cfg.get('active')
    if not a:return ''
    try:
        current=path_state(store)
        reasons=[]
        if a.get('path_state') and a['path_state']!=current:
            reasons.append('VODKA installation or executable changed since deployment.')
        if a['profile']!=PINNED[1] and native_multiplayer(current['runtime']):
            reasons.append('FasterMP or legacy VIMP multiplayer files are active outside the selected profile.')
        return ' '.join(reasons)
    except (OSError,ValueError,KeyError,TypeError):
        return 'The deployed VODKA installation is no longer available.'
    return ''

def pending(store,n,sn):
    a=store.cfg.get('active') or {}
    if not n or a.get('profile')!=n:return bool(n)
    try:
        if a.get('snapshot')!=sn or review_reason(store):return True
        # Older deployments lack a baseline; show pending only when a recorded baseline differs.
        return (('desired' in a and a['desired']!=desired(store,n,sn)) or ('runtime_state' in a and a['runtime_state']!=runtime_state(store)) or ('path_state' in a and a['path_state']!=path_state(store)))
    except (OSError,ValueError,KeyError):return True

def log(store,action):
    # Open and close each entry: no lingering Windows file handle or leaked test directory.
    try:
        folder=store.root/'logs';folder.mkdir(exist_ok=True);safe_tree(folder);p=folder/'manager.log'
        if p.exists() and p.stat().st_size>512*1024:
            for i in (2,1):
                old=folder/f'manager.log.{i}'
                if old.exists():os.replace(old,folder/f'manager.log.{i+1}')
            os.replace(p,folder/'manager.log.1')
        with p.open('a',encoding='utf-8') as f:f.write(datetime.now().isoformat(timespec='seconds')+' '+action.replace('\n',' ')+'\n')
    except (OSError,ValueError):pass # A logging error must not invalidate a successful deployment.

def diagnostics(store):
    # Build an allowlisted report, rather than attempting to redact arbitrary logs.
    a=store.cfg.get('active') or {}
    return '\n'.join([f'VODKA Profile Manager {VERSION}',f'OS: {os.name}',f'Profiles: {len(list(store.profiles.iterdir()))}',f'Initialized: {bool(store.cfg.get("initialized"))}',f'Managed deployment present: {bool(a)}',f'Interrupted transaction: {(store.root/"transaction.json").exists()}',f'FasterMP configured: {bool(store.mods(PINNED[1]))}',f'Manager storage: {size(store.root)/1048576:.1f} MiB'])

def export_profile(store,n,out,include_mods=False):
    import zipfile
    src=store.profile(n);out=Path(out);safe_tree(src)
    if out.resolve().is_relative_to(store.root):raise ValueError('Choose an export destination outside manager data.')
    if out.exists():raise ValueError('Choose a new export filename.')
    settings=store.cfg['profiles'][n];meta={'format':1,'name':n,'icon':settings.get('icon'),'caption':settings.get('caption'),'labels':settings.get('labels',{}),'hidden':settings.get('hidden',[]),'disabled':settings.get('disabled',[]) if include_mods else []}
    try:
        with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
            z.writestr('vpm-profile.json',json.dumps(meta))
            for part in ('data','snapshots','mods') if include_mods else ('data','snapshots'):
                for f in (src/part).rglob('*'):
                    if f.is_file():z.write(f,'profile/'+f.relative_to(src).as_posix())
    except Exception:
        if out.exists():out.unlink()
        raise

def import_profile(store,src):
    import zipfile
    with tempfile.TemporaryDirectory(dir=store.root) as t:
        temp=Path(t);unpack(Path(src),temp);m=readjson(temp/'vpm-profile.json',{})
        if m.get('format')!=1:raise ValueError('Unsupported profile archive.')
        original=keyname(str(m.get('name','Imported profile')));n=original
        if n.casefold() in {x.casefold() for x in (*PINNED,'Vanilla')}:n=original+' (Imported)'
        base=n;i=2
        while any(q.name.casefold()==n.casefold() for q in store.profiles.iterdir()):n=f'{base} ({i})';i+=1
        payload=temp/'profile';safe_tree(payload)
        if not payload.exists():payload.mkdir() # A valid empty profile ZIP has no file entries.
        # Only known data roots; never import active/deployment/path metadata.
        stage=store.root/('profile-import-'+stamp());stage.mkdir()
        try:
            for part in ('data','snapshots','mods'):
                if (payload/part).is_dir():copytree(payload/part,stage/part)
                else:(stage/part).mkdir()
            labels=m.get('labels',{});hidden=m.get('hidden',[]);disabled=m.get('disabled',[])
            if not isinstance(labels,dict) or not all(isinstance(k,str) and isinstance(v,str) for k,v in labels.items()) or not all(isinstance(v,list) and all(isinstance(x,str) for x in v) for v in (hidden,disabled)):raise ValueError('Invalid profile metadata.')
            # Snapshot metadata is untrusted; only relative native slot paths allowed.
            for q in (stage/'snapshots').iterdir():
                if not q.is_dir():raise ValueError('Invalid snapshot directory.')
                rec=readjson(q/'meta.json',{});slot=rec.get('slot','')
                if not (q/'data').exists():(q/'data').mkdir()
                if not isinstance(slot,str) or (slot and not (q/'data'/slot).resolve().is_relative_to((q/'data').resolve())):raise ValueError('Unsafe snapshot slot.')
            icons={'gamepad-2','book-open','flame','users','flask-conical','car','camera','shield','zap','globe','star','skull','rocket','wrench','map'}
            icon=m.get('icon');meta={'icon':icon if isinstance(icon,str) and icon in icons else 'gamepad-2','caption':str(m.get('caption') or 'Independent saves · Imported profile')[:200],'labels':labels,'hidden':hidden,'disabled':disabled}
            stage.rename(store.profiles/n);store.cfg['profiles'][n]=meta;store.discover();return n
        finally:
            if stage.exists():shutil.rmtree(stage)

