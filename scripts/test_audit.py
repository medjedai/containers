import io, tarfile, tempfile, hashlib, json, unittest
from pathlib import Path
from layers import audit, inspect_stream

class Tests(unittest.TestCase):
    def test_deleted(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            def blob(data):
                h = hashlib.sha256(data).hexdigest()
                (root / h).write_bytes(data)
                return {'digest':'sha256:'+h}
            def layer(name, data):
                s = io.BytesIO()
                with tarfile.open(fileobj=s, mode='w:gz') as t:
                    entry = tarfile.TarInfo(name)
                    entry.size = len(data)
                    t.addfile(entry, io.BytesIO(data))
                return blob(s.getvalue())
            for value in [b'normal', b'-----BEGIN '+b'PRIVATE KEY-----\n'+b'A'*48]:
                doc = {'layers':[layer('file',value),layer('.wh.file',b'')], 'config':blob(b'{"rootfs":{"diff_ids":[1,2]}}')}
                raw = json.dumps(doc).encode()
                (root/'manifest.json').write_bytes(raw)
                expected = 'sha256:'+hashlib.sha256(raw).hexdigest()
                with self.assertRaisesRegex(ValueError, 'manifest digest'):
                    audit(root, 'sha256:'+'0'*64)
                if value==b'normal':
                    audit(root, expected)
                else:
                    with self.assertRaisesRegex(ValueError,'credential marker'):
                        audit(root,expected)

    def test_base_identity(self):
        import gzip
        from layers import matches_base
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'layer'
            expected = 'sha256:'+hashlib.sha256(b'base').hexdigest()
            path.write_bytes(gzip.compress(b'base'))
            self.assertTrue(matches_base(path, expected))
            path.write_bytes(gzip.compress(b'changed'))
            self.assertFalse(matches_base(path, expected))

    def test_header_literal(self):
        inspect_stream(io.BytesIO(b'-----BEGIN '+b'PRIVATE KEY-----'+bytes(1)))

    def test_split(self):
        with self.assertRaises(ValueError):
            inspect_stream(io.BytesIO(b' '*(1024*1024-6)+b'-----BEGIN '+b'PRIVATE KEY-----\n'+b'A'*48))

if __name__ == '__main__':
    unittest.main()
