import unittest, shutil, zipfile, json, tkinter as tk
from pathlib import Path
from unittest.mock import patch
import hardening, reliability, test_core, test_v04
from core import STORY,MULTI,Store,writejson

class HardeningTests(unittest.TestCase):
    setUp=test_core.TestStore.setUp;tearDown=test_core.TestStore.tearDown
    def test_low_disk_before_live_change(self):
        with patch.object(hardening.shutil,'disk_usage',return_value=shutil._ntuple_diskusage(100,99,1)):
            with self.assertRaisesRegex(ValueError,'Insufficient free disk'):self.s.activate(STORY)
        self.assertEqual((self.slot/'0').read_text(),'story');self.assertFalse(self.s.cfg['initialized']);self.assertFalse((self.s.root/'transaction.json').exists())
    def test_prepare_recovery_preserves_live(self):
        self.s.activate(STORY);live=self.title/'saves';new=self.title/'.vpm-new-test';old=self.title/'.vpm-old-test'
        new.mkdir();(new/'partial').touch();a=self.s.cfg['active'];writejson(self.s.root/'transaction.json',{'moves':[{'live':str(live),'new':str(new),'old':str(old),'had':True,'hasnew':True}],'previous':a,'next':a,'committed':False,'preparing':True})
        self.s.recover();self.assertFalse(new.exists());self.assertEqual((self.slot/'0').read_text(),'story')
    def test_duplicate_transaction_files_removed(self):
        self.s.activate(STORY);self.s.activate('Sandbox');self.assertFalse((self.s.root/'stage').exists());self.assertFalse(list((self.s.root/'archive').glob('transaction-*')))
    def test_missing_profile_metadata_retained(self):
        self.s.create('Custom');shutil.rmtree(self.s.profile('Custom'));self.s.discover();self.assertIn('Custom',self.s.cfg['missing_profiles']);self.assertNotIn('Custom',self.s.available_profiles());self.s.current_save_matches()
    def test_missing_active_blocks_sync(self):
        self.s.activate('Sandbox');shutil.rmtree(self.s.profile('Sandbox'))
        with self.assertRaisesRegex(ValueError,'active profile folder is missing'):self.s.sync()
    def test_pending_mod_and_save_and_external(self):
        self.s.activate('Sandbox');self.assertFalse(hardening.pending(self.s,'Sandbox',None));mod=self.s.profile('Sandbox')/'mods'/'example.dll';mod.write_text('example');self.assertTrue(hardening.pending(self.s,'Sandbox',None));self.s.activate('Sandbox');self.assertFalse(hardening.pending(self.s,'Sandbox',None));self.assertTrue(hardening.pending(self.s,'Sandbox',self.s.new_save('Sandbox')));(self.runtime/'mods'/'external.dll').write_text('outside');self.assertTrue(hardening.pending(self.s,'Sandbox',None))
    def test_executable_drift_prevents_attribution(self):
        self.s.activate(STORY);(self.runtime/'vodka.exe').write_text('updated');(self.slot/'0').write_text('changed')
        with self.assertRaisesRegex(ValueError,'changed since deployment'):self.s.sync()
        self.assertEqual((self.s.data(STORY)/self.slot.relative_to(self.title)/'0').read_text(),'story')
    def test_profile_export_import_and_omit_mods(self):
        self.s.create('Demo','star');self.s.import_save('Demo',self.title);mod=self.p/'example.dll';mod.write_text('mod');self.s.add_mod('Demo',mod);self.s.cfg['profiles']['Demo']['disabled']=['example'];self.s.save()
        out=self.p/'profile.zip';hardening.export_profile(self.s,'Demo',out,True);n=hardening.import_profile(self.s,out);self.assertNotEqual(n,'Demo');self.assertEqual(self.s.cfg['profiles'][n]['icon'],'star');self.assertEqual(self.s.cfg['profiles'][n]['disabled'],['example']);self.assertEqual(len(self.s.entries(n)),1);self.assertEqual(len(self.s.mods(n)),1)
        out2=self.p/'nomods.zip';hardening.export_profile(self.s,'Demo',out2);n2=hardening.import_profile(self.s,out2);self.assertEqual(self.s.mods(n2),[]);self.assertEqual((self.slot/'0').read_text(),'story')
    def test_profile_import_invalid_slot(self):
        z=self.p/'badprofile.zip'
        with zipfile.ZipFile(z,'w') as f:
            f.writestr('vpm-profile.json',json.dumps({'format':1,'name':'bad'}));f.writestr('profile/snapshots/a/meta.json',json.dumps({'slot':'../../outside'}))
        with self.assertRaisesRegex(ValueError,'Unsafe snapshot slot'):hardening.import_profile(self.s,z)
        self.assertFalse((self.s.profiles/'bad').exists())
    def test_mod_replace_validation_and_restore(self):
        p=self.p/'example.dll';p.write_text('old');self.s.add_mod('Sandbox',p);p.write_text('new');self.s.add_mod('Sandbox',p,replace=True)
        dest=self.s.profile('Sandbox')/'mods'/'example'/'mods'/'example.dll';self.assertEqual(dest.read_text(),'new');row=next(r for r in reliability.catalog(self.s) if r['kind']=='mod');reliability.restore(self.s,row);self.assertEqual(dest.read_text(),'old');self.assertTrue(row['path'].exists())
    def test_vimp_latest_requires_official_digest(self):
        import sixm
        tag='v0.12.0';a={'name':'VIMP-Setup.exe','browser_download_url':f'https://github.com/{sixm.REPOSITORY}/releases/download/{tag}/VIMP-Setup.exe','size':123,'digest':'sha256:'+'a'*64};p={'tag_name':tag,'assets':[a]}
        self.assertEqual(sixm.latest_asset_info(p)[3],tag)
        a['digest']='';self.assertRaises(ValueError,sixm.latest_asset_info,p)
    def test_blank_profile_roundtrip(self):
        self.s.create('Empty');self.s.new_save('Empty');out=self.p/'blank.zip';hardening.export_profile(self.s,'Empty',out);n=hardening.import_profile(self.s,out);self.assertEqual(len(self.s.entries(n)),1)
    def test_raw_recovery_listed_and_privacy(self):
        raw=self.s.root/'archive'/'transaction-test';raw.write_text('raw');r=next(r for r in reliability.catalog(self.s) if r['path']==raw);self.assertEqual(r['kind'],'files');reliability.delete_recovery(self.s,r);self.assertFalse(raw.exists());self.assertNotIn(str(self.p),hardening.diagnostics(self.s))

