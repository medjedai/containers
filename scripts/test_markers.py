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
        word = b'AKIA' + b'ISLANDISSHARITALICIYANNAJHAYINJIGSAWJOINEDJOINTS'
        self.assertFalse(flagged(word))

    def test_base64_blob(self):
        # Minified javascript embeds a base64 encoded wasm module.
        blob = b'CQALQZz1xwBBG0G49ccAEMwJAAtBA' + b'CAKIA' + b'VB6NXEABC9CQALIBQgCiAFQejVx'
        self.assertFalse(flagged(blob))

    def test_base64_font_table(self):
        # Pillow stores the font metrics as base64.
        table = (b'QAAAAAAAAATACgAAQAAAAAAAQAHAEwAAQAAAAAAAgAHAGQAAQAAAAAAAwAa'
                 + b'AKIA' + b'AQAAAAAABAAHAM0AAQAAAAAABQA8AU8AAQAAAA')
        self.assertFalse(flagged(table))

    def test_binary_symbol_table(self):
        # A symbol table entry sits between NUL bytes, not in a value context.
        entry = b'\x00_Z18highs_' + b'mipPostsolveP5HighsRK13HighsSolution\x00'
        self.assertFalse(flagged(entry))

    def test_mangled_symbol(self):
        # The scipy highspy extension exposes C++ symbols.
        symbol = (b'__Z17highs_' + b'setCallbackP5HighsNSt3__110__function6__funcIZ17highs_setCallbackP5HighsN')
        self.assertFalse(flagged(symbol))

    def test_binary_upstream_test_key(self):
        # gnutls embeds its own self test keys in the shared library.
        key = (b'\x00\x00-----BEGIN ' + b'PRIVATE KEY-----\n'
               b'MEcCAQAwBQYDK2VxBDsEOcUwM3PlIVddDpjHbTANVDGN82jtXJNMbq1oy5u5iJTe\n'
               b'dXGSbQ0e1N/7o1wIO+fKUR1G/Cb\n-----END ' + b'PRIVATE KEY-----\n\x00')
        self.assertFalse(flagged(key))

    def test_text_pem_is_still_flagged(self):
        header = b'-----BEGIN ' + b'PRIVATE KEY-----'
        self.assertTrue(flagged(header + b'\n' + b'A' * 48))


class RealCredentials(unittest.TestCase):
    def test_aws_key(self):
        # Built from parts so the screening tool does not flag this file.
        key = b'AKIA' + b'IOSFODNN7EXAMPLE'
        self.assertTrue(flagged(b'aws_access_key_id = ' + key + b'\n'))

    def test_token_in_a_value_context(self):
        token = b'ghp_' + b'c' * 36
        self.assertTrue(flagged(b'{"token": "' + token + b'"}\n'))

    def test_github_token(self):
        token = b'ghp_' + b'a' * 36
        self.assertTrue(flagged(b'token: ' + token + b'\n'))

    def test_github_fine_grained_token(self):
        token = b'github_pat_' + b'b' * 82
        self.assertTrue(flagged(b'token: ' + token + b'\n'))

    def test_docker_token(self):
        token = b'dckr_pat_' + b'abcdefghijklmnopqrstuvwxyz12'
        self.assertTrue(flagged(b'password = ' + token + b'\n'))

    def test_tailscale_token(self):
        token = b'tskey-' + b'auth-abcdefghijklmnopqrstuvwxyz'
        self.assertTrue(flagged(token + b'\n'))

    def test_private_key(self):
        header = b'-----BEGIN ' + b'OPENSSH PRIVATE KEY-----'
        self.assertTrue(flagged(header + b'\n' + b'B' * 64))


if __name__ == '__main__':
    unittest.main(verbosity=2)
