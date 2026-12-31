"""Verified HTTPS for official update/download endpoints.

Windows frozen builds use native CryptoAPI chain validation via Truststore.
Source runs without that optional Windows dependency retain Python's verified
SSL context. No insecure fallback, certificate pin bypass or clock adjustment.
"""
import os
import ssl
import sys
import urllib.error
import urllib.request


class CertificateValidationError(ValueError):
    """A certificate could not be validated. Do not continue downloading."""


def tls_context():
    if os.name == 'nt':
        try:
            import truststore
        except ImportError as ex:
            if getattr(sys,'frozen',False):
                raise RuntimeError('Windows certificate support is missing from this build. Download the official replacement manually.') from ex
            ctx=ssl.create_default_context()
        else:
            ctx=truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    else:
        ctx=ssl.create_default_context()
    ctx.verify_mode=ssl.CERT_REQUIRED
    ctx.check_hostname=True
    ctx.minimum_version=ssl.TLSVersion.TLSv1_2
    return ctx


def open_verified(req, redirect_handler, timeout=25):
    """The caller validates the original URL and every redirect."""
    opener=urllib.request.build_opener(redirect_handler,urllib.request.HTTPSHandler(context=tls_context()))
    try:
        return opener.open(req,timeout=timeout)
    except (ssl.SSLCertVerificationError,urllib.error.URLError) as ex:
        reason=getattr(ex,'reason',ex)
        if not isinstance(reason,ssl.SSLCertVerificationError):raise
        raise CertificateValidationError(
            'HTTPS certificate verification failed. Check Windows date/time and time zone, synchronize the clock, and install Windows updates. '
            'If the error continues, use the official download page in your browser only if it validates the certificate. No unverified download will be installed.'
        ) from ex