class HardeningUI(unittest.TestCase):
    setUp=test_v04.TestUI.setUp;tearDown=test_v04.TestUI.tearDown
    setUpFixture=test_v04.TestUI.setUpFixture;tearDownFixture=test_v04.TestUI.tearDownFixture
    top=test_v04.TestUI.top;widgets=test_v04.TestUI.widgets
    def test_same_profile_pending_button(self):
        self.s.activate('Sandbox');self.app.selected='Sandbox';self.app.render();self.assertFalse(self.app.deploy_button.winfo_manager());(self.s.profile('Sandbox')/'mods'/'new.dll').write_text('fixture');self.app.render();self.assertTrue(self.app.deploy_button.winfo_manager());self.assertIn('Pending changes',self.app.active_status.cget('text'))
    def test_recovery_blocks_launch(self):
        self.s.activate(STORY);self.app.selected=STORY;writejson(self.s.root/'transaction.json',{'fixture':True});self.app.render();self.assertEqual(self.app.start.cget('state'),'disabled');self.assertTrue(self.app.recover_button.winfo_manager())
    def test_settings_tabs(self):
        self.app.settings_home();self.w.update();d=self.top()[0];self.assertEqual(d.title(),'Settings');self.assertEqual(list(d.settings_tabs),['General','Paths','Backups','About']);self.assertEqual(d.settings_selected,'General')


