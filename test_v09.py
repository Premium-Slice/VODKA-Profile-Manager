import unittest, time, threading, shutil, tkinter as tk, os, sys
import win_runtime
from pathlib import Path
from unittest.mock import patch
from core import STORY, Store, writejson, stamp
import reliability, test_core, test_v04

class ReliabilityTests(unittest.TestCase):
    setUp=test_core.TestStore.setUp;tearDown=test_core.TestStore.tearDown
    def test_sync_preserves_previous_progress_and_noop(self):
        self.s.activate(STORY);slot=self.slot.relative_to(self.title)/'0';stored=self.s.data(STORY)/slot
        self.slot.joinpath('0').write_text('new progress');self.assertEqual(self.s.sync(),(True,0,0));self.assertEqual(stored.read_text(),'new progress')
        rows=reliability.catalog(self.s);row=next(r for r in rows if r['name']=='Previous synchronized progress');self.assertEqual((row['path']/'data'/slot).read_text(),'story')
        count=len(list((self.s.root/'archive').iterdir()));self.assertEqual(self.s.sync(),(False,0,0));self.assertEqual(len(list((self.s.root/'archive').iterdir())),count)
        dest,sn=reliability.restore(self.s,row,'Sandbox');self.assertEqual((self.s.data(dest,sn)/slot).read_text(),'story');self.assertEqual(self.slot.joinpath('0').read_text(),'new progress')
    def test_sync_refuses_unexpected_empty_live(self):
        self.s.activate(STORY);shutil.rmtree(self.title/'saves')
        with self.assertRaisesRegex(ValueError,'unexpectedly empty'):self.s.sync()
        self.assertTrue((self.s.data(STORY)/self.slot.relative_to(self.title)/'0').exists())
    def test_sync_refuses_process_restart_before_commit(self):
        self.s.activate(STORY);(self.slot/'0').write_text('changed');calls=[]
        def verify():
            calls.append(1)
            if len(calls)>1:raise ValueError('Game running')
        with self.assertRaisesRegex(ValueError,'Game running'):self.s.sync(verify)
        self.assertEqual((self.s.data(STORY)/self.slot.relative_to(self.title)/'0').read_text(),'story');self.assertFalse((self.s.root/'transaction.json').exists())
    def test_config_sync_only_owned_and_no_binaries(self):
        pkg=self.p/'testmod';pkg.mkdir();(pkg/'settings.ini').write_text('base');(pkg/'example.asi').write_text('binary');self.s.add_mod('Sandbox',pkg);self.s.activate('Sandbox');root=self.runtime/'mods';(root/'settings.ini').write_text('changed');(root/'example.asi').write_text('new binary');(root/'unknown.json').write_text('{}')
        lib=self.s.profile('Sandbox')/'mods'/'testmod'/'mods';self.assertEqual(self.s.sync()[1:],(1,0));self.assertEqual((lib/'settings.ini').read_text(),'changed');self.assertEqual((lib/'example.asi').read_text(),'binary');self.assertFalse((lib/'unknown.json').exists());self.assertEqual(self.s.sync()[1:],(0,0))
        (root/'settings.ini').write_text('second');self.assertEqual(self.s.sync()[1:],(1,0));self.assertEqual((lib/'settings.ini').read_text(),'second')
        self.s.activate(STORY);self.assertFalse((self.runtime/'mods'/'settings.ini').exists());self.s.activate('Sandbox');self.assertEqual((root/'settings.ini').read_text(),'second')
    def test_config_conflict_preserves_library(self):
        pkg=self.p/'config';pkg.mkdir();(pkg/'foo.ini').write_text('base');self.s.add_mod('Sandbox',pkg);self.s.activate('Sandbox');lib=self.s.profile('Sandbox')/'mods'/'config'/'mods'/'foo.ini';lib.write_text('manual');(self.runtime/'mods'/'foo.ini').write_text('runtime');self.assertEqual(self.s.sync()[1:],(0,1));self.assertEqual(lib.read_text(),'manual')
    def test_shared_config_not_synced(self):
        for n in ('a','b'):
            q=self.p/n;q.mkdir();(q/'common.ini').write_text('same');self.s.add_mod('Sandbox',q)
        self.s.activate('Sandbox');self.assertFalse(self.s.cfg['active']['configs']);(self.runtime/'mods'/'common.ini').write_text('new');self.assertEqual(self.s.sync()[1:],(0,0))
    def test_recover_archived_profile_and_save(self):
        self.s.create('Custom','star');self.s.import_save('Custom',self.title);e=self.s.entries('Custom')[0];self.s.rename_save('Custom',e,'My save');e=self.s.entries('Custom')[0];self.s.delete_save('Custom',e);r=next(r for r in reliability.catalog(self.s) if r['kind']=='save');self.assertEqual(r['owner'],'Custom');n,sn=reliability.restore(self.s,r,'Custom');self.assertEqual(self.s.entries(n)[0]['name'],'My save (Restored)');self.s.remove('Custom');r=next(r for r in reliability.catalog(self.s) if r['kind']=='profile');n,sn=reliability.restore(self.s,r);self.assertEqual(n,'Custom');self.assertEqual(self.s.cfg['profiles'][n]['icon'],'star');self.assertTrue(self.s.entries(n));self.assertTrue(r['path'].exists())
    def test_retention_protects_initial_oldest_latest_unknown_and_archive(self):
        self.s.activate(STORY);old=self.s.capture();time.sleep(.02);middle=self.s.capture();time.sleep(.02);latest=self.s.capture();unknown=self.s.capture(record_active=False);c={r['path'] for r in reliability.cleanup_candidates(self.s,1)};self.assertIn(middle,c);self.assertNotIn(latest,c);self.assertNotIn(unknown,c);self.assertNotIn(Path(self.s.cfg['setup_backup']),c)
        self.assertTrue(all(p.parent==self.s.root/'backups' for p in c))
        writejson(self.s.root/'transaction.json',{'test':True})
        with self.assertRaises(ValueError):reliability.cleanup_candidates(self.s,1)

    def test_native_process_snapshot(self):
        with patch.object(win_runtime.subprocess,'Popen',side_effect=AssertionError('No external process enumeration allowed')):
            names=win_runtime.process_names()
        if os.name=='nt':
            self.assertIn(Path(sys.executable).name.casefold(),names)
        else:self.assertEqual(names,set())
    def test_frozen_environment_isolation(self):
        env={'PATH':r'C:\Windows\System32;C:\Temp\_MEI123;C:\Temp\_MEI123\bin;C:\Temp\_MEI1234',
             '_PYI_APPLICATION_HOME_DIR':r'C:\Temp\_MEI123','_MEIPASS2':'private',
             'TCL_LIBRARY':r'C:\Temp\_MEI123\tcl','LARP_NO_MODS':'1'}
        result=win_runtime.clean_environment(env,r'C:\Temp\_MEI123')
        self.assertEqual(result,{'PATH':r'C:\Windows\System32;C:\Temp\_MEI1234','LARP_NO_MODS':'1'})
        self.assertIn('_MEIPASS2',env)
    def test_gameplay_polling_budget(self):
        self.assertEqual(win_runtime.GAME_POLL_MS,10000)
        self.assertGreaterEqual(win_runtime.EXIT_CONFIRM_MS,2000)
        self.assertGreaterEqual(win_runtime.LAUNCH_GRACE_SECONDS,15)

