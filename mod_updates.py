"""Read-only, opt-in update checks; never execute downloaded code."""
import ctypes, hashlib, json, os, re
from pathlib import Path
import kerosene, sixm

def version_key(text):
    m=re.fullmatch(r'v?(\d+)\.(\d+)\.(\d+)(?:\.(\d+))?(?:-([A-Za-z0-9.]+))?',str(text or ''))
    if not m:return None
    return tuple(int(x or 0) for x in m.groups()[:4])+(not bool(m[5]),m[5] or '')

def file_version(path):
    # Read Windows version resources without loading the executable or DLL.
    if os.name!='nt' or not path or not Path(path).is_file():return None
    try:
        v=ctypes.windll.version; handle=ctypes.c_uint32();p=str(path)
        size=v.GetFileVersionInfoSizeW(ctypes.c_wchar_p(p),ctypes.byref(handle))
        if not size or size>4*1024*1024:return None
        buf=ctypes.create_string_buffer(size)
        if not v.GetFileVersionInfoW(ctypes.c_wchar_p(p),0,size,buf):return None
        ptr=ctypes.c_void_p();length=ctypes.c_uint32()
        if not v.VerQueryValueW(buf,ctypes.c_wchar_p('\\'),ctypes.byref(ptr),ctypes.byref(length)) or length.value<52:return None
        a=ctypes.cast(ptr,ctypes.POINTER(ctypes.c_uint32))
        if a[0]!=0xFEEF04BD:return None
        # Product version, falling back to file version.
        ms,ls=(a[4],a[5]) if a[4] or a[5] else (a[2],a[3])
        vals=(ms>>16,ms&65535,ls>>16,ls&65535)
        if not any(vals):return None
        return '.'.join(map(str,vals if vals[3] else vals[:3]))
    except (OSError,ValueError,AttributeError):return None

def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def installed_version(path,record=None):
    if not path or not Path(path).is_file():return None
    if record and version_key(record.get('version')) and record.get('sha256')==digest(path):return record['version']
    return file_version(path)

def latest_kerosene():
    with sixm.request(kerosene.API) as r:payload=json.loads(r.read(8*1024*1024))
    # Check the newest compatible asset even if its digest is absent: no download happens here.
    candidates=[]
    for release in payload:
        tag=release.get('tag_name','')
        if release.get('draft') or not version_key(tag):continue
        name=f'Kerosene-{tag.removeprefix("v")}-larp.zip'
        if any(a.get('name')==name and a.get('browser_download_url','').casefold()==f'https://github.com/ACDevkit/Kerosene/releases/download/{tag}/{name}'.casefold() for a in release.get('assets',[])):
            candidates.append(tag)
    if not candidates:raise ValueError('No VODKA-compatible release was found.')
    tag=max(candidates,key=version_key);return tag,f'https://github.com/ACDevkit/Kerosene/releases/tag/{tag}'

def latest_sixm():
    with sixm.request(f'https://api.github.com/repos/{sixm.REPOSITORY}/releases?per_page=30') as r:payload=json.loads(r.read(8*1024*1024))
    candidates=[]
    for release in payload:
        tag=release.get('tag_name','')
        if release.get('draft') or release.get('prerelease') or not version_key(tag):continue
        names={f'{brand}-Setup{suffix}.exe' for brand in ('SixM','VIMP') for suffix in ('','-'+tag.removeprefix('v'))}
        if any(a.get('name') in names and a.get('browser_download_url','').casefold()==f'https://github.com/{sixm.REPOSITORY}/releases/download/{tag}/{a["name"]}'.casefold() for a in release.get('assets',[])):
            candidates.append(tag)
    if not candidates:raise ValueError('No Windows client release was found.')
    tag=max(candidates,key=version_key);return tag,f'https://github.com/{sixm.REPOSITORY}/releases/tag/{tag}'

def comparison(installed,latest):
    a,b=version_key(installed),version_key(latest)
    if not a:return 'Installed version unknown. Compare with the official release before updating.'
    # A numeric PE version does not specify alpha/beta status. Same base is not proof of equality.
    if a[:4]==b[:4] and a[4:]!=b[4:]:return 'Same numeric version; release suffix could not be matched. Review the release notes.'
    if a<b:return 'Update available.'
    if a==b:return 'Installed version matches the latest listed release.'
    return 'Installed version is newer than the latest listed release.'

def kerosene_version(path,downloads=None):
    """Recover the reported version without executing the plugin.

    First match the exact installed binary against cached package contents. Otherwise
    recognize a single standalone version string compiled from src/version.h.
    Neither fallback authenticates manually installed binaries.
    """
    import zipfile
    if not path or not Path(path).is_file():return None
    path=Path(path)
    if path.stat().st_size>128*1024*1024:return None
    expected=digest(path); matches=set()
    if downloads and Path(downloads).is_dir():
        for archive in list(Path(downloads).glob('Kerosene-*-larp.zip'))[:50]:
            version=archive.name.removeprefix('Kerosene-').removesuffix('-larp.zip')
            if not version_key(version):continue
            try:
                with zipfile.ZipFile(archive) as z:
                    for info in z.infolist():
                        if info.filename.replace('\\','/').split('/')[-1].casefold()!=path.name.casefold() or info.file_size!=path.stat().st_size:continue
                        h=hashlib.sha256()
                        with z.open(info) as f:
                            for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
                        if h.hexdigest()==expected:matches.add(version)
            except (OSError,ValueError,zipfile.BadZipFile,RuntimeError):continue
    if len(matches)==1:return next(iter(matches))
    if matches:return None
    # Kerosene exposes KEROSENE_VERSION_STRING, including its alpha/beta tag.
    # Require a standalone NUL-terminated string and reject ambiguous matches.
    data=path.read_bytes()
    if not data.startswith(b'MZ'):return None
    found={x.decode('ascii') for x in re.findall(rb'(?:^|\x00)(\d{1,3}\.\d{1,3}\.\d{1,3}-(?:alpha|beta|rc\d*))(?:\x00)',data)}
    return next(iter(found)) if len(found)==1 else None