class UpdateCompatibilityTests(unittest.TestCase):
    setUp=test_core.TestStore.setUp;tearDown=test_core.TestStore.tearDown

    def test_in_place_update_can_be_verified_with_backup(self):
        self.s.activate(STORY);(self.runtime/'vodka.exe').write_text('updated')
        (self.slot/'0').write_text('new progress')
        self.assertTrue(hardening.review_reason(self.s))
        before=dict(self.s.cfg['paths'])
        backups=self.s.review_installation(before,keep_active=True)
        self.assertEqual(self.s.cfg['active']['profile'],STORY)
        self.assertFalse(hardening.review_reason(self.s))
        self.assertIsNone(json.loads((backups[0]/'origin.json').read_text())['active'])
        self.assertEqual((backups[0]/'data'/self.slot.relative_to(self.title)/'0').read_text(),'new progress')
        self.s.sync()
        self.assertEqual((self.s.data(STORY)/self.slot.relative_to(self.title)/'0').read_text(),'new progress')

    def test_vimp_replacement_requires_review_and_redeploy(self):
        pkg=self.s.profile('Sandbox')/'mods'/'Kerosene.asi';pkg.write_text('trainer')
        self.s.import_current('Sandbox')
        e=self.s.entries('Sandbox')[0]
        self.s.activate('Sandbox',e)
        saved=self.s.data('Sandbox',e['snapshot'])/self.slot.relative_to(self.title)/'0'
        self.assertEqual(saved.read_text(),'story')
        (self.runtime/'mods'/'Kerosene.asi').unlink()
        (self.runtime/'mods'/'VIMP.asi').write_text('foreign')
        (self.runtime/'mods'/'ViceHook.dll').write_text('hook')
        (self.slot/'0').write_text('unverified live progress')
        self.assertIn('VIMP',hardening.review_reason(self.s))
        with self.assertRaisesRegex(ValueError,'VIMP'):self.s.sync()
        with self.assertRaisesRegex(ValueError,'VIMP'):self.s.activate('Sandbox',e)
        with self.assertRaises(ValueError):self.s.review_installation(self.s.cfg['paths'],keep_active=True)
        backups=self.s.review_installation(self.s.cfg['paths'])
        self.assertIsNone(self.s.cfg['active'])
        self.assertEqual(saved.read_text(),'story')
        self.assertEqual((backups[0]/'runtime'/'mods'/'VIMP.asi').read_text(),'foreign')
        self.assertEqual((backups[0]/'data'/self.slot.relative_to(self.title)/'0').read_text(),'unverified live progress')
        self.s.activate('Sandbox',e)
        self.assertFalse((self.runtime/'mods'/'VIMP.asi').exists())
        self.assertEqual((self.runtime/'mods'/'Kerosene.asi').read_text(),'trainer')
        self.assertFalse(hardening.review_reason(self.s))
        self.assertTrue(backups[0].exists())

    def test_path_change_preserves_old_and_new_even_without_old_executable(self):
        self.s.activate(STORY)
        new=self.p/'replacement';new.mkdir()
        for name in ('vodka.exe','vodka-launcher.exe'):(new/name).touch()
        title=new/'7952987A';shutil.copytree(self.title,title)
        (title/self.slot.relative_to(self.title)/'0').write_text('different')
        (self.runtime/'vodka.exe').unlink()
        paths={'title':str(title),'runtime':str(new/'vodka.exe'),'launcher':str(new/'vodka-launcher.exe')}
        backups=self.s.review_installation(paths)
        self.assertEqual(len(backups),2)
        self.assertIsNone(self.s.cfg['active'])
        self.assertEqual(self.s.paths(),(title.resolve(),(new/'vodka-launcher.exe').resolve(),new.resolve()))
        self.assertEqual([(b/'data'/self.slot.relative_to(self.title)/'0').read_text() for b in backups],['story','different'])
        self.assertEqual((self.slot/'0').read_text(),'story')
        self.assertEqual((title/self.slot.relative_to(self.title)/'0').read_text(),'different')

    def test_review_checks_game_closed_and_preserves_state_on_failure(self):
        self.s.activate(STORY);before=json.loads(self.s.file.read_text(encoding='utf-8'))
        (self.runtime/'vodka.exe').write_text('new')
        def fail():raise ValueError('Game running')
        with self.assertRaisesRegex(ValueError,'Game running'):self.s.review_installation(self.s.cfg['paths'],check_closed=fail)
        self.assertEqual(self.s.cfg,before)
        with patch.object(self.s,'_capture_locations',side_effect=OSError('backup failed')):
            with self.assertRaises(OSError):self.s.review_installation(self.s.cfg['paths'])
        self.assertEqual(self.s.cfg,before)
        self.assertEqual((self.slot/'0').read_text(),'story')

    def test_native_toggle_and_external_mod_folder(self):
        from discovery import verify_launcher_mods
        cfg=self.runtime/'launcher-config.json';roots=self.s.paths()
        with patch.dict('os.environ',{'LARP_MODS_DIR':''}):
            writejson(cfg,{'paths':{'larpExe':str(self.runtime/'vodka.exe'),'dataDir':str(self.title.parent)},'launch':{'disableNativeMods':True}})
            verify_launcher_mods(*roots)
            with self.assertRaisesRegex(ValueError,'Native mods'):verify_launcher_mods(*roots,requires_mods=True)
            writejson(cfg,{'paths':{'modsDir':str(self.p/'external')}})
            with self.assertRaisesRegex(ValueError,'Extra mods folder'):verify_launcher_mods(*roots)
            writejson(cfg,{'paths':{'larpExe':str(self.p/'somewhere'/'vodka.exe')}})
            with self.assertRaisesRegex(ValueError,'different runtime'):verify_launcher_mods(*roots)

    def test_off_plugin_is_not_active_and_vimp_session_is(self):
        self.s.activate(STORY)
        mods=self.runtime/'mods';(mods/'VIMP.asi.off').touch()
        self.assertFalse(hardening.review_reason(self.s))
        (mods/'VIMP').mkdir();(mods/'VIMP'/'mods-state.json').write_text('{}')
        self.assertIn('VIMP',hardening.review_reason(self.s))

    def test_vimp_package_cannot_be_deployed_as_sandbox(self):
        self.s.activate(STORY)
        (self.s.profile('Sandbox')/'mods'/'VIMP.asi').touch()
        with self.assertRaisesRegex(ValueError,'VIMP is included'):self.s.activate('Sandbox')
        self.assertEqual(self.s.cfg['active']['profile'],STORY)
        self.assertFalse((self.runtime/'mods'/'VIMP.asi').exists())

