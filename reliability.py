"""Conservative backup/catalog and per-package configuration helpers.
No game-format parsing or executable updates.
"""
import hashlib, re, shutil, os
from pathlib import Path
from core import STORY, MULTI, stamp, safe_tree, copytree, keyname, readjson, writejson, slots

CONFIG_EXT={'.ini','.json','.cfg','.toml','.yaml','.yml','.xml','.conf'}
STAMP_RE=r'\d{8}-\d{6}-[a-f0-9]{6}'

def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def tree_signature(p):
    safe_tree(p)
    if not p.exists():return None
    return tuple((q.relative_to(p).as_posix(), None if q.is_dir() else digest(q)) for q in sorted(p.rglob('*')))

def config_manifest(store,n):
    """Only unique, already packaged config files get an ownership record."""
    if n in (STORY,MULTI):return []
    owners={}
    for package in store.mods(n):
        if package.name in store.cfg['profiles'][n].get('disabled',[]):continue
        root=package/'mods' if package.is_dir() and (package/'mods').is_dir() else package
        files=root.rglob('*') if root.is_dir() else [root]
        for q in files:
            if not q.is_file():continue
            rel=(q.relative_to(root) if root!=package or root.is_file() else Path(package.name)/q.relative_to(root))
            if root.is_file():rel=Path(package.name)
            owners.setdefault(rel.as_posix().casefold(),[]).append((q,rel))
    out=[]
    for matches in owners.values():
        if len(matches)!=1:continue
        q,rel=matches[0]
        if q.suffix.lower() in CONFIG_EXT and q.stat().st_size<=16*1024**2:
            out.append({'library':q.relative_to(store.profile(n)/'mods').as_posix(),'live':rel.as_posix(),'hash':digest(q)})
    return out

def sync_configs(store,active,runtime):
    """Copy back only owned config bytes; never copy binaries, scripts or new files.
    Skip a config if the library was edited separately since deployment.
    """
    n=active['profile'];changed=0;skipped=0
    if n in (STORY,MULTI):return changed,skipped
    for rec in active.get('configs',[]):
        library=store.profile(n)/'mods'; live_root=runtime/'mods'
        src=live_root/rec['live']; dst=library/rec['library']
        if not src.resolve().is_relative_to(live_root.resolve()) or not dst.resolve().is_relative_to(library.resolve()):raise ValueError('Unsafe mod configuration path.')
        if not src.is_file() or not dst.is_file() or src.suffix.lower() not in CONFIG_EXT or dst.suffix.lower() not in CONFIG_EXT:continue
        safe_tree(live_root);safe_tree(library)
        if src.stat().st_size>16*1024**2:skipped+=1;continue
        current=digest(dst); incoming=digest(src)
        if current==incoming:rec['hash']=current;continue
        if current!=rec['hash']:skipped+=1;continue
        # Preserve original config before replacing, using a temporary sibling.
        archive=store.root/'archive'/('config-'+stamp());archive.mkdir()
        copytree(dst,archive/dst.name);writejson(archive/'origin.json',{'profile':n,'path':rec['library'],'automatic_kind':'config'})
        temp=dst.with_name('.vpm-config-'+stamp())
        try:
            copytree(src,temp);os.replace(temp,dst)
        finally:
            if temp.exists():temp.unlink()
        rec['hash']=incoming;changed+=1
    if changed:
        store.save();prune_automatic(store)
    return changed,skipped

def catalog(store):
    rows=[]
    for kind,folder in [('backup',store.root/'backups'),('archive',store.root/'archive')]:
        for p in folder.iterdir():
            if p.is_symlink():continue
            if p.is_file():
                if kind=='archive':rows.append({'path':p,'kind':'files','owner':None,'name':p.name,'size':p.stat().st_size,'time':p.stat().st_mtime,'reason':'Legacy raw archive'})
                continue
            try:
                safe_tree(p); meta=readjson(p/'origin.json',{})
                typ=kind;owner=(meta.get('active') or {}).get('profile') or meta.get('profile');name=''
                if kind=='archive':
                    meta=readjson(p/'vpm-archive.json',meta)
                    owner=meta.get('profile') or owner
                    if (p/'package').exists() and meta.get('package') and owner:
                        typ='mod';name=meta['package']
                    elif (p/'snapshots').is_dir() and (p/'data').is_dir():
                        typ='profile';owner=owner or re.sub(r'-'+STAMP_RE+r'$','',p.name)
                    elif p.name.startswith('sync-') and (p/'data').is_dir() and (p/'origin.json').is_file():
                        typ='save';name='Previous synchronized progress'
                    elif p.name.startswith('save-') and (p/'meta.json').is_file() and (p/'data').is_dir():
                        typ='save';name=readjson(p/'meta.json',{}).get('name','')
                    else:typ='files';name=meta.get('reason') or p.name
                elif not (p/'data').is_dir() or not (p/'origin.json').is_file():typ='files';name='Incomplete backup · '+p.name
                size=sum(q.stat().st_size for q in p.rglob('*') if q.is_file());rows.append({'path':p,'kind':typ,'owner':owner,'name':name,'size':size,'time':p.stat().st_mtime,'reason':meta.get('reason','')})
            except (OSError,ValueError):continue
    return sorted(rows,key=lambda r:r['time'],reverse=True)