class WorkerUI(unittest.TestCase):
    setUp=test_v04.TestUI.setUp;tearDown=test_v04.TestUI.tearDown
    setUpFixture=test_v04.TestUI.setUpFixture;tearDownFixture=test_v04.TestUI.tearDownFixture
    top=test_v04.TestUI.top;widgets=test_v04.TestUI.widgets
    def wait(self,ms=450):self.w.after(ms,self.w.quit);self.w.mainloop();self.w.update()
    def test_worker_responsive_and_serialized(self):
        seen=[];ident=threading.get_ident();self.app.selected='Sandbox';self.app.render()
        def work():time.sleep(.18);return threading.get_ident()
        self.assertTrue(self.app.run_job('Test operation',work,lambda x:seen.append((x,threading.get_ident()))));self.assertFalse(self.app.run_job('Duplicate',work));self.assertEqual(self.app.start.cget('state'),'disabled');self.w.after(40,lambda:seen.append('responsive'));self.wait();self.assertEqual(seen[0],'responsive');self.assertNotEqual(seen[1][0],ident);self.assertEqual(seen[1][1],ident);self.assertFalse(self.app.file_busy)
    def test_exit_sync_actual_data(self):
        self.s.activate(STORY);(self.slot/'0').write_text('exit progress');self.app.apply_process_state('running');self.app.apply_process_state('closed');self.wait(800);self.assertEqual((self.s.data(STORY)/self.slot.relative_to(self.title)/'0').read_text(),'exit progress');self.assertFalse(self.app.file_busy);self.assertIn('synchronized',self.app.status.cget('text'))
    def test_gameplay_defers_inventory_and_watch(self):
        self.s.activate(STORY);self.app.selected=STORY;self.app.render()
        with patch.object(self.appmod.hardening,'pending',side_effect=AssertionError('No inventory during gameplay')),patch.object(self.s,'discover',side_effect=AssertionError('No discovery during gameplay')),patch.object(self.app,'fingerprint',side_effect=AssertionError('No folder scan during gameplay')):
            self.app.apply_process_state('running');self.app.watch()
            self.assertEqual(self.app.start.cget('state'),'disabled')
    def test_exit_requires_two_clean_samples_and_survives_unknown(self):
        self.s.activate(STORY);self.app.apply_process_state('running')
        self.app.accept_process_sample('closed');self.assertEqual(self.app.game_state,'running')
        self.app.accept_process_sample('unknown');self.assertEqual(self.app.game_state,'unknown')
        self.app.accept_process_sample('closed');self.assertEqual(self.app.game_state,'unknown')
        self.app.accept_process_sample('closed');self.assertEqual(self.app.game_state,'closed');self.assertTrue(self.app.sync_pending)
    def test_recovery_dialog_opens_and_restores(self):
        self.s.activate(STORY);self.app.recovery_manager();self.wait();d=next(w for w in self.top() if w.title()=='Backups & recovery');ls=next(w for w in self.widgets(d) if isinstance(w,tk.Listbox));self.assertGreater(ls.size(),0)
        b=next(w for w in self.widgets(d) if isinstance(w,tk.Button) and w.cget('text')=='Restore a copy')
        with patch.object(self.appmod.messagebox,'askyesno',return_value=True):b.invoke();self.wait()
        self.assertFalse(d.winfo_exists());self.assertTrue(any(e['snapshot'] for e in self.s.entries(STORY)))
