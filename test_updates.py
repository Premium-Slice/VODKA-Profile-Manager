import unittest, json, io, tkinter as tk
from unittest.mock import patch
import test_v04, mod_updates, sixm, test_rc8
class UpdateTests(unittest.TestCase):
    def test_version_comparison(self):
        self.assertEqual(mod_updates.comparison('0.8.1','v0.10.0'),'Update available.')
        self.assertIn('unknown',mod_updates.comparison(None,'v0.10.0'))
        self.assertIn('matches',mod_updates.comparison('0.11.1-alpha','v0.11.1-alpha'))
    def test_current_installer_metadata(self):
        a={'name':'VIMP-Setup.exe','browser_download_url':f'https://github.com/{sixm.REPOSITORY}/releases/download/{sixm.CURRENT_TAG}/VIMP-Setup.exe','size':123,'digest':'sha256:'+sixm.CURRENT_DIGEST};p={'tag_name':sixm.CURRENT_TAG,'assets':[a]}
        self.assertEqual(sixm.current_asset_info(p)[2],sixm.CURRENT_DIGEST)
        a['digest']='sha256:'+'a'*64
        with self.assertRaises(ValueError):sixm.current_asset_info(p)
    def test_release_check_uses_current_project(self):
        releases=[{'tag_name':f'v{tag}','assets':[{'name':'VIMP-Setup.exe','browser_download_url':f'https://github.com/{sixm.REPOSITORY}/releases/download/v{tag}/VIMP-Setup.exe'}]} for tag in ('0.9.0','0.10.0')]
        with patch.object(sixm,'request',return_value=io.BytesIO(json.dumps(releases).encode())):self.assertEqual(mod_updates.latest_sixm()[0],'v0.10.0')
    def test_kerosene_release_compatible(self):
        def r(tag,variant):
            name=f'Kerosene-{tag}-{variant}.zip';return {'tag_name':'v'+tag,'assets':[{'name':name,'browser_download_url':f'https://github.com/ACDevkit/Kerosene/releases/download/v{tag}/{name}'}]}
        with patch.object(sixm,'request',return_value=io.BytesIO(json.dumps([r('0.12.0','victory-darner'),r('0.11.1-alpha','larp')]).encode())):self.assertEqual(mod_updates.latest_kerosene()[0],'v0.11.1-alpha')
class UpdateUI(unittest.TestCase):
    setUp=test_v04.TestUI.setUp;tearDown=test_v04.TestUI.tearDown
    setUpFixture=test_v04.TestUI.setUpFixture;tearDownFixture=test_v04.TestUI.tearDownFixture
    top=test_v04.TestUI.top;widgets=test_v04.TestUI.widgets
    def test_installed_button_and_update_window(self):
        q=self.s.profile('Sandbox')/'mods'/'Kerosene.asi';q.write_text('fixture');self.app.selected='Sandbox';self.app.render();self.w.update()
        b=next(c for c in self.widgets(self.app.cards['Sandbox'][1]) if isinstance(c,tk.Button) and 'Kerosene installed' in c.cget('text'))
        self.assertTrue(b.cget('image'))
        with patch.object(mod_updates,'latest_kerosene',return_value=('v0.11.1-alpha','https://github.com/ACDevkit/Kerosene/releases/tag/v0.11.1-alpha')):
            b.invoke();self.w.after(300,self.w.quit);self.w.mainloop();d=self.top()[0];self.assertEqual(d.title(),'Kerosene · Updates');self.assertTrue(any(isinstance(c,tk.Label) and 'Latest release: v0.11.1-alpha'==c.cget('text') for c in self.widgets(d)))
    def test_fastermp_button(self):
        test_rc8.install_fixture(self.s,self.p);self.app.selected='Multiplayer';self.app.render();self.w.update()
        self.assertTrue(any(isinstance(c,tk.Button) and 'FasterMP installed' in c.cget('text') for c in self.widgets(self.app.cards['Multiplayer'][1])))

