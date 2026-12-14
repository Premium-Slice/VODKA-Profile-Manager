import unittest, tkinter as tk
from unittest.mock import patch
from pathlib import Path
from core import STORY, Store
import test_v04, test_core

class UsabilityTests(unittest.TestCase):
    setUp=test_v04.TestUI.setUp;tearDown=test_v04.TestUI.tearDown
    setUpFixture=test_v04.TestUI.setUpFixture;tearDownFixture=test_v04.TestUI.tearDownFixture
    top=test_v04.TestUI.top;widgets=test_v04.TestUI.widgets
    def test_vanilla_and_active_distinct(self):
        self.s.activate(STORY);self.app.selected='Sandbox';self.app.render();self.w.update()
        header=self.app.cards[STORY][2]
        self.assertTrue(any(isinstance(x,tk.Label) and x.cget('text')=='Vanilla' for x in self.widgets(header)))
        self.assertTrue(header._active.winfo_manager());self.assertFalse(self.app.cards['Sandbox'][2]._active.winfo_manager())
        self.assertIn('Vanilla',self.app.active_status.cget('text'));self.assertIn('Sandbox',self.app.summary.cget('text'))
        self.assertEqual(self.s.cfg['active']['profile'],STORY)
        self.assertEqual(Store(self.s.root).cfg['active']['profile'],STORY)
        with self.assertRaises(ValueError):self.s.create('Vanilla')
    def test_game_running_and_unknown_lock_start(self):
        self.app.selected='Sandbox';self.app.render();self.assertEqual(self.app.start.cget('state'),'normal')
        for state in ('running','unknown','checking'):
            self.app.apply_process_state(state);self.assertEqual(self.app.start.cget('state'),'disabled')
            with patch.object(self.s,'activate') as activate:self.app.launch();activate.assert_not_called()
        self.app.apply_process_state('closed');self.assertEqual(self.app.start.cget('state'),'normal')
    def test_game_exit_refreshes_without_switching(self):
        self.s.activate(STORY);self.app.selected=STORY;self.app.render();self.app.apply_process_state('running')
        with patch.object(self.s,'activate') as activate:self.app.apply_process_state('closed');activate.assert_not_called()
        self.assertIn('Save information refreshed',self.app.status.cget('text'));self.assertEqual(self.s.cfg['active']['profile'],STORY)
    def test_native_file_and_folder_picker(self):
        path=self.p/'plugin.asi';path.write_text('example');v=tk.StringVar()
        with patch.object(self.appmod.filedialog,'askopenfilename',return_value=str(path)) as f:
            self.app.native_pick(self.w,v,True,False);self.assertEqual(v.get(),str(path));self.assertEqual(f.call_args.kwargs['parent'],self.w)
        with patch.object(self.appmod.filedialog,'askdirectory',return_value=str(self.p)) as f:
            self.app.native_pick(self.w,v,False,True);self.assertEqual(v.get(),str(self.p));self.assertTrue(f.call_args.kwargs['mustexist'])
        self.assertEqual(self.s.cfg['last_browse']['mod'],str(self.p));self.assertEqual(self.s.cfg['last_browse']['save'],str(self.p))
        with patch.object(self.appmod.filedialog,'askopenfilename',return_value=''):self.app.native_pick(self.w,v,True,False);self.assertEqual(v.get(),str(self.p))
    def test_drop_sets_path_without_import(self):
        path=self.p/'plugin.asi';path.write_text('example');v=tk.StringVar()
        with patch.object(self.appmod.native_drop,'attach',return_value=True) as attach:
            self.assertTrue(self.app.attach_drop(self.w,v,True));callback=attach.call_args.args[1]
        callback([str(path)]);self.assertEqual(v.get(),str(path));self.assertEqual(self.s.mods('Sandbox'),[])
        with patch.object(self.appmod.messagebox,'showinfo') as info:callback([str(path),str(path)]);info.assert_called_once()
    def test_app_icon_assets(self):
        self.assertEqual(self.app.app_icon.width(),256);self.assertTrue((Path(self.appmod.__file__).parent/'icons'/'app.ico').is_file())