def restore(store,row,dest=None):
    p=Path(row['path']);kind=row['kind'];safe_tree(p)
    base=store.root/('backups' if kind=='backup' else 'archive')
    if p.parent!=base or not p.is_dir():raise ValueError('Recovery item no longer exists.')
    if kind=='profile':
        name=keyname(row['owner'] or 'Recovered profile')
        if name.casefold() in (STORY.casefold(),'vanilla'):raise ValueError('Cannot replace Vanilla.')
        i=2;original=name
        while any(q.name.casefold()==name.casefold() for q in store.profiles.iterdir()):name=f'{original} (Restored {i})';i+=1
        target=store.profiles/name;temp=store.root/('restore-'+stamp());copytree(p,temp)
        try:
            meta=readjson(temp/'vpm-archive.json',{}).get('settings',{})
            if (temp/'vpm-archive.json').exists():(temp/'vpm-archive.json').unlink()
            temp.rename(target);store.cfg['profiles'][name]=meta or {'icon':'gamepad-2','caption':'Independent saves · Recovered profile','labels':{},'disabled':[]}
            store.cfg['removed']=[n for n in store.cfg.get('removed',[]) if n!=name];store.discover()
        except Exception:
            if temp.exists():shutil.rmtree(temp)
            raise
        return name,None
    if kind=='mod':
        meta=readjson(p/'origin.json',{});n=meta.get('profile');name=keyname(meta.get('package',''))
        if n==STORY:raise ValueError('Cannot restore mods into Vanilla.')
        if n==MULTI:
            from fastermp import PACKAGE,validate_package
            if name!=PACKAGE:raise ValueError('Retired multiplayer packages cannot be restored into FasterMP.')
            validate_package(p/'package',verify=True)
        dst=store.profile(n)/'mods'/name;stage=dst.parent/('.restore-'+stamp());copytree(p/'package',stage)
        profile=store.cfg['profiles'][n];old=list(profile.get('disabled',[]))
        try:
            if isinstance(meta.get('disabled'),bool):
                profile['disabled']=[x for x in old if x.casefold()!=name.casefold()]+([name] if meta['disabled'] else [])
                store.save()
            store.commit_mod(n,stage,dst,replace=True)
        except Exception:
            if profile['disabled']!=old:
                profile['disabled']=old;store.save()
            raise
        finally:
            if stage.is_dir():shutil.rmtree(stage)
            elif stage.exists():stage.unlink()
        return n,None
    if kind not in ('backup','save'):raise ValueError('This item contains raw recovery files. Use Open location to inspect or manually recover it.')
    store.profile(dest)
    if not slots(p/'data'):raise ValueError('No committed save data in this item.')
    sn=store.import_save(dest,p/'data');out=store.profile(dest)/'snapshots'/sn/'meta.json';meta=readjson(out,{})
    if kind=='save':
        old=readjson(p/'meta.json',{});meta.update(name=(old.get('name') or row.get('name') or meta['name'])+' (Restored)')
        if old.get('slot') in [k for k,_,_ in slots(p/'data')]:meta['slot']=old['slot']
    else:meta['name']='Recovered '+p.name
    writejson(out,meta);return dest,sn


