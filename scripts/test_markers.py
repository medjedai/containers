"""Regression tests for the credential marker rules.

Every negative sample below is a real excerpt from a third party package that
blocked a release. Every positive sample is a token shape we must still catch.
"""
import io
import unittest

from layers import inspect_stream


def flagged(data):
    try:
        inspect_stream(io.BytesIO(data))
    except ValueError:
        return True
    return False


class UpstreamSamples(unittest.TestCase):
    def test_unidata_place_name(self):
        # libunistring ships a list of place names in uppercase.
        self.assertFalse(flagged(b'AKIAISLANDISSHARITALICIYANNAJHAYINJIGSAWJOINEDJOINTS'))

    def test_base64_blob(self):
        # Minified javascript embeds a base64 encoded wasm module.
        self.assertFalse(flagged(b'CQALQZz1xwBBG0G49ccAEMwJAAtBACAKIAVB6NXEABC9CQALIBQgCiAFQejVx'))

    def test_base64_font_table(self):
        # Pillow stores the font metrics as base64.
        self.assertFalse(flagged(b'QAAAAAAAAATACgAAQAAAAAAAQAHAEwAAQAAAAAAAgAHAGQAAQAAAAAAAwAaAKIAAQAAAAAABAAHAM0AAQAAAAAABQA8AU8AAQAAAA'))

    def test_mangled_symbol(self):
        # The scipy highspy extension exposes C++ symbols.
        self.assertFalse(flagged(b'__Z17highs_setCallbackP5HighsNSt3__110__function6__funcIZ17highs_setCallbackP5HighsN'))

    def test_binary_upstream_test_key(self):
        # gnutls embeds its own self test keys in the shared library.
        key = (b'\x00\x00-----BEGIN PRIVATE KEY-----\n'
               b'MEcCAQAwBQYDK2VxBDsEOcUwM3PlIVddDpjHbTANVDGN82jtXJNMbq1oy5u5iJTe\n'
               b'dXGSbQ0e1N/7o1wIO+fKUR1G/Cb\n-----END PRIVATE KEY-----\n\x00')
        self.assertFalse(flagged(key))

    def test_text_pem_is_still_flagged(self):
        self.assertTrue(flagged(b'-----BEGIN PRIVATE KEY-----\n' + b'A' * 48))


class RealCredentials(unittest.TestCase):
    def test_aws_key(self):
        self.assertTrue(flagged(b'aws_access_key_id = AKIAIOSFODNN7EXAMPLE\n'))

    def test_github_token(self):
        self.assertTrue(flagged(b'token: ghp_' + b'a' * 36 + b'\n'))

    def test_github_fine_grained_token(self):
        self.assertTrue(flagged(b'token: github_pat_' + b'b' * 82 + b'\n'))

    def test_docker_token(self):
        self.assertTrue(flagged(b'password = dckr_pat_abcdefghijklmnopqrstuvwxyz12\n'))

    def test_tailscale_token(self):
        self.assertTrue(flagged(b'tskey-auth-abcdefghijklmnopqrstuvwxyz\n'))

    def test_private_key(self):
        self.assertTrue(flagged(b'-----BEGIN OPENSSH PRIVATE KEY-----\n' + b'B' * 64))


if __name__ == '__main__':
    unittest.main(verbosity=2)
