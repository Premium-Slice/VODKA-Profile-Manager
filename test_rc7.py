"""Cross-profile mod actions and verified manager update regressions."""
import hashlib, io, json, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import tkinter as tk
import manager_update as u
import reliability
from core import Store, STORY
from test_core import TestStore
import test_v04

class ModLibraryTests(unittest.TestCase):
    setUp=TestStore.setUp
    tearDown=TestStore.tearDown
    def package(self):
        self.s.create('Custom')
        p=self.p/'Example';p.mkdir()
        (p/'demo.asi').write_bytes(b'fixture')
        (p/'demo.INI').write_text('x=1',encoding='utf-8')
        return self.s.add_mod('Sandbox',p)
    def test_copy_preserves_package_state_and_independent_ini(self):
        self.package()
        self.s.cfg['profiles']['Sandbox']['disabled']=['Example'];self.s.save()
        target=self.s.transfer_mod('Sandbox','Example','Custom')
        self.assertIn('Example',self.s.cfg['profiles']['Custom']['disabled'])
        self.assertTrue(self.s.mod_path('Sandbox','Example').exists())
        ini=self.s.mod_settings('Custom','Example')
        self.assertEqual([p.name for p in ini],['demo.INI'])
        ini[0].write_text('x=2',encoding='utf-8')
        self.assertEqual(self.s.mod_settings('Sandbox','Example')[0].read_text(encoding='utf-8'),'x=1')
        self.assertEqual(target,self.s.mod_path('Custom','Example'))
        with self.assertRaisesRegex(ValueError,'Mod already installed in profile: Custom'):
            self.s.transfer_mod('Sandbox','Example','Custom',True)
        self.assertTrue(self.s.mod_path('Sandbox','Example').exists())
    def test_cut_and_delete_archive(self):
        self.package()
        self.s.cfg['profiles']['Sandbox']['disabled']=['Example'];self.s.save()
        self.s.transfer_mod('Sandbox','Example','Custom',True)
        self.assertFalse(self.s.mods('Sandbox'));self.assertEqual(self.s.cfg['profiles']['Sandbox']['disabled'],[])
        self.assertEqual(self.s.cfg['profiles']['Custom']['disabled'],['Example'])
        backup=self.s.archive_mod('Custom','Example')
        self.assertFalse(self.s.mods('Custom'));self.assertTrue((backup/'package').exists())
        item=next(r for r in reliability.catalog(self.s) if r['path']==backup)
        reliability.restore(self.s,item)
        self.assertTrue(self.s.mod_settings('Custom','Example'))
        self.assertEqual(self.s.cfg['profiles']['Custom']['disabled'],['Example'])
    def test_duplicate_case_and_protected_profiles(self):
        self.package()
        (self.s.profile('Custom')/'mods'/'example').mkdir()
        with self.assertRaisesRegex(ValueError,'Mod already installed in profile: Custom'):
            self.s.transfer_mod('Sandbox','Example','Custom')
        with self.assertRaises(ValueError):self.s.transfer_mod('Sandbox','Example',STORY)
    def test_copy_and_move_rollback_on_save_failure(self):
        self.package()
        for move in (False,True):
            with patch.object(self.s,'save',side_effect=OSError('disk error')):
                with self.assertRaises(OSError):self.s.transfer_mod('Sandbox','Example','Custom',move)
            self.assertTrue(self.s.mods('Sandbox'));self.assertFalse(self.s.mods('Custom'))

class UpdaterTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name)
        self.exe=self.p/'VODKA-Profile-Manager.exe';self.old=b'MZ original';self.new=b'MZ verified replacement';self.exe.write_bytes(self.old)
    def tearDown(self):self.tmp.cleanup()
    def metadata(self,tag='v1.0.0-rc.8',**kwargs):
        return dict(tag_name=tag,draft=False,prerelease='-rc.' in tag,assets=[dict(name=u.ASSET,browser_download_url=f'{u.RELEASES}/download/{tag}/{u.ASSET}',size=len(self.new),digest='sha256:'+hashlib.sha256(self.new).hexdigest())]) | kwargs
    def stage(self):
        with patch.object(u,'request',side_effect=lambda url:io.BytesIO(self.new)):
            return u.prepare(self.exe,u.release_info(self.metadata()),'1.0.0-rc.7')
    def test_version_selection(self):
        versions=[self.metadata('v1.0.0-rc.9'),self.metadata('v1.0.0-rc.10'),self.metadata('v1.0.0-rc.11',draft=True)]
        self.assertEqual(u.select_release(versions,'1.0.0-rc.7').tag,'v1.0.0-rc.10')
        self.assertIsNone(u.select_release(versions,'1.0.0'))
        self.assertIsNone(u.select_release(versions,'1.0.0-rc.10'))
        versions.append(self.metadata('v1.0.1'))
        self.assertEqual(u.select_release(versions,'1.0.0').tag,'v1.0.1')
        with patch.object(u,'request',return_value=io.BytesIO(json.dumps(versions).encode())):
            self.assertEqual(u.check('1.0.0-rc.7').tag,'v1.0.1')
    def test_bad_release_metadata(self):
        for field,bad in [('browser_download_url','https://example.com/untrusted.exe'),('digest',None),('size',u.LIMIT+1)]:
            meta=self.metadata();meta['assets'][0][field]=bad
            with self.assertRaises(ValueError):u.release_info(meta)
    def test_verified_replacement_and_recovery(self):
        folder=self.stage();helper=folder/u.HELPER
        self.assertEqual(self.exe.read_bytes(),self.old)
        self.assertEqual(u.replace_verified(helper,'1.0.0-rc.7'),self.exe)
        self.assertEqual(self.exe.read_bytes(),self.new)
        self.assertEqual(helper.read_bytes(),self.old)
        u.restore_previous(helper,self.exe)
        self.assertEqual(self.exe.read_bytes(),self.old)
    def test_bad_download_and_modified_staging(self):
        with patch.object(u,'request',return_value=io.BytesIO(b'MZ altered')):
            with self.assertRaises(ValueError):u.prepare(self.exe,u.release_info(self.metadata()),'1.0.0-rc.7')
        self.assertFalse(list(self.p.glob(u.PREFIX+'*')))
        folder=self.stage();(folder/u.CANDIDATE).write_bytes(b'MZ tampered')
        with self.assertRaises(ValueError):u.replace_verified(folder/u.HELPER,'1.0.0-rc.7')
        self.assertEqual(self.exe.read_bytes(),self.old)
    def test_abort_if_game_opens_or_executable_changes(self):
        folder=self.stage()
        def open_game():raise ValueError('Game is open')
        with self.assertRaisesRegex(ValueError,'Game is open'):
            u.replace_verified(folder/u.HELPER,'1.0.0-rc.7',check_closed=open_game)
        self.assertEqual(self.exe.read_bytes(),self.old)
        self.exe.write_bytes(b'MZ changed')
        with self.assertRaisesRegex(ValueError,'installed executable changed'):
            u.replace_verified(folder/u.HELPER,'1.0.0-rc.7')
        self.assertEqual(self.exe.read_bytes(),b'MZ changed')
    def test_same_version_never_downloaded(self):
        with patch.object(u,'request') as network:
            with self.assertRaises(ValueError):u.prepare(self.exe,u.release_info(self.metadata()),'1.0.0-rc.8')
            network.assert_not_called()

class MenuUITests(unittest.TestCase):
    setUpFixture=TestStore.setUp
    tearDownFixture=TestStore.tearDown
    setUp=test_v04.TestUI.setUp
    tearDown=test_v04.TestUI.tearDown
    top=test_v04.TestUI.top
    widgets=test_v04.TestUI.widgets
    def test_context_menu_and_empty_profile_paste(self):
        src=self.p/'Example';src.mkdir()
        (src/'example.asi').write_bytes(b'mod')
        (src/'example.ini').write_text('x=1',encoding='utf-8')
        self.s.add_mod('Sandbox',src);self.s.create('Custom');self.app.render()
        menu=[]
        with patch.object(tk.Menu,'tk_popup',lambda m,*a:menu.append(m)):
            self.app.mod_menu(SimpleNamespace(x_root=10,y_root=10),'Sandbox','Example')
            self.assertEqual([menu[0].entrycget(i,'label') for i in range(menu[0].index('end')+1) if menu[0].type(i)!='separator'],['Copy','Cut','Paste','Mod Settings','Open mod folder','Disable','Delete'])
            menu[0].invoke(0)
            self.app.mod_menu(SimpleNamespace(x_root=10,y_root=10),'Custom')
            self.assertEqual(menu[1].entrycget(0,'label'),'Paste')
            self.assertEqual(menu[1].entrycget(0,'state'),'normal')
            menu[1].invoke(0)
            self.w.after(400,self.w.quit);self.w.mainloop()
        self.assertTrue(self.s.mods('Custom'));self.assertTrue(self.s.mods('Sandbox'))
        with patch.object(self.appmod.messagebox,'showinfo') as info:self.app.paste_mod('Custom')
        self.assertEqual(info.call_args.args[1],'Mod already installed in profile: Custom')
    def test_optional_kerosene_reminder(self):
        self.assertTrue(self.app.mod_warning('Sandbox'))
        self.app.prompt_missing('Sandbox');self.w.update()
        dialog=self.top()[0]
        next(w for w in self.widgets(dialog) if isinstance(w,tk.Button) and w.cget('text')=='Continue without Kerosene').invoke()
        self.assertTrue(self.app.missing('Sandbox'));self.assertFalse(self.app.mod_warning('Sandbox'))
        self.assertTrue(Store(self.s.root).cfg['profiles']['Sandbox']['kerosene_warning_dismissed'])
        self.app.set_kerosene_warning(True)
        self.assertTrue(self.app.mod_warning('Sandbox'))
