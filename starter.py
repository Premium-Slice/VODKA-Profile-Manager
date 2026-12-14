"""Optional user-supplied starter data; never automatically deployed."""
from pathlib import Path
import hashlib
from core import readjson, writejson

ARCHIVE = Path(__file__).resolve().parent / 'starter_saves' / 'DefaultFreeRoam.zip'
SHA256 = '4544ae4e90ecaec7548eeff187d7669ca4ede0f5bd6c9d1d87dac712c8e8e7a1'  # Set at packaging time.

def import_free_roam(store, profile):
    if not ARCHIVE.is_file() or hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()!=SHA256:
        raise ValueError('The bundled Free Roam archive is missing or has changed.')
    sn=store.import_save(profile,ARCHIVE)
    meta=store.profile(profile)/'snapshots'/sn/'meta.json'
    value=readjson(meta,{})
    value['name']='Free Roam'
    writejson(meta,value)
    return sn


def seed_sandbox(store):
    """One-time default for a new/empty Sandbox; never deploy or replace existing progress."""
    if not ARCHIVE.is_file() or store.cfg.get('free_roam_default_initialized'):
        return None
    if (store.root/'transaction.json').exists():return None
    n='Sandbox'
    if n not in store.available_profiles():return None
    # Don't seed over an active environment, a manually created blank save, hidden
    # native slots, or any existing snapshots. Once decided, never resurrect a deletion.
    active=store.cfg.get('active') or {}
    if active.get('profile')==n or any(store.data(n).iterdir()) or any((store.profile(n)/'snapshots').iterdir()):
        store.cfg['free_roam_default_initialized']=True;store.save();return None
    sn=import_free_roam(store,n)
    store.cfg['free_roam_default_initialized']=True;store.save();return sn
