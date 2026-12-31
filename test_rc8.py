"""FasterMP installation, isolation, migration and startup regressions."""
import hashlib, io, tkinter as tk, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
import fastermp as f
import hardening, reliability, test_core, test_v04
from core import MULTI, STORY, Store

def fixture(root,variant=b'one'):
    root=Path(root);root.mkdir(exist_ok=True)
    archive=root/'client.zip'
    payload={name:b'MZ '+name.encode()+variant for name in f.FILES}
    with zipfile.ZipFile(archive,'w') as z:
        for name,data in payload.items():z.writestr('client/'+name,data)
        z.writestr('unused.bat','never executed')
    hashes={name:hashlib.sha256(data).hexdigest() for name,data in payload.items()}
    hashes[f.ARCHIVE]=f.digest(archive)
    return archive,hashes

def install_fixture(store,root,variant=b'one'):
    archive,hashes=fixture(root,variant)
    with patch.object(f,'latest',return_value=hashes):
        return f.install(store,archive)

class FasterMPTests(unittest.TestCase):
    setUp=test_core.TestStore.setUp
    tearDown=test_core.TestStore.tearDown
    def test_install_deploy_and_switch_isolation(self):
        self.s.activate(STORY)
        install_fixture(self.s,self.p)
        self.assertTrue(f.installed(self.s))
        self.assertEqual(set(p.name for p in (f.package_path(self.s)/'mods').iterdir()),set(f.FILES))
        self.assertFalse((self.runtime/'mods'/'sixm.dll').exists())
        self.s.activate(MULTI)
        self.assertEqual(set(p.name for p in (self.runtime/'mods').iterdir()),set(f.FILES))
        self.slot.mkdir(parents=True);(self.slot/'0').write_text('online');(self.slot/'manifest').write_text('fixture')
        self.assertEqual(self.s.sync(),(False,0,0))
        self.s.activate(STORY)
        self.assertFalse(hardening.native_multiplayer(self.runtime))
        self.assertEqual((self.slot/'0').read_text(),'story')
        self.s.activate('Sandbox');self.assertFalse(hardening.native_multiplayer(self.runtime))
    def test_migrate_legacy_without_executing_or_deleting(self):
        old=self.s.profile(MULTI)/'mods'/'VIMP.asi';old.write_bytes(b'old')
        legacy=self.p/'VIMP.exe';legacy.write_bytes(b'MZ old')
        self.s.cfg['sixm']=str(legacy);self.s.save()
        self.s=Store(self.s.root)
        self.assertIn('FasterMP',self.s.cfg['profiles'][MULTI]['caption'])
        self.assertFalse(f.installed(self.s))
        with self.assertRaisesRegex(ValueError,'Install the verified FasterMP'):self.s.activate(MULTI)
        install_fixture(self.s,self.p);self.s.activate(MULTI)
        self.assertTrue(old.exists());self.assertTrue(legacy.exists())
        self.assertFalse((self.runtime/'mods'/'VIMP.asi').exists())
    def test_download_and_component_hashes(self):
        archive,hashes=fixture(self.p)
        text=''.join(f'{value}  {name}\n' for name,value in hashes.items()).encode()
        self.assertEqual(f.checksums(text),hashes)
        with patch.object(f,'request',side_effect=lambda name:io.BytesIO(text if name==f.SUMS else archive.read_bytes())):
            self.assertEqual(f.install(self.s),'installed')
        self.assertTrue(f.installed(self.s))
        with self.assertRaises(ValueError):f.checksums(text+text)
        with self.assertRaises(ValueError):f.checksums(b'garbage')
        for url in ('http://fastermp.app/downloads/'+f.ARCHIVE,'https://fastermp.app.evil.invalid/downloads/'+f.ARCHIVE,'https://fastermp.app/downloads/anything.exe'):
            with self.assertRaises(ValueError):f.official_url(url)
    def test_update_recovery_and_bad_hash(self):
        install_fixture(self.s,self.p)
        old=f.validate_package(f.package_path(self.s),True)
        archive,hashes=fixture(self.p,b'two')
        corrupt=dict(hashes);corrupt['sixm_host.dll']='a'*64
        with patch.object(f,'latest',return_value=corrupt):
            with self.assertRaisesRegex(ValueError,'checksum mismatch'):f.install(self.s,archive)
        self.assertEqual(f.validate_package(f.package_path(self.s),True),old)
        with patch.object(f,'latest',return_value=hashes):f.install(self.s,archive)
        self.assertEqual(f.validate_package(f.package_path(self.s),True),hashes)
        r=next(r for r in reliability.catalog(self.s) if r['kind']=='mod' and r['owner']==MULTI)
        reliability.restore(self.s,r)
        self.assertEqual(f.validate_package(f.package_path(self.s),True),old)
    def test_modified_or_extra_payload_cannot_deploy(self):
        install_fixture(self.s,self.p);self.s.activate(STORY)
        p=f.package_path(self.s)/'mods'
        (p/'sixm_host.dll').write_bytes(b'MZ tampered')
        with self.assertRaisesRegex(ValueError,'checksum mismatch'):self.s.activate(MULTI)
        self.assertEqual(self.s.cfg['active']['profile'],STORY)
        self.assertEqual((self.slot/'0').read_text(),'story')
        (p/'VIMP.asi').touch()
        with self.assertRaisesRegex(ValueError,'Unexpected files'):self.s.activate(MULTI)
    def test_foreign_fastermp_requires_review(self):
        self.s.activate(STORY);(self.runtime/'mods'/'sixm.dll').write_bytes(b'MZ foreign')
        self.assertIn('FasterMP',hardening.review_reason(self.s))
        with self.assertRaisesRegex(ValueError,'FasterMP'):self.s.sync()
        backups=self.s.review_installation(self.s.cfg['paths'],keep_active=False)
        self.assertTrue((backups[0]/'runtime'/'mods'/'sixm.dll').is_file())
        self.s.activate(STORY);self.assertFalse(hardening.native_multiplayer(self.runtime))
        (self.s.profile('Sandbox')/'mods'/'sixm_host.dll').write_bytes(b'MZ foreign')
        with self.assertRaisesRegex(ValueError,'FasterMP'):self.s.activate('Sandbox')
        self.assertFalse(hardening.native_multiplayer(self.runtime))

class StartupTests(unittest.TestCase):
    setUpFixture=test_core.TestStore.setUp
    tearDownFixture=test_core.TestStore.tearDown
    setUp=test_v04.TestUI.setUp
    tearDown=test_v04.TestUI.tearDown
    top=test_v04.TestUI.top
    widgets=test_v04.TestUI.widgets
    def test_first_window_is_full_size(self):
        self.w.update()
        self.assertTrue(self.w.winfo_ismapped())
        self.assertGreaterEqual(self.w.winfo_width(),575)
        self.assertGreaterEqual(self.w.winfo_height(),650)
        self.assertTrue(self.app.story.winfo_ismapped())
        self.assertTrue(self.app.start.winfo_ismapped())
    def test_startup_does_not_discover_retired_client_or_network(self):
        import sixm
        self.s.activate(STORY)
        with patch.object(sixm,'locate',side_effect=AssertionError('Retired client lookup')) as legacy,patch.object(f,'request',side_effect=AssertionError('Unexpected network')) as network:
            self.app.startup()
        legacy.assert_not_called();network.assert_not_called()
        self.assertTrue(self.app.ready)
