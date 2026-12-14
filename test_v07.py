import unittest, tkinter as tk
from unittest.mock import patch
import test_v04
from core import STORY

class StableUI(unittest.TestCase):
    setUp=test_v04.TestUI.setUp;tearDown=test_v04.TestUI.tearDown
    setUpFixture=test_v04.TestUI.setUpFixture;tearDownFixture=test_v04.TestUI.tearDownFixture
    top=test_v04.TestUI.top;widgets=test_v04.TestUI.widgets
    def prepare(self):
        self.s.import_current('Sandbox')
        self.s.new_save('Sandbox')
        for name in ('Kerosene.asi','Other.dll'):
            (self.s.profile('Sandbox')/'mods'/name).write_text('fixture')
        self.app.selected='Sandbox';self.app.modopen=True;self.app.render();self.w.update()
        return self.app.cards['Sandbox'][1]._detail._panel
    def test_checkbox_artwork_and_keyboard_state(self):
        p=self.prepare();line,v,cb=p._mod_widgets['Kerosene.asi']
        self.assertIsInstance(cb,tk.Checkbutton);self.assertEqual(int(cb.cget('indicatoron')),0)
        self.assertGreaterEqual(self.app.iconimg('checkbox-on').width(),24)
        self.assertEqual(cb.cget('selectimage'),str(self.app.iconimg('checkbox-on')))
        self.assertEqual(cb.cget('image'),str(self.app.iconimg('checkbox-off')))
        self.assertTrue(v.get());cb.invoke();self.w.update();self.assertFalse(v.get());self.assertIn('Kerosene.asi',self.s.cfg['profiles']['Sandbox']['disabled']);self.assertEqual(p._modcount.cget('text'),'1 enabled')
        self.assertIs(cb,p._mod_widgets['Kerosene.asi'][2]);cb.invoke();self.w.update();self.assertTrue(v.get());self.assertEqual(p._modcount.cget('text'),'2 enabled')
    def test_mod_toggles_and_section_collapse_keep_widgets(self):
        p=self.prepare();header=self.app.cards['Sandbox'][2];saves=dict(p._save_rows);mods=dict(p._mod_widgets);outline=self.app.cards['Sandbox'][0]._round_id
        for i in range(8):
            mods['Other.dll'][2].invoke();self.app.toggle_mods();self.app.toggle_mods();self.app.render();self.w.update()
        self.assertIs(self.app.cards['Sandbox'][2],header);self.assertEqual(self.app.cards['Sandbox'][0]._round_id,outline)
        for key,record in saves.items():self.assertIs(record[2],p._save_rows[key][2]);self.assertTrue(record[2].winfo_exists())
        for key,record in mods.items():self.assertIs(record[2],p._mod_widgets[key][2]);self.assertTrue(record[2].winfo_exists())
    def test_save_add_rename_and_mod_discovery_preserve_other_rows(self):
        p=self.prepare();e=self.s.entries('Sandbox')[0];row=p._save_rows[e['id']];cb=p._mod_widgets['Other.dll'][2]
        self.s.rename_save('Sandbox',e,'Updated name');self.app.render();self.w.update();self.assertEqual(row[2].get(),'Updated name');self.assertIs(row[2],p._save_rows[e['id']][2])
        self.s.new_save('Sandbox');self.app.render();self.w.update();expected=[p._save_rows[e['id']][0] for e in self.s.entries('Sandbox')];self.assertEqual(p._rows.pack_slaves(),expected)
        (self.s.profile('Sandbox')/'mods'/'AAA.dll').write_text('fixture');self.app.render();self.w.update();self.assertIs(cb,p._mod_widgets['Other.dll'][2]);self.assertEqual(p._modrows.pack_slaves(),[p._mod_widgets[q.name][0] for q in self.s.mods('Sandbox')])
    def test_flat_reorder_add_remove_retain_selected_card(self):
        p=self.prepare();c=self.app.cards['Sandbox'][0];header=self.app.cards['Sandbox'][2]
        self.s.create('Extra');self.app.render();self.w.update();self.assertIs(c,self.app.cards['Sandbox'][0]);self.assertIs(p,self.app.cards['Sandbox'][1]._detail._panel)
        self.s.cfg['layout']=['Extra','Sandbox'];self.app.render();self.w.update();self.assertEqual(self.app.list.pack_slaves(),[self.app.cards[n][0] for n in self.s.cfg['layout']]+[self.app._add_profile]);self.assertIs(header,self.app.cards['Sandbox'][2])
        self.s.remove('Extra');self.app.render();self.w.update();self.assertIs(c,self.app.cards['Sandbox'][0]);self.assertIs(p,self.app.cards['Sandbox'][1]._detail._panel)
    def test_scroll_gutter_stable(self):
        self.w.geometry('900x1000');self.w.update();width=self.app.canvas.winfo_width();self.assertFalse(self.app.scroll.winfo_manager())
        for i in range(15):self.s.create('Extra '+str(i))
        self.app.render();self.w.update();self.assertTrue(self.app.scroll.winfo_manager());self.assertEqual(width,self.app.canvas.winfo_width())
    def test_noop_refresh_does_not_reconfigure_widgets(self):
        p=self.prepare();field=next(iter(p._save_rows.values()))[2];cb=p._mod_widgets['Other.dll'][2]
        with patch.object(field,'destroy',wraps=field.destroy) as fd,patch.object(cb,'destroy',wraps=cb.destroy) as cd,patch.object(self.app.start,'config',wraps=self.app.start.config) as sc:
            for i in range(4):self.app.render();self.w.update()
            fd.assert_not_called();cd.assert_not_called();sc.assert_not_called()
