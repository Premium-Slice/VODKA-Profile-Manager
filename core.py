"""Filesystem engine. No game code, save editing, or network access."""
import hashlib, json, os, re, shutil, stat, tempfile, time, uuid, zipfile
from pathlib import Path, PurePosixPath
from datetime import datetime

TITLE='7952987A'
STORY='Story Mode'
MULTI='Multiplayer'
PINNED=(STORY,MULTI)
DEFAULTS={STORY:('book-open','Original campaign · Unmodified'), 'Sandbox':('flame','Independent saves · Kerosene (God Mode/Client Menu)'), 'Multiplayer':('users','FasterMP (Multiplayer Mod)')}

def stamp(): return datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:6]
def keyname(s):
    s=s.strip()
    if not s or s in ('.','..') or s.endswith('.') or re.search(r'[<>:"/\\|?*\x00-\x1f]',s) or s.split('.')[0].upper() in {'CON','PRN','AUX','NUL',*[f'COM{i}' for i in range(1,10)],*[f'LPT{i}' for i in range(1,10)]}:
        raise ValueError('Choose a valid Windows folder name.')
    return s

def link(p):
    return p.is_symlink() or bool(getattr(p.lstat(),'st_file_attributes',0)&0x400)
def safe_tree(p):
    if not p.exists() and not p.is_symlink(): return
    if link(p): raise ValueError(f'Links/junctions are not supported: {p}')
    if p.is_dir():
        for q in p.iterdir(): safe_tree(q)
def copytree(src,dst):
    safe_tree(src)
    if src.is_dir(): shutil.copytree(src,dst)
    else: shutil.copy2(src,dst)
