"""Bounded, read-only installation discovery. Never scans an entire drive."""
import os, shutil, re, json
from pathlib import Path
from core import TITLE, link

def installations(extra=(), max_dirs=1800):
    roots=[]; direct=[]
    def add(p, depth=2):
        if p: roots.append((Path(p),depth))
    for p in extra: add(p,4)
    for var in ('LOCALAPPDATA','APPDATA','ProgramFiles','ProgramFiles(x86)','ProgramW6432'):
        if os.environ.get(var):
            p=Path(os.environ[var]); add(p,1)
            for n in ('Programs','VODKA','vodka-win64','app.skuza.vodka','Games'):add(p/n,3)
    for n in ('Desktop','Downloads','Documents','Games'): add(Path.home()/n,3)
    add(Path.cwd(),2); add(Path(__file__).resolve().parent,2)
    for name in ('vodka-launcher.exe','vodka.exe'):
        x=shutil.which(name)
        if x:direct.append(Path(x).parent)
    if os.name=='nt':
        import winreg
        for hive in (winreg.HKEY_CURRENT_USER,winreg.HKEY_LOCAL_MACHINE):
            for sub in (r'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall',r'SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall'):
                try:
                    with winreg.OpenKey(hive,sub) as k:
                        for i in range(winreg.QueryInfoKey(k)[0]):
                            try:
                                with winreg.OpenKey(k,winreg.EnumKey(k,i)) as entry:
                                    name=winreg.QueryValueEx(entry,'DisplayName')[0]
                                    if 'vodka' not in name.casefold():continue
                                    for key in ('InstallLocation','DisplayIcon'):
                                        try:
                                            v=winreg.QueryValueEx(entry,key)[0].strip('"'); v=re.sub(r',\d+$','',v).strip('"'); p=Path(os.path.expandvars(v));direct.append(p.parent if p.suffix.lower()=='.exe' else p)
                                        except OSError:pass
                            except OSError:pass
                except OSError:pass
        for letter in 'CDEFGHIJKLMNOPQRSTUVWXYZ':
            for name in ('Games','VODKA','vodka-win64'):add(Path(f'{letter}:\\')/name,3)
    seen=set(); found=[]; count=0
    queue=[(p,2) for p in direct]+roots
    while queue and count<max_dirs:
        p,depth=queue.pop(0)
        try:
            if not p.is_dir() or link(p):continue
            k=str(p.resolve()).casefold()
            if k in seen:continue
            seen.add(k);count+=1
            if (p/'vodka-launcher.exe').is_file() and (p/'vodka.exe').is_file():found.append(p.resolve());continue
            if depth:
                children=[q for q in p.iterdir() if q.is_dir() and not link(q)]
                children.sort(key=lambda q:('vodka' not in q.name.casefold(),q.name.casefold()))
                # Prioritize likely install folders; bound traversal even in huge game libraries.
                queue.extend((q,depth-1) for q in children[:100])
        except OSError:continue
    return found

def configured_data(install=None):
    """Read launcher paths, not just the default AppData location."""
    configs=[]
    if install:
        for p in (Path(install),Path(install).parent):configs.append(p/'launcher-config.json')
    for env in ('APPDATA','LOCALAPPDATA'):
        if os.environ.get(env):configs.append(Path(os.environ[env])/'app.skuza.vodka'/'launcher-config.json')
    explicit=[]; defaults=[]
    for cfg in configs:
        try:
            if not cfg.is_file() or cfg.stat().st_size>2*1024*1024:continue
            paths=json.loads(cfg.read_text(encoding='utf-8-sig')).get('paths',{})
            for key,dest in [('dataDir',explicit),('gameDir',defaults)]:
                value=paths.get(key)
                if not isinstance(value,str) or not value.strip():continue
                p=Path(os.path.expandvars(value)).expanduser()
                if not p.is_absolute():p=cfg.parent/p
                if key=='gameDir':p=p/'data'
                title=p if p.name.upper()==TITLE else p/TITLE
                if title.is_dir() and title.resolve() not in dest:dest.append(title.resolve())
        except (OSError,ValueError,AttributeError):continue
    return explicit,defaults