class UpdateCompatibilityUI(unittest.TestCase):
    setUp=test_v04.TestUI.setUp;tearDown=test_v04.TestUI.tearDown
    setUpFixture=test_v04.TestUI.setUpFixture;tearDownFixture=test_v04.TestUI.tearDownFixture
    top=test_v04.TestUI.top;widgets=test_v04.TestUI.widgets

    def test_active_installation_fields_are_editable_and_browse_enabled(self):
        self.s.activate(STORY);self.app.settings();self.w.update()
        d=self.top()[0]
        entries=[c for c in self.widgets(d) if isinstance(c,tk.Entry)]
        browse=[c for c in self.widgets(d) if isinstance(c,tk.Button) and c.cget('text')=='Browse']
        self.assertEqual(len(entries),3);self.assertEqual(len(browse),3)
        self.assertFalse(any(isinstance(c,tk.Label) and 'VIMP launcher' in c.cget('text') for c in self.widgets(d)))
        self.assertTrue(all(c.cget('state')=='normal' for c in entries+browse))
        self.assertEqual(entries[0].get(),self.s.cfg['paths']['launcher'])
        with patch.object(self.appmod.filedialog,'askopenfilename',return_value=str(self.runtime/'vodka-launcher.exe')) as picker:
            browse[0].invoke();picker.assert_called_once()

    def test_changed_installation_shows_review_and_opens_paths(self):
        self.s.activate(STORY);self.app.selected=STORY
        (self.runtime/'vodka.exe').write_text('updated')
        self.app.render();self.assertIn('Review required',self.app.active_status.cget('text'))
        with patch.object(self.app,'settings') as settings:
            self.app.deploy();settings.assert_called_once()
