"""RC9 security and update indicator regression coverage."""
import ssl, struct, sys, unittest, urllib.error, urllib.request, zlib
from types import SimpleNamespace
from unittest.mock import Mock, patch
import fastermp, manager_update, secure_http, sixm, update_badge
import test_v04

class TlsTests(unittest.TestCase):
    def test_native_windows_tls(self):
        fake=Mock(return_value=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT))
        with patch.object(secure_http,'os',SimpleNamespace(name='nt')),patch.dict(sys.modules,{'truststore':SimpleNamespace(SSLContext=fake)}):
            ctx=secure_http.tls_context()
        fake.assert_called_once_with(ssl.PROTOCOL_TLS_CLIENT)
        self.assertEqual(ctx.verify_mode,ssl.CERT_REQUIRED)
        self.assertTrue(ctx.check_hostname)
        self.assertEqual(ctx.minimum_version,ssl.TLSVersion.TLSv1_2)
    def test_missing_frozen_windows_dependency_fails_closed(self):
        with patch.object(secure_http,'os',SimpleNamespace(name='nt')),patch.object(sys,'frozen',True,create=True),patch.dict(sys.modules,{'truststore':None}):
            with self.assertRaisesRegex(RuntimeError,'certificate support'):secure_http.tls_context()
    def test_source_context_verified(self):
        with patch.object(secure_http,'os',SimpleNamespace(name='posix')):
            ctx=secure_http.tls_context()
            self.assertEqual(ctx.verify_mode,ssl.CERT_REQUIRED);self.assertTrue(ctx.check_hostname)
    def test_expired_certificate_never_retried_unverified(self):
        err=ssl.SSLCertVerificationError(1,'certificate has expired')
        for failure in (err,urllib.error.URLError(err)):
            with self.subTest(failure=failure),patch.object(secure_http,'tls_context',return_value=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)),patch.object(secure_http.urllib.request,'build_opener') as builder:
                builder.return_value.open.side_effect=failure
                with self.assertRaisesRegex(secure_http.CertificateValidationError,'date/time'):
                    secure_http.open_verified(urllib.request.Request(manager_update.API),sixm.SafeRedirect())
                builder.assert_called_once();builder.return_value.open.assert_called_once()
    def test_normal_network_failure_not_reclassified(self):
        with patch.object(secure_http,'tls_context',return_value=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)),patch.object(secure_http.urllib.request,'build_opener') as builder:
            builder.return_value.open.side_effect=urllib.error.URLError('timeout')
            with self.assertRaises(urllib.error.URLError):secure_http.open_verified(urllib.request.Request(manager_update.API),sixm.SafeRedirect())
    def test_official_downloads_use_verified_transport_and_redirect_guards(self):
        with patch.object(sixm,'open_verified') as request:
            sixm.request(manager_update.API);req,guard=request.call_args.args
            self.assertEqual(req.full_url,manager_update.API);self.assertIsInstance(guard,sixm.SafeRedirect)
            with self.assertRaises(ValueError):sixm.request('https://example.org/fake.exe')
            request.assert_called_once()
        with patch.object(fastermp,'open_verified') as request:
            fastermp.request(fastermp.SUMS);req,guard=request.call_args.args
            self.assertEqual(req.full_url,fastermp.BASE+fastermp.SUMS);self.assertIsInstance(guard,fastermp.OfficialRedirect)
            with self.assertRaises(ValueError):fastermp.request('unknown.zip')
            request.assert_called_once()

class BadgeTests(unittest.TestCase):
    def test_transparent_icon_both_arrows_and_dot(self):
        for size in (20,32,48):
            data=update_badge.png(size)
            self.assertEqual(data[:8],b'\x89PNG\r\n\x1a\n')
            self.assertEqual(struct.unpack('>II',data[16:24]),(size,size))
            length=struct.unpack('>I',data[33:37])[0]
            self.assertEqual(data[37:41],b'IDAT')
            rows=zlib.decompress(data[41:41+length])
            stride=4*size+1
            pixels={tuple(rows[y*stride+1+x*4:y*stride+5+x*4]) for y in range(size) for x in range(size)}
            self.assertIn((*update_badge.ARROWS,255),pixels)
            self.assertIn((*update_badge.DOT,255),pixels)
            self.assertIn((0,0,0,0),pixels)

class UpdateNoticeTests(unittest.TestCase):
    setUp=test_v04.TestUI.setUp
    tearDown=test_v04.TestUI.tearDown
    setUpFixture=test_v04.TestUI.setUpFixture
    tearDownFixture=test_v04.TestUI.tearDownFixture
    def setUpRelease(self):
        return manager_update.Release('v1.0.0-rc.10',manager_update.RELEASES+'/download/v1.0.0-rc.10/'+manager_update.ASSET,123,'a'*64)
    def wait(self):
        self.w.after(500,self.w.quit);self.w.mainloop();self.w.update()
    def test_automatic_notice_without_dialog_and_click(self):
        release=self.setUpRelease()
        self.assertFalse(self.app.update_button.winfo_ismapped())
        with patch.object(self.appmod.manager_update,'check',return_value=release) as check,patch.object(self.app,'update_ready'),patch.object(self.appmod.messagebox,'askyesno') as ask,patch.object(self.appmod.messagebox,'showerror') as error,patch.object(self.appmod.messagebox,'showinfo') as info:
            self.app.auto_update_check();self.wait()
            check.assert_called_once();ask.assert_not_called();error.assert_not_called();info.assert_not_called()
        self.assertEqual(self.app.update_release,release)
        self.assertTrue(self.app.update_button.winfo_ismapped())
        self.assertTrue(self.app.update_button.cget('image'))
        self.assertIn(release.tag,self.app.update_button.tooltip)
        with patch.object(self.app,'offer_manager_update') as offer:
            self.app.update_button.invoke();offer.assert_called_once_with(release,self.w)
        with patch.object(self.app,'update_ready'),patch.object(self.appmod.messagebox,'askyesno',return_value=False):
            self.app.update_button.invoke()
        self.assertTrue(self.app.update_button.winfo_ismapped())
        with patch.object(self.appmod.manager_update,'check',return_value=None),patch.object(self.app,'update_ready'):
            self.app.auto_update_check();self.wait()
        self.assertFalse(self.app.update_button.winfo_ismapped())
    def test_preference_and_certificate_error(self):
        self.s.cfg['auto_update_check']=False
        with patch.object(self.appmod.manager_update,'check') as check:
            self.app.auto_update_check();check.assert_not_called()
        self.s.cfg['auto_update_check']=True
        with patch.object(self.appmod.manager_update,'check',side_effect=secure_http.CertificateValidationError('Certificate expired')),patch.object(self.app,'update_ready'),patch.object(self.appmod.messagebox,'askyesno',return_value=True) as ask,patch.object(self.appmod.messagebox,'showerror') as error,patch.object(self.appmod.webbrowser,'open') as browser:
            self.app.auto_update_check();self.wait()
            ask.assert_not_called();error.assert_not_called();browser.assert_not_called()
            self.assertFalse(self.app.update_button.winfo_ismapped())
            self.app.check_manager_update();self.wait()
            ask.assert_called_once();browser.assert_called_once_with(manager_update.RELEASES)
