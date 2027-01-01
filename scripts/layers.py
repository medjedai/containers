"""Check each manifest layer independently. Never extract paths or log matched data.

The marker rules aim at credentials that were introduced by the build. Third
party packages regularly contain base64 blobs, symbol tables and upstream test
keys that look like a credential to a naive pattern, so a match needs a
confident shape:

  * a PEM private key block only counts in a text file, because compiled
    libraries embed upstream self test keys,
  * a token needs to stand on its own, so surrounding identifier characters
    disqualify it,
  * a GitHub token has a fixed length and no underscore in its body.
"""
import hashlib
import gzip
import json
import re
import sys
import tarfile
from pathlib import Path

PEM = re.compile(rb'-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----\s*(?:Proc-Type:|[A-Za-z0-9+/]{24})')
# A token must stand on its own and sit in a printable context. A character
# from the class below in front of it means the match is part of a larger
# binary blob or of a mangled symbol, not a credential.
NOT_A_DELIMITER = rb'[A-Za-z0-9_\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\xff]'
TOKEN = re.compile(
    rb'(?<!' + NOT_A_DELIMITER + rb')dckr_pat_[A-Za-z0-9_-]{16,}(?![A-Za-z0-9_-])'
    rb'|(?<!' + NOT_A_DELIMITER + rb')gh[pousr]_[A-Za-z0-9]{36}(?![A-Za-z0-9_])'
    rb'|(?<!' + NOT_A_DELIMITER + rb')github_pat_[A-Za-z0-9_]{82}(?![A-Za-z0-9_])'
    rb'|(?<!' + NOT_A_DELIMITER + rb')AKIA[0-9A-Z]{16}(?![A-Za-z0-9])'
    rb'|(?<!' + NOT_A_DELIMITER + rb')tskey-(?:auth|api)-[A-Za-z0-9_-]{20,}(?![A-Za-z0-9_-])'
)
PATHS = re.compile(r'(^|/)(?:\.env(?:\..*)?|\.git/config|\.docker/config\.json|\.aws/credentials|\.ssh/(?:id_[^/]+|authorized_keys)|etc/ssh/ssh_host_\w+_key|\.kube/config|\.netrc|\.npmrc|\.pypirc)$')


def classify(data):
    if data.startswith(b'-----BEGIN'):
        return 'PEM'
    if data.startswith(b'dckr_pat_'):
        return 'Docker'
    if data.startswith(b'github_pat_') or data.startswith(b'gh'):
        return 'GitHub'
    if data.startswith(b'AKIA'):
        return 'AWS'
    return 'Tailscale'


def inspect_stream(stream):
    """Return the credential kinds found in one file, or an empty set."""
    tail = b''
    kinds = set()
    binary = False
    while chunk := stream.read(1024 * 1024):
        binary |= bytes(1) in chunk
        block = tail + chunk
        for match in TOKEN.finditer(block):
            kinds.add(classify(match.group(0)))
        if not binary:
            for match in PEM.finditer(block):
                kinds.add('PEM')
        tail = block[-256:]
    if kinds:
        print('Rule', sorted(kinds), 'binary' if binary else 'text', flush=True)
        raise ValueError('credential marker')
    return kinds


def inspect_layer(stream, verified_base=False):
    count = flags = 0
    with tarfile.open(fileobj=stream, mode='r|*') as archive:
        for item in archive:
            if (PATHS.search(item.name) or TOKEN.search(item.name.encode(errors='replace'))
                    or PEM.search(item.name.encode(errors='replace'))):
                print('Restricted path', flush=True)
                flags += 1
            if item.isfile():
                try:
                    inspect_stream(archive.extractfile(item))
                except ValueError as exc:
                    if str(exc) != 'credential marker':
                        raise
                    identifier = hashlib.sha256(item.name.encode()).hexdigest()[:12]
                    if verified_base:
                        # The layer is byte identical to the pinned official
                        # Ubuntu base, so any marker in it is upstream content.
                        print('Pinned Ubuntu match', identifier, flush=True)
                        count += 1
                        continue
                    flags += 1
                    kind = next((key for key in ('usr/lib/', 'usr/bin/', 'usr/share/', 'etc/', 'opt/', 'usr/local/') if item.name.startswith(key)), 'other')
                    print('Area', kind, 'file identifier', hashlib.sha256(item.name.encode()).hexdigest()[:12], flush=True)
                count += 1
    return count, flags


def blob(root, desc):
    digest = desc['digest']
    if not re.fullmatch(r'sha256:[0-9a-f]{64}', digest):
        raise ValueError('digest format')
    path = root / digest[7:]
    with path.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != digest[7:]:
            raise ValueError('blob digest')
    return path


def matches_base(path, expected_diff):
    with path.open('rb') as stream:
        compressed = stream.read(2) == bytes([31, 139])
    with (gzip.open if compressed else open)(path, 'rb') as data:
        return 'sha256:' + hashlib.file_digest(data, 'sha256').hexdigest() == expected_diff


def audit(root, expected, base=None):
    manifest = (root / 'manifest.json').read_bytes()
    if expected and 'sha256:' + hashlib.sha256(manifest).hexdigest() != expected:
        raise ValueError('manifest digest')
    doc = json.loads(manifest)
    if not doc['layers'] or TOKEN.search(manifest) or PEM.search(manifest):
        raise ValueError('invalid manifest')
    config = blob(root, doc['config']).read_bytes()
    if TOKEN.search(config) or PEM.search(str(json.loads(config)).encode()):
        raise ValueError('config marker')
    if len(doc['layers']) != len(json.loads(config)['rootfs']['diff_ids']):
        raise ValueError('layer count')
    files = findings = 0
    for i, desc in enumerate(doc['layers']):
        print('Checking layer', i + 1, flush=True)
        path = blob(root, desc)
        verified = False
        if i == 0 and base:
            if not matches_base(path, base):
                raise ValueError('base mismatch')
            verified = True
            print('Verified uncompressed Ubuntu layer', base, flush=True)
        with path.open('rb') as stream:
            n, flags = inspect_layer(stream, verified)
            files += n
            findings += flags
    if findings:
        raise ValueError('credential marker')
    print('Checked', len(doc['layers']), 'layers and', files, 'regular files')


if __name__ == '__main__':
    try:
        audit(Path(sys.argv[1]), sys.argv[2], sys.argv[3])
    except Exception as error:
        sys.exit('Audit blocked: ' + (str(error) if type(error) is ValueError and str(error) in {'credential marker','restricted path','config marker','manifest digest','blob digest','base mismatch'} else type(error).__name__))