def writejson(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    content=json.dumps(v,indent=2,ensure_ascii=False)
    if p.exists() and p.read_text(encoding='utf-8')==content:return
    t=p.with_name(p.name+'.tmp'); t.write_text(content,encoding='utf-8'); os.replace(t,p)
def readjson(p,default):
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else default

def unpack(z,dst):
    with zipfile.ZipFile(z) as f:
        seen=set(); total=0
        for i in f.infolist():
            p=PurePosixPath(i.filename.replace('\\','/'))
            if p.is_absolute() or not p.parts or any(x in ('..','.') for x in p.parts): raise ValueError('Unsafe ZIP path')
            for x in p.parts:
                if keyname(x)!=x:raise ValueError('ZIP contains unsafe whitespace in a path')
            if stat.S_ISLNK(i.external_attr>>16): raise ValueError('ZIP contains links')
            k=str(p).casefold()
            if k in seen: raise ValueError('Duplicate ZIP path')
            seen.add(k); total+=i.file_size
            if total>4*1024**3: raise ValueError('ZIP exceeds 4 GiB unpacked limit')
            out=dst.joinpath(*p.parts)
            if i.is_dir(): out.mkdir(parents=True,exist_ok=True)
            else:
                out.parent.mkdir(parents=True,exist_ok=True)
                with f.open(i) as a,out.open('xb') as b: shutil.copyfileobj(a,b)

def zipdir(src,dst,meta):
    safe_tree(src)
    dst=Path(dst)
    if dst.exists(): raise ValueError('Export destination already exists; choose a new filename.')
    if dst.resolve().is_relative_to(src.resolve()): raise ValueError('Export outside the save folder.')
    try:
        with zipfile.ZipFile(dst,'x',zipfile.ZIP_DEFLATED) as z:
            z.writestr('vpm-save.json',json.dumps(meta))
            for f in src.rglob('*'):
                if f.is_file(): z.write(f,'data/'+f.relative_to(src).as_posix())
    except Exception:
        if dst.exists(): dst.unlink()
        raise

def newest(p):
    return max([p.stat().st_mtime]+[f.stat().st_mtime for f in p.rglob('*') if f.is_file()])
def slots(data):
    """Recognize native slot layouts, without interpreting or rewriting manifests.
    A nonempty unrecognized saves tree is exposed as one opaque save set.
    """
    s=data/'saves'
    if not s.is_dir(): return []
    safe_tree(s); out=[]
    for p in s.rglob('*'):
        if not p.is_dir() or not re.fullmatch(r'SARC[0-9a-f]{4}(?:~[0-9a-f]+)?',p.name,re.I):continue
        if any(f.is_file() and f.name.casefold()=='manifest' for f in p.rglob('*')):
            out.append((p.relative_to(data).as_posix(),p,newest(p)))
    if not out and any(f.is_file() and f.stat().st_size>0 for f in s.rglob('*')):
        out.append(('saves',s,newest(s)))
    return sorted(out,key=lambda x:x[2],reverse=True)

def save_fingerprint(data):
    """Exact save-file content and relative names; never infer identity from SARC IDs."""
    root=Path(data)/'saves'
    if not root.is_dir():return None
    safe_tree(root); h=hashlib.sha256(); found=False
    for f in sorted((f for f in root.rglob('*') if f.is_file()),key=lambda f:f.relative_to(root).as_posix()):
        found=True; name=f.relative_to(root).as_posix().encode('utf-8');h.update(len(name).to_bytes(8,'big'));h.update(name);h.update(f.stat().st_size.to_bytes(8,'big'))
        with f.open('rb') as handle:
            for block in iter(lambda:handle.read(1024*1024),b''):h.update(block)
    return h.hexdigest() if found else None

class Store:
    def __init__(self,root):
        self.root=Path(root).resolve(); self.root.mkdir(parents=True,exist_ok=True)
        self.profiles=self.root/'profiles'; self.profiles.mkdir(exist_ok=True)
        for x in ('backups','archive'): (self.root/x).mkdir(exist_ok=True)
        self.file=self.root/'settings.json'; self.cfg=readjson(self.file,{})
        self.cfg.setdefault('profiles',{}); self.cfg.setdefault('layout',[]); self.cfg.setdefault('active',None)
        self.cfg.setdefault('paths',{}); self.cfg.setdefault('initialized',False)
        if self.cfg.get('ui_scale') not in (100,110,125,150,175):self.cfg['ui_scale']=125
        for n,(i,c) in DEFAULTS.items():
            if n in PINNED or n not in self.cfg.get('removed',[]):
                if not (self.profiles/n).exists(): self.create(n,i,c)
        self.discover(); self.save()
    def save(self): writejson(self.file,self.cfg)
    def available_profiles(self):
        return [n for n in self.cfg['profiles'] if (self.profiles/n).is_dir() and not link(self.profiles/n)]
    def profile(self,n):
        keyname(n); p=self.profiles/n
        if not p.is_dir() or link(p): raise ValueError('Invalid profile folder')
        return p
    def create(self,n,icon='gamepad-2',caption='Independent saves · Custom mods'):
        n=keyname(n)
        if n.casefold()=='vanilla':raise ValueError('Vanilla is the permanent unmodified profile.')
        if any(p.name.casefold()==n.casefold() for p in self.profiles.iterdir()): raise ValueError('Profile already exists')
        p=self.profiles/n; p.mkdir(); (p/'data').mkdir(); (p/'snapshots').mkdir()
        if n!=STORY: (p/'mods').mkdir()
        self.cfg['profiles'][n]={'icon':icon,'caption':caption,'labels':{},'disabled':[]}
        if n not in PINNED: self.cfg['layout'].append(n)
        self.save(); return n
    def discover(self):
        names=[]
        for p in sorted(self.profiles.iterdir(),key=lambda x:x.name.casefold()):
            if not p.is_dir() or link(p) or (p.name.casefold() in {x.casefold() for x in PINNED} and p.name not in PINNED): continue
            try: keyname(p.name)
            except ValueError: continue
            n=p.name; names.append(n)
            self.cfg['profiles'].setdefault(n,{'icon':'gamepad-2','caption':'Independent saves · Custom mods','labels':{},'disabled':[]})
            for q in ['data','snapshots']+(['mods'] if n!=STORY else []): (p/q).mkdir(exist_ok=True)
            # Accept a manually supplied saves/storage layout on first discovery, without merging.
            if (p/'saves').is_dir() and not any((p/'data').iterdir()):
                for q in ['saves','storage']:
                    if (p/q).exists(): copytree(p/q,p/'data'/q)
        # Retain missing-profile metadata for recovery, but exclude missing directories from UI lists.
        self.cfg['missing_profiles']=[n for n in self.cfg['profiles'] if n not in names]
        self.cfg['profiles'][STORY].update(icon='book-open',caption=DEFAULTS[STORY][1])
        self.cfg['profiles'][MULTI].update(icon='users',caption=DEFAULTS[MULTI][1])
        for n,old in [('Sandbox','Independent saves · Kerosene'),('Sandbox','Independent saves · Kerosene (God Mode)'),('Sandbox','Independent saves · Kerosene (Gameplay Trainer)'),('Multiplayer','Independent saves · SixM')]:
            if n in self.cfg['profiles'] and self.cfg['profiles'][n].get('caption')==old:self.cfg['profiles'][n]['caption']=DEFAULTS[n][1]
        valid=set(names)-set(PINNED); used=set(); layout=[]
        for x in self.cfg['layout']:
            if isinstance(x,str):
                if x in valid and x not in used: layout.append(x); used.add(x)
            elif isinstance(x,dict):
                children=[]
                for n in x.get('children',[]):
                    if n in valid and n not in used: children.append(n); used.add(n)
                if children: layout.append(dict(x,children=children))
        layout.extend(n for n in names if n in valid-used); self.cfg['layout']=layout
        self.save()
    def remove(self,n):
        if n in PINNED: raise ValueError('Vanilla and Multiplayer are permanent.')
        if (self.cfg.get('active') or {}).get('profile')==n: raise ValueError('Activate another profile first.')
        dest=self.root/'archive'/f'{n}-{stamp()}'; src=self.profile(n); writejson(src/'vpm-archive.json',{'profile':n,'settings':self.cfg['profiles'][n]}); shutil.move(str(src),str(dest))
        self.cfg.setdefault('removed',[]).append(n); self.cfg['profiles'].pop(n,None); self.discover()
    def data(self,n,snapshot=None):
        p=self.profile(n)
        if snapshot:
            keyname(snapshot); p=p/'snapshots'/snapshot
            if not p.is_dir() or link(p): raise ValueError('Snapshot missing')
        d=p/'data'
        if d.exists() and link(d):raise ValueError('Linked profile data folders are not supported.')
        return d
    def unnamed(self,n):
        meta=self.cfg['profiles'][n]; used=set(meta.get('labels',{}).values())
        for q in (self.profile(n)/'snapshots').iterdir():
            if (q/'meta.json').is_file():used.add(readjson(q/'meta.json',{}).get('name',''))
        i=1
        while f'Unnamed Save ({i})' in used:i+=1
        return f'Unnamed Save ({i})'
    def entries(self,n):
        if n==MULTI:return []
        active=self.cfg.get('active') or {}; out=[]; changed=False; meta=self.cfg['profiles'][n]; labels=meta.setdefault('labels',{}); hidden=meta.setdefault('hidden',[])
        for sn in [None]+[p.name for p in (self.profile(n)/'snapshots').iterdir() if p.is_dir() and not link(p) and (p/'data').is_dir()]:
            d=self.data(n,sn)
            if active.get('profile')==n and active.get('snapshot')==sn: d=Path(self.cfg['paths']['title'])
            if sn:
                m=readjson(self.profile(n)/'snapshots'/sn/'meta.json',{}); path=m.get('slot','')
                if m.get('fresh'):
                    actual=slots(d)
                    if actual and path not in [x[0] for x in actual]:path=actual[0][0]
                    if not actual:path='' 
                out.append({'id':'snapshot:'+sn,'snapshot':sn,'slot':path,'folder':Path(path).name or ('Not yet created in game' if m.get('fresh') else '7952987A'),'name':m.get('name') or self.unnamed(n),'time':newest(d/path) if path and (d/path).is_dir() else (d.stat().st_mtime if d.exists() else 0)})
            else:
                for k,p,t in slots(d):
                    if k in hidden:continue
                    if k not in labels:labels[k]=self.unnamed(n);changed=True
                    out.append({'id':k,'snapshot':None,'slot':k,'folder':p.name,'name':labels[k],'time':t})
        if changed:self.save()
        return sorted(out,key=lambda e:e['time'],reverse=True)
    def new_save(self,n):
        if n==MULTI:raise ValueError('Multiplayer does not manage story saves.')
        """Create a blank independent save environment; never fabricate Xbox slots."""
        sn=stamp(); p=self.profile(n)/'snapshots'/sn; p.mkdir()
        try:
            (p/'data').mkdir()
            writejson(p/'meta.json',{'name':self.unnamed(n),'slot':'','fresh':True})
        except Exception:shutil.rmtree(p);raise
        return sn
    def current_save_matches(self):
        """Compare the live save set with other managed data, including active ownership."""
        title,_,_=self.paths(); fp=save_fingerprint(title)
        if not fp:return ()
        owners=[]; active=self.cfg.get('active') or {}
        for n in list(self.cfg['profiles']):
            if not (self.profiles/n).is_dir():continue
            root=self.profile(n); sources=[self.data(n)]+[self.data(n,p.name) for p in (root/'snapshots').iterdir() if p.is_dir() and not link(p) and (p/'data').is_dir()]
            if active.get('profile')==n or any(save_fingerprint(p)==fp for p in sources):owners.append(n)
        return tuple(owners)
    def import_current(self,n):
        if n==MULTI:raise ValueError('Multiplayer does not manage story saves.')
        if (self.root/'transaction.json').exists():raise ValueError('Recover interrupted switch first.')
        title,_,_=self.paths()
        if not slots(title):raise ValueError('No current save data found. Play and save in VODKA first, or import a file.')
        return self.import_save(n,title)
    def rename_save(self,n,e,name):
        name=name.strip()
        if not name: return
        if e['snapshot']:
            p=self.profile(n)/'snapshots'/e['snapshot']/'meta.json'; m=readjson(p,{}); m['name']=name; writejson(p,m)
        else: self.cfg['profiles'][n]['labels'][e['slot']]=name; self.save()
    def entry_data(self,n,e):
        a=self.cfg.get('active') or {}
        return Path(self.cfg['paths']['title']) if a.get('profile')==n and a.get('snapshot')==e['snapshot'] else self.data(n,e['snapshot'])
    def clone(self,n,e,dest=None):
        dest=dest or n
        if dest==MULTI:raise ValueError('Multiplayer does not manage story saves.')
        sn=stamp(); p=self.profile(dest)/'snapshots'/sn; p.mkdir()
        try:
            self.copydata(self.entry_data(n,e),p/'data')
            writejson(p/'meta.json',{'name':e['name']+' (Copy)','slot':e['slot'],'fresh':not bool(e['slot'])})
        except Exception: shutil.rmtree(p); raise
        return sn
    def copydata(self,src,dst):
        dst.mkdir(parents=True,exist_ok=False)
        for k in ('saves','storage'):
            if (src/k).exists(): copytree(src/k,dst/k)
    def export(self,n,e,out):
        if not slots(self.entry_data(n,e)):raise ValueError('Play and save in game before exporting this empty save environment.')
        with tempfile.TemporaryDirectory(dir=self.root) as t:
            d=Path(t)/'data'; self.copydata(self.entry_data(n,e),d)
            zipdir(d,out,{'name':e['name'],'slot':e['slot'],'format':1})
    def import_save(self,n,src):
        if n==MULTI:raise ValueError('Multiplayer does not manage story saves.')
        src=Path(src); sn=stamp(); p=self.profile(n)/'snapshots'/sn
        if not src.exists():raise ValueError('Source path does not exist.')
        if src.is_file() and not zipfile.is_zipfile(src):raise ValueError('Choose a ZIP archive or a save folder.')
        if src.is_dir() and (self.root.is_relative_to(src.resolve()) or src.resolve()==self.root):raise ValueError('Choose a specific save folder, not the manager root or an ancestor.')
        with tempfile.TemporaryDirectory(dir=self.root) as t:
            temp=Path(t)
            if src.is_file(): unpack(src,temp); base=temp
            else: safe_tree(src); base=src
            meta=readjson(base/'vpm-save.json',{}); candidates=[base]+[q for q in base.rglob('*') if q.is_dir()]
            title=next((q for q in candidates if (q/'saves').is_dir()),None)
            p.mkdir()
            try:
                if title: self.copydata(title,p/'data')
                else:
                    d=p/'data'; d.mkdir(); s=d/'saves'; s.mkdir()
                    user=next((q for q in candidates if re.fullmatch(r'[0-9a-f]{16}',q.name,re.I) and any(q.rglob('SARC*'))),None)
                    if user: copytree(user,s/user.name)
                    else:
                        sarc=[q for q in candidates if re.fullmatch(r'SARC\d{4}(?:~[0-9a-f]+)?',q.name,re.I) and any(q.glob('v*/manifest'))]
                        if not sarc: raise ValueError('No recognizable Xbox SARC save containers. Import a VODKA save folder or ZIP.')
                        target=s/'0009000000000001'/'00000000-0000-0000-0000-00007952987a'; target.mkdir(parents=True)
                        for q in sarc: copytree(q,target/q.name)
                ss=slots(p/'data')
                if not ss: raise ValueError('No recognized committed SARC save slots found.')
                slot=meta.get('slot',''); slot=slot if slot in [x[0] for x in ss] else ss[0][0]
                writejson(p/'meta.json',{'name':str(meta.get('name') or self.unnamed(n)),'slot':slot})
            except Exception: shutil.rmtree(p); raise
        return sn
    def delete_save(self,n,e):
        # Never remove a native Xbox container from its shared index. Hide it locally.
        a=self.cfg.get('active') or {}
        if e['snapshot']:
            if a.get('profile')==n and a.get('snapshot')==e['snapshot']:
                raise ValueError('This snapshot is currently deployed. Activate another save/profile before deleting it.')
            src=self.profile(n)/'snapshots'/keyname(e['snapshot'])
            if not src.is_dir() or link(src):raise ValueError('Save snapshot not found.')
            dest=self.root/'archive'/('save-'+stamp()); writejson(src/'vpm-archive.json',{'profile':n}); shutil.move(str(src),str(dest)); return dest
        hidden=self.cfg['profiles'][n].setdefault('hidden',[])
        if e['slot'] not in hidden:hidden.append(e['slot']); self.save()
        return None
    def restore_hidden(self,n):
        self.cfg['profiles'][n]['hidden']=[]; self.save()
    def scan_live(self):
        title,_,_=self.paths();return slots(title)
    def setup_assign(self,assignments):
        """Back up live data, then copy assigned slots without touching the live title."""
        if self.cfg['initialized']:raise ValueError('Setup is already complete.')
        if (self.root/'transaction.json').exists():raise ValueError('Recover the interrupted switch before setup.')
        live={k for k,_,_ in self.scan_live()}
        if set(assignments)!=live:raise ValueError('Save list changed. Reopen setup and scan again.')
        for dest in assignments.values():
            if dest==MULTI:raise ValueError('Multiplayer does not manage story saves.')
            if dest:self.profile(dest)
        b=self.capture(); made=[]; created_profile=None; previous=json.loads(json.dumps(self.cfg))
        try:
            # One original full save set per destination, with unassigned rows hidden.
            for n in dict.fromkeys(v for v in assignments.values() if v):
                wanted=[k for k,v in assignments.items() if v==n]
                dst=self.data(n)
                if not any(dst.iterdir()):
                    for q in (b/'data').iterdir():
                        target=dst/q.name;made.append(target);copytree(q,target)
                    self.cfg['profiles'][n]['hidden']=[k for k in live if k not in wanted]
                else:
                    for k in wanted:
                        sn=stamp(); p=self.profile(n)/'snapshots'/sn;made.append(p);p.mkdir()
                        self.copydata(b/'data',p/'data');writejson(p/'meta.json',{'name':self.unnamed(n),'slot':k})
            if any((b/'runtime').iterdir()):
                n='Existing Mods';i=2
                while (self.profiles/n).exists():n=f'Existing Mods {i}';i+=1
                self.create(n);created_profile=self.profile(n);dest=created_profile/'mods'/'Existing installation';dest.mkdir();(dest/'mods').mkdir()
                if (b/'runtime'/'mods').exists():
                    for q in (b/'runtime'/'mods').iterdir():copytree(q,dest/'mods'/q.name)
                if (b/'runtime'/'xinput1_4.dll').exists():
                    (dest/'root').mkdir();copytree(b/'runtime'/'xinput1_4.dll',dest/'root'/'xinput1_4.dll')
            self.cfg['initialized']=True; self.cfg['active']=None;self.cfg['setup_backup']=str(b);self.save()
        except Exception:
            for p in reversed(made+([created_profile] if created_profile else [])):
                if p.is_dir():shutil.rmtree(p)
                elif p.exists():p.unlink()
            self.cfg=previous;self.save();raise
        return b
    def recovery_origin(self,source,cache=None):
        """Return known owner(s) and evidence; no claim that unknown saves are Story."""
        q=Path(source).resolve(); cache={} if cache is None else cache
        def fingerprint(p):
            p=Path(p).resolve()
            if p not in cache:
                try:cache[p]=save_fingerprint(p)
                except (OSError,ValueError):cache[p]=None
            return cache[p]
        live=self.cfg.get('paths',{}).get('title'); active=self.cfg.get('active') or {}
        if live and q==Path(live).resolve() and active.get('profile'):
            return (active['profile'],),'Active profile'
        if q.parent.parent==self.root/'backups':
            try:origin=readjson(q.parent/'origin.json',{}).get('active') or {}
            except (OSError,ValueError):origin={}
            if origin.get('profile'):return (origin['profile'],),'Recorded backup origin'
        owners=[]; fp=fingerprint(q)
        for n in self.cfg['profiles']:
            try:
                root=self.profile(n); sources=[self.data(n)]+[self.data(n,p.name) for p in (root/'snapshots').iterdir() if p.is_dir() and not link(p) and (p/'data').is_dir()]
                if active.get('profile')==n and live:sources.append(Path(live))
                if q.is_relative_to(root) or (fp is not None and any(fingerprint(p)==fp for p in sources)):owners.append(n)
            except (OSError,ValueError):continue
        return tuple(owners),'Matching save files' if owners else 'Origin unverified'
    def recover_story(self,source):
        """Explicitly import a complete candidate into a new Story snapshot.
        Never switch the configured live path or overwrite existing campaign files.
        """
        source=Path(source).resolve()
        if not slots(source):raise ValueError('No nonempty saves found in the selected title folder.')
        sn=self.import_save(STORY,source)
        return sn
    def rebind_story(self,source):
        source=Path(source).resolve()
        if not self.cfg['initialized']:raise ValueError('Finish initial setup first.')
        if (self.root/'transaction.json').exists():raise ValueError('Recover interrupted switch first.')
        if not slots(source):raise ValueError('No saves found in this folder.')
        old=self.cfg['paths'].copy();active=self.cfg.get('active')
        # Preserve both trees before changing only the manager's pointer.
        self.capture();self.cfg['paths']['title']=str(source)
        try:
            self.paths();self.capture(record_active=False);sn=self.recover_story(source);self.cfg['active']=None;self.save();return sn
        except Exception:
            self.cfg['paths']=old;self.cfg['active']=active;self.save();raise
    def rebind_live_path(self,source):
        """Correct path without attributing unverified data to Vanilla."""
        if (self.root/'transaction.json').exists():raise ValueError('Recover interrupted switch first.')
        source=Path(source).resolve();old=self.cfg['paths'].copy();active=self.cfg.get('active')
        self.capture(reason='Before correcting live data path')
        self.cfg['paths']['title']=str(source)
        try:
            self.paths();self.capture(record_active=False,reason='New live data location')
            self.cfg['active']=None;self.save()
        except Exception:
            self.cfg['paths']=old;self.cfg['active']=active;self.save();raise
    def required_mod(self,n,include_disabled=False):
        if n!='Sandbox':return None
        disabled=self.cfg['profiles'][n].get('disabled',[])
        # Check actual plugin contents, not merely package name or unrelated mods.
        for q in self.mods(n):
            if q.name in disabled and not include_disabled:continue
            files=[q] if q.is_file() else list(q.rglob('*'))
            if any(f.is_file() and f.suffix.casefold() in ('.dll','.asi') and 'kerosene' in f.stem.casefold() for f in files):return q
        return None
    def add_kerosene(self,src,replace=False):
        src=Path(src)
        if not src.is_file() or not zipfile.is_zipfile(src):raise ValueError('Choose the original LARP ZIP.')
        with tempfile.TemporaryDirectory(dir=self.root) as t:
            base=Path(t);unpack(src,base)
            candidates=[base]+[q for q in base.rglob('*') if q.is_dir()]
            root=next((q for q in candidates if (q/'mods'/'Kerosene.asi').is_file() and (q/'mods'/'ViceHook.dll').is_file() and (q/'bin'/'xinput1_4.dll').is_file()),None)
            if root is None:raise ValueError('The ZIP does not contain the expected VODKA LARP files.')
            self.adopt_kerosene(root,root/'bin'/'xinput1_4.dll',replace=replace)
    def adopt_kerosene(self,runtime,loader=None,replace=False):
        runtime=Path(runtime);loader=Path(loader) if loader else runtime/'xinput1_4.dll';mods=runtime/'mods'
        files=[mods/'Kerosene.asi',mods/'ViceHook.dll',loader]
        if not all(q.is_file() for q in files):raise ValueError('Complete Kerosene installation not found (plugin, ViceHook, loader).')
        dest=self.profile('Sandbox')/'mods'/'Kerosene';
        if dest.exists() and not replace:raise ValueError('Kerosene package already exists. Enable it or choose update.')
        stage=dest.parent/('.kerosene-'+stamp());stage.mkdir();(stage/'mods').mkdir();(stage/'root').mkdir()
        try:
            for q in files[:2]:copytree(q,stage/'mods'/q.name)
            if (mods/'Kerosene').is_dir():copytree(mods/'Kerosene',stage/'mods'/'Kerosene')
            copytree(loader,stage/'root'/'xinput1_4.dll')
            self.commit_mod('Sandbox',stage,dest,replace)
        except Exception:
            if stage.exists():shutil.rmtree(stage)
            raise
        return dest
    def mods(self,n):
        if n==MULTI:
            from fastermp import package_path
            p=package_path(self)
            return [p] if p.exists() else []
        if n==STORY:return []
        p=self.profile(n)/'mods'; safe_tree(p); return sorted([q for q in p.iterdir() if not q.name.startswith('.')],key=lambda q:q.name.casefold())
    def mod_path(self,n,name):
        if n in PINNED:raise ValueError('This profile does not manage ordinary mods.')
        if keyname(name)!=name or name.startswith('.'):raise ValueError('Invalid mod package name.')
        q=next((q for q in self.mods(n) if q.name==name),None)
        if q is None:raise ValueError('The source mod is no longer installed.')
        safe_tree(q);return q
    def mod_settings(self,n,name):
        q=self.mod_path(n,name)
        return sorted((p for p in ([q] if q.is_file() else q.rglob('*')) if p.is_file() and p.suffix.casefold()=='.ini'),key=lambda p:str(p).casefold())
    def transfer_mod(self,source,name,dest,move=False):
        """Transfer a complete stored package, preserving its enabled/disabled state."""
        if (self.root/'transaction.json').exists():raise ValueError('Recover the interrupted deployment first.')
        q=self.mod_path(source,name)
        if dest in PINNED:raise ValueError('This profile does not manage ordinary mods.')
        if any(p.name.casefold()==name.casefold() for p in self.mods(dest)):
            raise ValueError('Mod already installed in profile: '+dest)
        target=self.profile(dest)/'mods'/name
        src_meta=self.cfg['profiles'][source];dst_meta=self.cfg['profiles'][dest]
        old_src=list(src_meta.get('disabled',[]));old_dst=list(dst_meta.get('disabled',[]))
        disabled=name in old_src
        # Never modify deployed runtime files. Stage copies locally; a cut uses an
        # atomic rename within the manager library and does not delete the source first.
        stage=target.parent/('.transfer-'+stamp())
        try:
            if move:q.rename(target)
            else:
                copytree(q,stage);stage.rename(target)
            try:
                dst_meta['disabled']=[x for x in old_dst if x.casefold()!=name.casefold()]+([name] if disabled else [])
                if move:src_meta['disabled']=[x for x in old_src if x.casefold()!=name.casefold()]
                self.save()
            except Exception:
                src_meta['disabled']=old_src;dst_meta['disabled']=old_dst
                if move:target.rename(q)
                else:
                    if target.is_dir():shutil.rmtree(target)
                    else:target.unlink()
                raise
        finally:
            if stage.is_dir():shutil.rmtree(stage)
            elif stage.exists():stage.unlink()
        return target
    def archive_mod(self,n,name):
        if (self.root/'transaction.json').exists():raise ValueError('Recover the interrupted deployment first.')
        q=self.mod_path(n,name);meta=self.cfg['profiles'][n];old=list(meta.get('disabled',[]))
        dest=self.root/'archive'/('mod-'+stamp());dest.mkdir()
        try:
            writejson(dest/'origin.json',{'profile':n,'package':name,'reason':'Deleted mod package','disabled':name in old})
            q.rename(dest/'package')
            try:
                meta['disabled']=[x for x in old if x.casefold()!=name.casefold()];self.save()
            except Exception:
                meta['disabled']=old;(dest/'package').rename(q);raise
        except Exception:
            if not (dest/'package').exists():shutil.rmtree(dest)
            raise
        return dest
    def commit_mod(self,n,stage,dest,replace=False):
        # Archive the previous package before swapping; restore on ordinary failure.
        old=None
        if dest.exists():
            if not replace:raise ValueError('Mod already exists.')
            safe_tree(dest);old=self.root/'archive'/('mod-update-'+stamp());old.mkdir();writejson(old/'origin.json',{'profile':n,'reason':'Previous mod package','package':dest.name});dest.rename(old/'package')
        try:stage.rename(dest)
        except Exception:
            if old and (old/'package').exists() and not dest.exists():(old/'package').rename(dest)
            raise
    def add_mod(self,n,src,replace=False):
        if n in PINNED: raise ValueError('This profile does not manage ordinary mods.')
        src=Path(src); name=keyname(src.stem if src.is_file() else src.name); dest=self.profile(n)/'mods'/name
        if dest.exists() and not replace: raise ValueError('Mod already exists; choose Replace to update it.')
        with tempfile.TemporaryDirectory(dir=self.root) as t:
            temp=Path(t)
            if src.is_file() and src.suffix.lower()=='.zip': unpack(src,temp)
            elif src.is_file() and src.suffix.lower() in ('.dll','.asi'): copytree(src,temp/src.name)
            elif src.is_dir(): copytree(src,temp/src.name)
            else: raise ValueError('Choose a DLL, ASI, ZIP or prepared mod folder.')
            base=temp
            while len(list(base.iterdir()))==1 and next(base.iterdir()).is_dir() and next(base.iterdir()).name.lower() not in ('mods','bin','root'): base=next(base.iterdir())
            stage=dest.parent/('.import-'+stamp())
            try:
                stage.mkdir(); out=stage/'mods'; out.mkdir()
                if (base/'mods').is_dir():
                    for q in (base/'mods').iterdir(): copytree(q,out/q.name)
                else:
                    for q in base.iterdir():
                        if q.name.lower() not in ('bin','root','xinput1_4.dll') and (q.is_dir() or q.suffix.lower() in ('.dll','.asi','.ini','.json','.lua','.luau')): copytree(q,out/q.name)
                for q in (base/'bin'/'xinput1_4.dll',base/'root'/'xinput1_4.dll',base/'xinput1_4.dll'):
                    if q.is_file():
                        (stage/'root').mkdir(exist_ok=True); copytree(q,stage/'root'/q.name); break
                if not any(out.iterdir()): raise ValueError('No supported mod payload found. Prepare a folder with mods/ and optional root/xinput1_4.dll.')
                self.commit_mod(n,stage,dest,replace)
            finally:
                if stage.exists(): shutil.rmtree(stage)
    def build_mods(self,n,dst):
        if n==MULTI:
            from fastermp import package_path,validate_package
            validate_package(package_path(self),verify=True)
        dst.mkdir(); (dst/'mods').mkdir(); disabled=self.cfg['profiles'][n].get('disabled',[])
        def merge(src,target):
            safe_tree(src)
            if target.exists():
                if src.is_dir() and target.is_dir():
                    for q in src.iterdir(): merge(q,target/q.name)
                elif src.is_file() and target.is_file() and src.read_bytes()==target.read_bytes(): pass
                else: raise ValueError(f'Mod conflict: {target.name}')
            else: copytree(src,target)
        for q in self.mods(n):
            if n!=MULTI and q.name in disabled:continue
            if q.is_dir() and (q/'mods').is_dir():
                for x in (q/'mods').iterdir(): merge(x,dst/'mods'/x.name)
                if (q/'root').exists():
                    for x in (q/'root').iterdir():
                        if x.name.lower()!='xinput1_4.dll' or not x.is_file(): raise ValueError('Unsupported root mod file: '+x.name)
                        merge(x,dst/'xinput1_4.dll')
            else: merge(q,dst/'mods'/q.name)
    def paths(self,config=None):
        p=self.cfg['paths'] if config is None else config; title=Path(p['title']).resolve(); exe=Path(p['launcher']).resolve(); game=Path(p['runtime']).resolve()
        if title.name.upper()!=TITLE or not title.is_dir() or exe.name.lower()!='vodka-launcher.exe' or not exe.is_file() or game.name.lower()!='vodka.exe' or not game.is_file(): raise ValueError('Configure the real VODKA launcher, runtime and 7952987A title folder first.')
        if any(x.is_relative_to(self.root) or self.root.is_relative_to(x) for x in (title,game.parent)): raise ValueError('Manager data must be outside the live game folders.')
        return title,exe,game.parent
    def capture(self,record_active=True,reason='Before switch',routine=False):
        title,_,runtime=self.paths();
        from reliability import matching_routine_backup
        active=self.cfg.get('active') if record_active else None
        if routine and active:
            existing=matching_routine_backup(self,active,title,runtime)
            if existing:return existing
        return self._capture_locations(title,runtime,active,reason,routine and bool(active))
    def _capture_locations(self,title,runtime,active,reason,routine=False):
        # Review can preserve old folders even after an executable was moved.
        title,runtime=Path(title),Path(runtime)
        for q in (title,runtime):
            if not q.is_absolute() or q==q.parent or q.is_relative_to(self.root) or self.root.is_relative_to(q):
                raise ValueError('Unsafe previous installation location. Restore a valid path first.')
            if q.exists() and not q.is_dir():raise ValueError('An installation folder is not a directory.')
        if title.name.upper()!=TITLE:raise ValueError('Invalid previous title data folder.')
        from hardening import size,space
        space([(self.root,sum(size(base/k) for base,keys in ((title,('saves','storage')),(runtime,('mods','xinput1_4.dll'))) for k in keys))])
        b=self.root/'backups'/stamp(); b.mkdir()
        try:
            self.copydata(title,b/'data'); (b/'runtime').mkdir()
            for k in ('mods','xinput1_4.dll'):
                if (runtime/k).exists():copytree(runtime/k,b/'runtime'/k)
            writejson(b/'origin.json',{'active':active,'source':str(title),'runtime_source':str(runtime),'reason':reason,**({'automatic_kind':'deployment'} if routine else {})})
        except Exception:
            shutil.rmtree(b);raise
        return b
    def review_installation(self,new_paths,keep_active=False,check_closed=None,sixm=None):
        """Backup-first path change/revalidation. Never silently adopt unknown live saves."""
        from hardening import path_state, native_multiplayer
        if (self.root/'transaction.json').exists():raise ValueError('Recover the interrupted transaction first.')
        if check_closed:check_closed()
        new=self.paths(new_paths)
        old_paths=self.cfg['paths'];active=self.cfg.get('active')
        recorded=(active or {}).get('path_state') or {}
        valid_old=None
        try:valid_old=self.paths(old_paths)
        except (KeyError,ValueError,OSError):pass
        same=valid_old==new and (not recorded or all(str(q)==recorded.get(k) for k,q in zip(('title','launcher','runtime'),new)))
        if keep_active and (not active or not same or active['profile']==MULTI or native_multiplayer(new[2])):
            raise ValueError('Cannot keep previous ownership. Back up and clear the deployment instead.')
        locations=[]
        if active:
            if recorded:
                locations.append((Path(recorded['title']).resolve(),Path(recorded['runtime']).resolve()))
            if old_paths.get('title') and old_paths.get('runtime'):
                locations.append((Path(old_paths['title']).resolve(),Path(old_paths['runtime']).resolve().parent))
        locations.append((new[0],new[2]))
        backups=[]
        for title,runtime in dict.fromkeys(locations):
            if check_closed:check_closed()
            backups.append(self._capture_locations(title,runtime,None,'Installation verification (unassigned live data)'))
        if check_closed:check_closed()
        previous=json.loads(json.dumps(self.cfg))
        try:
            self.cfg['paths']=dict(zip(('title','launcher','runtime'),(str(new[0]),str(new[1]),str(new[2]/'vodka.exe'))))
            if sixm is not None:self.cfg['sixm']=sixm
            if keep_active:
                # Keep the runtime/mod baseline; accept only the confirmed executable update.
                self.cfg['active']['path_state']=path_state(self)
            else:self.cfg['active']=None
            self.save()
        except Exception:
            self.cfg=previous;raise
        return backups
    def sync(self,check_closed=None):
        from reliability import tree_signature, sync_configs
        a=self.cfg.get('active')
        if not a:return (False,0,0)
        if check_closed:check_closed()
        if (self.root/'transaction.json').exists():raise ValueError('Recover the interrupted transaction before synchronizing.')
        title,_,runtime=self.paths()
        from hardening import review_reason
        reason=review_reason(self)
        if reason:raise ValueError(reason+' Open Settings → Paths → Verify changed installation to back up and review before synchronizing.')
        # Multiplayer local writes are not attributed to story saves. Preserve via normal capture on switch.
        if a['profile']==MULTI:return (False,0,0)
        if not (self.profiles/a['profile']).is_dir():raise ValueError('The active profile folder is missing. Restore it before syncing or deploying; live progress has not been overwritten.')
        from discovery import verify_launcher_mods
        verify_launcher_mods(title,self.paths()[1],runtime)
        from hardening import space, size, desired, runtime_state
        dst=self.data(a['profile'],a.get('snapshot'))
        # Do not replace saved progress with an unexpected empty live tree.
        if slots(dst) and not slots(title):raise ValueError('Live saves are unexpectedly empty. Existing profile data preserved; review the live path.')
        changed=any(tree_signature(title/k)!=tree_signature(dst/k) for k in ('saves','storage'))
        if changed:
            space([(self.root,sum(size(title/k) for k in ('saves','storage')))])
            tmp=dst.with_name('data-stage-'+stamp());old=dst.with_name('data-old-'+stamp())
            journal={'moves':[{'live':str(dst),'new':str(tmp),'old':str(old),'had':dst.exists(),'hasnew':True}],'previous':a,'next':a,'committed':False,'sync':True,'preparing':True}
            jp=self.root/'transaction.json';writejson(jp,journal)
            try:
                self.copydata(title,tmp)
                if check_closed:check_closed()
                journal['preparing']=False;writejson(jp,journal)
                if dst.exists():dst.rename(old)
                tmp.rename(dst);journal['committed']=True;writejson(jp,journal)
            except Exception:self.recover();raise
            self.recover()
        if check_closed:check_closed()
        active=self.cfg.get('active') or a
        try:unchanged=active.get('desired')==desired(self,a['profile'],a.get('snapshot'))
        except (OSError,ValueError):unchanged=False
        count,skipped=sync_configs(self,active,runtime)
        if count and unchanged and not skipped:
            # Refresh the desired config fingerprint after legitimate owned config sync.
            # Do not clear unrelated external runtime differences.
            active['desired']=desired(self,a['profile'],a.get('snapshot'))
            baseline=active.get('runtime_state',{});current=runtime_state(self)
            owned={r['live'].casefold() for r in active.get('configs',[])}
            if 'mods' in baseline:
                current_map={r[0].casefold():r for r in current['mods']}
                baseline['mods']=[current_map.get(r[0].casefold(),r) if r[0].casefold() in owned else r for r in baseline['mods']]
            self.save()
        return changed,count,skipped
    def initialize(self):
        if self.cfg['initialized']: return
        b=self.capture(reason='Initial setup'); dst=self.data(STORY)
        if any(dst.iterdir()): raise ValueError('Vanilla storage is not empty; move it aside before first setup.')
        for q in (b/'data').iterdir(): copytree(q,dst/q.name)
        if any((b/'runtime').iterdir()):
            n='Existing Mods'; i=2
            while (self.profiles/n).exists(): n=f'Existing Mods {i}'; i+=1
            self.create(n); dest=self.profile(n)/'mods'/'Existing installation'; dest.mkdir(); (dest/'mods').mkdir()
            if (b/'runtime'/'mods').exists():
                for q in (b/'runtime'/'mods').iterdir(): copytree(q,dest/'mods'/q.name)
            if (b/'runtime'/'xinput1_4.dll').exists():
                (dest/'root').mkdir(); copytree(b/'runtime'/'xinput1_4.dll',dest/'root'/'xinput1_4.dll')
        self.cfg['initialized']=True; self.cfg['setup_backup']=str(b); self.cfg['active']={'profile':STORY,'snapshot':None}; self.save()
    def activate(self,n,e=None,check_closed=None):
        if (self.root/'transaction.json').exists(): raise ValueError('An interrupted transaction needs recovery first.')
        from hardening import preflight, desired, runtime_state, path_state, log
        if check_closed:check_closed()
        from hardening import review_reason
        reason=review_reason(self)
        if reason:raise ValueError(reason+' Verify changed installation in Settings → Paths before deploying.')
        self.profile(n);sn=e['snapshot'] if e else None
        if n==MULTI:
            from fastermp import validate_package,package_path
            validate_package(package_path(self),verify=True)
        preflight(self,n,sn)
        title,_,runtime=self.paths(); self.initialize(); self.sync(check_closed); b=self.capture(routine=True); log(self,'Preparing managed deployment')
        stage=self.root/'stage';
        if stage.exists(): shutil.move(str(stage),str(self.root/'archive'/('stage-'+stamp())))
        stage.mkdir()
        if n==MULTI:
            sn=None; (stage/'data').mkdir()
        else:self.copydata(self.data(n,sn),stage/'data')
        self.build_mods(n,stage/'runtime')
        from hardening import native_multiplayer
        if n!=MULTI and native_multiplayer(stage/'runtime'):
            raise ValueError('VIMP is included or FasterMP files are present in this profile’s mods. Disable or remove that package; use the Multiplayer profile for FasterMP.')
        # Stage on each destination volume. Never overwrite in place; journal old/new paths before rename.
        moves=[]
        for base,src,keys in [(title,stage/'data',('saves','storage')),(runtime,stage/'runtime',('mods','xinput1_4.dll'))]:
            for k in keys:
                live=base/k; safe_tree(live); tag=stamp(); new=base/(f'.vpm-new-{tag}'); old=base/(f'.vpm-old-{tag}')
                moves.append({'live':str(live),'new':str(new),'old':str(old),'had':live.exists(),'hasnew':(src/k).exists(),'source':str(src/k)})
        from reliability import config_manifest
        journal={'moves':moves,'previous':self.cfg.get('active'),'next':{'profile':n,'snapshot':sn,'configs':config_manifest(self,n),'desired':desired(self,n,sn),'path_state':path_state(self)},'backup':str(b),'committed':False,'preparing':True}
        jp=self.root/'transaction.json';writejson(jp,journal)
        try:
            for m in moves:
                if m['hasnew']:copytree(Path(m['source']),Path(m['new']))
            if check_closed:check_closed()
            journal['preparing']=False;writejson(jp,journal)
            for m in moves:
                live,new,old=map(Path,(m['live'],m['new'],m['old']))
                if m['had']: live.rename(old)
                if m['hasnew']: new.rename(live)
            journal['next']['runtime_state']=runtime_state(self)
            self.cfg['active']=journal['next']; self.save(); journal['committed']=True; writejson(jp,journal)
        except Exception:
            self.recover(); raise
        self.recover();log(self,'Managed deployment committed');return b
    def recover(self):
        jp=self.root/'transaction.json'; j=readjson(jp,None)
        if not j:return
        for m in reversed(j['moves']):
            live,new,old=map(Path,(m['live'],m['new'],m['old']))
            if not j['committed'] and not j.get('preparing'):
                if old.exists():
                    if live.exists(): self.discard(live)
                    old.rename(live)
                elif not m['had'] and m['hasnew'] and not new.exists() and live.exists(): self.discard(live)
            if new.exists():
                if j.get('preparing') or j.get('committed'):
                    safe_tree(new);shutil.rmtree(new) if new.is_dir() else new.unlink()
                else:self.discard(new)
            if old.exists():
                if j.get('sync') and j['committed']:
                    archive=self.root/'archive'/('sync-'+stamp());archive.mkdir()
                    writejson(archive/'origin.json',{'active':j['previous'],'reason':'Previous synchronized progress','automatic_kind':'sync'})
                    shutil.move(str(old),str(archive/'data'))
                elif j.get('committed') and j.get('backup') and (Path(j['backup'])/'origin.json').is_file():
                    from reliability import tree_signature, digest
                    candidate=Path(j['backup'])/('data' if live.name in ('saves','storage') else 'runtime')/live.name
                    safe_tree(old);safe_tree(candidate)
                    equal=(candidate.is_dir() and old.is_dir() and tree_signature(old)==tree_signature(candidate)) or (candidate.is_file() and old.is_file() and digest(old)==digest(candidate))
                    if equal:shutil.rmtree(old) if old.is_dir() else old.unlink()
                    else:self.discard(old)
                else:self.discard(old)
        if j.get('committed') and j.get('backup') and (self.root/'stage').is_dir():
            safe_tree(self.root/'stage');shutil.rmtree(self.root/'stage')
        self.cfg['active']=j['next'] if j['committed'] else j['previous']; self.save(); jp.unlink()
        if j.get('committed'):
            from reliability import prune_automatic
            prune_automatic(self)
    def discard(self,p):
        # Backup captured before transaction; keep old paths as additional recoverable archive.
        folder=self.root/'archive'/('transaction-'+stamp());folder.mkdir();shutil.move(str(p),str(folder/'payload'));writejson(folder/'origin.json',{'reason':'Transaction recovery files'})