def launcher_config(launcher):
    """VODKA 0.7.7 chooses portable, legacy, then user AppData configuration."""
    folder=Path(launcher).parent
    portable=folder/'launcher-config.json'
    candidates=[portable] if portable.is_file() or (folder/'vodka-portable.txt').is_file() else []
    if not candidates:
        if os.name=='nt' and Path('F:/UserData/larp-launcher/launcher-config.json').is_file():
            candidates.append(Path('F:/UserData/larp-launcher/launcher-config.json'))
        elif os.environ.get('APPDATA'):
            candidates.append(Path(os.environ['APPDATA'])/'app.skuza.vodka'/'launcher-config.json')
    for p in candidates:
        if not p.exists():continue
        if not p.is_file() or p.stat().st_size>2*1024*1024:raise ValueError('Cannot verify VODKA launcher configuration.')
        try:
            data=json.loads(p.read_text(encoding='utf-8-sig'))
            if not isinstance(data,dict) or any(not isinstance(data.get(k,{}),dict) for k in ('paths','launch')):raise ValueError('Invalid launcher configuration')
        except (OSError,ValueError) as ex:raise ValueError('Cannot read VODKA launcher configuration. Verify the settings in VODKA before continuing.') from ex
        return p,data
    return None,{}

def verify_launcher_paths(title,launcher,runtime):
    """Refuse an actual runner/data mismatch; do not change the user's VODKA config."""
    config,data=launcher_config(launcher);paths=data.get('paths',{})
    for key,expected in [('larpExe',Path(runtime)/'vodka.exe'),('dataDir',Path(title))]:
        value=paths.get(key)
        if not isinstance(value,str) or not value.strip():continue
        p=Path(os.path.expandvars(value)).expanduser()
        if not p.is_absolute():p=config.parent/p
        if key=='dataDir' and p.name.upper()!=TITLE:p=p/TITLE
        if p.resolve()!=expected.resolve():
            raise ValueError('VODKA Settings → Game & Paths uses a different '+('runtime executable' if key=='larpExe' else 'data folder')+'. Correct the VODKA or manager paths before continuing.')
    return data

def verify_launcher_mods(title,launcher,runtime,requires_mods=False):
    data=verify_launcher_paths(title,launcher,runtime)
    if data.get('paths',{}).get('modsDir') or os.environ.get('LARP_MODS_DIR'):
        raise ValueError('VODKA uses an Extra mods folder outside manager control. Clear it in VODKA → Mods (and remove LARP_MODS_DIR if set), close VODKA, then retry.')
    if requires_mods and data.get('launch',{}).get('disableNativeMods') is True:
        raise ValueError('Native mods are turned off in VODKA → Mods. Turn them on, close VODKA, then retry this modded profile.')

def data_candidates(install=None):
    explicit, defaults=configured_data(install)
    roots=list(explicit)+list(defaults)
    if os.environ.get('LARP_DATA_DIR'):roots.append(Path(os.environ['LARP_DATA_DIR']))
    if install:
        for p in (Path(install),Path(install).parent,Path(install).parent.parent):roots.extend([p/'data',p])
    if os.name=='nt':
        import winreg
        for hive,sub in [(winreg.HKEY_CURRENT_USER,'Environment'),(winreg.HKEY_LOCAL_MACHINE,r'SYSTEM\CurrentControlSet\Control\Session Manager\Environment')]:
            try:
                with winreg.OpenKey(hive,sub) as k:roots.append(Path(os.path.expandvars(winreg.QueryValueEx(k,'LARP_DATA_DIR')[0])))
            except OSError:pass
    for var,parts in [('APPDATA',('app.skuza.vodka','data')),('LOCALAPPDATA',('larp','data')),('LOCALAPPDATA',('app.skuza.vodka','data'))]:
        if os.environ.get(var): roots.append(Path(os.environ[var]).joinpath(*parts))
    out=[]
    for p in roots:
        q=p if p.name.upper()==TITLE else p/TITLE
        if q.is_dir() and q.resolve() not in out:out.append(q.resolve())
    return out

def guess(install):
    p=Path(install); ds=data_candidates(p);explicit,_=configured_data(p)
    if len(explicit)==1:ds=explicit
    return {'launcher':str(p/'vodka-launcher.exe'),'runtime':str(p/'vodka.exe'),'title':str(ds[0]) if len(ds)==1 else ''}

