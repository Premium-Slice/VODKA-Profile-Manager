"""Download only a VODKA-compatible LARP package from the original repository."""
import hashlib,json,re,os,zipfile
from pathlib import Path
from sixm import request,LIMIT,check_url
RELEASE='https://github.com/ACDevkit/Kerosene/releases'
API='https://api.github.com/repos/ACDevkit/Kerosene/releases?per_page=15'
def asset_info(payload):
    for release in payload:
        if release.get('draft'):continue
        tag=release.get('tag_name','')
        if not re.fullmatch(r'v?\d+\.\d+\.\d+(?:-[a-zA-Z0-9.]+)?',tag):continue
        for a in release.get('assets',[]):
            name=a.get('name',''); u=a.get('browser_download_url',''); digest=a.get('digest') or ''; size=a.get('size')
            if not re.fullmatch(r'Kerosene-[0-9a-zA-Z.\-]+-larp\.zip',name):continue
            if u.casefold()!=f'https://github.com/ACDevkit/Kerosene/releases/download/{tag}/{name}'.casefold():continue
            check_url(u)
            if not isinstance(size,int) or not 0<size<=LIMIT:raise ValueError('Unexpected package size.')
            if not re.fullmatch(r'sha256:[a-fA-F0-9]{64}',digest):raise ValueError('No published SHA-256. Use the official release and import manually.')
            return u,size,digest.split(':')[1].lower(),name
    raise ValueError('No matching LARP ZIP found. Use the official release and import manually.')
def download(folder,progress=lambda n,t:None,cancel=lambda:False):
    with request(API) as response:payload=json.loads(response.read(8*1024*1024))
    url,size,expected,name=asset_info(payload); folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    dest=folder/name;part=dest.with_suffix('.part'); h=hashlib.sha256();total=0
    try:
        with request(url) as response,part.open('wb') as out:
            while True:
                if cancel():raise InterruptedError('Download canceled.')
                b=response.read(128*1024)
                if not b:break
                total+=len(b)
                if total>size:raise ValueError('Package larger than expected.')
                h.update(b);out.write(b);progress(total,size)
        if cancel():raise InterruptedError('Download canceled.')
        if total!=size or h.hexdigest()!=expected or not zipfile.is_zipfile(part):raise ValueError('ZIP size, format or SHA-256 verification failed.')
        os.replace(part,dest);return dest,expected
    finally:
        if part.exists():part.unlink()