def _automatic_groups(store,legacy=False):
    """Group only recognized automatic history. Unknown/explicit backups stay protected."""
    groups={}
    for folder in (store.root/'backups',store.root/'archive'):
        from core import link
        if link(folder):continue
        for p in folder.iterdir():
            try:
                if not p.is_dir() or p.is_symlink():continue
                # On Windows, reject directory junctions as well.
                if link(p) or str(p)==store.cfg.get('setup_backup'):continue
                meta=readjson(p/'origin.json',{});kind=meta.get('automatic_kind');active=meta.get('active') or {};owner=active.get('profile') or meta.get('profile')
                if not kind and legacy:
                    if folder.name=='backups' and meta.get('reason')=='Before switch' and (p/'data').is_dir() and (p/'runtime').is_dir():kind='deployment'
                    elif p.name.startswith('sync-') and meta.get('reason')=='Previous synchronized progress' and (p/'data').is_dir():kind='sync'
                    elif p.name.startswith('config-') and meta.get('path'):kind='config'
                if not owner or not isinstance(owner,str):continue
                if kind=='deployment' and folder.name=='backups' and (p/'data').is_dir() and (p/'runtime').is_dir():key=(kind,owner)
                elif kind=='sync' and folder.name=='archive' and (p/'data').is_dir():key=(kind,owner,active.get('snapshot'))
                elif kind=='config' and folder.name=='archive' and isinstance(meta.get('path'),str) and meta['path']:key=(kind,owner,meta['path'])
                else:continue
                groups.setdefault(key,[]).append(p)
            except (OSError,ValueError,TypeError):continue
    for paths in groups.values():paths.sort(key=lambda p:(p.stat().st_mtime_ns,p.name),reverse=True)
    return groups

def routine_keep(store):
    try:return max(1,min(20,int(store.cfg.get('routine_backup_keep',1))))
    except (TypeError,ValueError):return 1

def matching_routine_backup(store,active,title,runtime):
    """Reuse a recent exact byte-for-byte safety copy instead of writing it again."""
    def sig(p):
        if not p.exists():return None
        safe_tree(p)
        return ('file',digest(p)) if p.is_file() else ('dir',tree_signature(p))
    for p in _automatic_groups(store).get(('deployment',active['profile']),[])[:routine_keep(store)]:
        try:
            safe_tree(p);meta=readjson(p/'origin.json',{})
            if meta.get('active',{}).get('snapshot')!=active.get('snapshot') or meta.get('source')!=str(title):continue
            if all(sig(base/k)==sig(p/part/k) for base,part,keys in ((title,'data',('saves','storage')),(runtime,'runtime',('mods','xinput1_4.dll'))) for k in keys):return p
        except (OSError,ValueError):continue
    return None

def prune_automatic(store):
    """Only expire newly created rolling copies after successful transactions.
    Never delete legacy/unknown history, manually deleted items or the setup backup.
    A pruning error must not invalidate a successfully committed operation.
    """
    if (store.root/'transaction.json').exists():return
    try:
        for paths in _automatic_groups(store).values():
            for p in paths[routine_keep(store):]:
                try:safe_tree(p);shutil.rmtree(p)
                except (OSError,ValueError):pass
    except (OSError,ValueError):pass

def review_automatic_cleanup(store,keep):
    """Explicit review of older legacy and rolling copies, including sync/config history."""
    if (store.root/'transaction.json').exists():raise ValueError('Recover the interrupted transaction before cleaning backups.')
    candidates={p for paths in _automatic_groups(store,legacy=True).values() for p in paths[max(1,int(keep)):]}
    return [r for r in catalog(store) if r['path'] in candidates]

def cleanup_candidates(store,keep):
    """Review-only retention: never select initial, unknown-origin, latest or journal backup."""
    if (store.root/'transaction.json').exists():raise ValueError('Recover the interrupted transaction before cleaning backups.')
    rows=[r for r in catalog(store) if r['kind']=='backup']; keep=max(1,int(keep));protected=store.cfg.get('setup_backup');seen={};out=[];oldest={r['owner']:r['path'] for r in rows if r['owner']}
    for r in rows:
        owner=r['owner'];seen[owner]=seen.get(owner,0)+1
        if owner and seen[owner]>keep and str(r['path'])!=protected and r!=rows[0] and r['path']!=oldest[owner] and r.get('reason')!='Initial setup':out.append(r)
    return out


def delete_recovery(store,row):
    """Only catalogued recovery entries; reject transaction and initial safety backup."""
    if (store.root/'transaction.json').exists():raise ValueError('Recover the interrupted transaction first.')
    p=Path(row['path']); base=p.parent
    if base not in (store.root/'backups',store.root/'archive'):raise ValueError('Invalid recovery location.')
    if p.parent!=base or not p.exists():raise ValueError('Invalid recovery location.')
    safe_tree(base);safe_tree(p)
    if str(p)==store.cfg.get('setup_backup') or row.get('reason')=='Initial setup':raise ValueError('The initial safety backup is protected.')
    if not any(r['path']==p and r['kind']==row['kind'] for r in catalog(store)):raise ValueError('Recovery item is no longer available.')
    shutil.rmtree(p) if p.is_dir() else p.unlink()

