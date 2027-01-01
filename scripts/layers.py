"""Check each manifest layer independently. Never extract paths or log matched data."""
import hashlib
import json
import re
import sys
import tarfile
from pathlib import Path

MARKERS = re.compile(rb'-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----\s*(?:Proc-Type:|[A-Za-z0-9+/]{24})|dckr_pat_[a-zA-Z0-9_-]{16,}|gh[pousr]_[a-zA-Z0-9_]{30,}|github_pat_[a-zA-Z0-9_]{40,}|AKIA[0-9A-Z]{16}|tskey-(?:auth|api)-[a-zA-Z0-9_-]{20,}')
PATHS = re.compile(r'(^|/)(?:\.env(?:\..*)?|\.git/config|\.docker/config\.json|\.aws/credentials|\.ssh/(?:id_[^/]+|authorized_keys)|etc/ssh/ssh_host_\w+_key|\.kube/config|\.netrc|\.npmrc|\.pypirc)$')


def inspect_stream(stream):
    tail = b''
    kinds = set()
    binary = False
    while chunk := stream.read(1024 * 1024):
        binary |= bytes(1) in chunk
        block = tail + chunk
        for match in MARKERS.finditer(block):
            kinds.add({b'--': 'PEM', b'AK': 'AWS', b'gh': 'GitHub', b'gi': 'GitHub', b'dc': 'Docker', b'ts': 'Tailscale'}[match[0][:2]])
        tail = block[-256:]
    if kinds:
        print('Rule', sorted(kinds), 'binary' if binary else 'text', flush=True)
        raise ValueError('credential marker')


def inspect_layer(stream, allowed_base_paths=frozenset()):
    count = flags = 0
    with tarfile.open(fileobj=stream, mode='r|*') as archive:
        for item in archive:
            path = item.name.lstrip('./')
            if (PATHS.search(item.name) or MARKERS.search(item.name.encode(errors='replace'))) and path not in allowed_base_paths:
                print('Restricted path', flush=True)
                flags += 1
            if item.isfile():
                try:
                    inspect_stream(archive.extractfile(item))
                except ValueError as exc:
                    if str(exc) != 'credential marker':
                        raise
                    flags += 1
                    kind = next((key for key in ('usr/lib/', 'usr/bin/', 'usr/share/', 'etc/', 'opt/', 'usr/local/') if item.name.startswith(key)), 'other')
                    print('Area', kind, 'file identifier', hashlib.sha256(item.name.encode()).hexdigest()[:12], flush=True)
                count += 1
    return count, flags


def blob(root, desc):
    digest = desc['digest']
    if not re.fullmatch('sha256:[0-9a-f]{64}', digest):
        raise ValueError('digest format')
    path = root / digest[7:]
    with path.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != digest[7:]:
            raise ValueError('blob digest')
    return path


def audit(root, expected):
    manifest = (root / 'manifest.json').read_bytes()
    if expected and 'sha256:' + hashlib.sha256(manifest).hexdigest() != expected:
        raise ValueError('manifest digest')
    doc = json.loads(manifest)
    if not doc['layers'] or MARKERS.search(manifest):
        raise ValueError('invalid manifest')
    config = blob(root, doc['config']).read_bytes()
    if MARKERS.search(config) or MARKERS.search(str(json.loads(config)).encode()):
        raise ValueError('config marker')
    if len(doc['layers']) != len(json.loads(config)['rootfs']['diff_ids']):
        raise ValueError('layer count')
    files = findings = 0
    for i, desc in enumerate(doc['layers']):
        print('Checking layer', i + 1, flush=True)
        with blob(root, desc).open('rb') as stream:
            # Verified Ubuntu 24.04 digest includes distribution TLS roots
            # and AWS SDK protocol test vectors. Ignore only exact known paths
            # from that base layer. Any credentials under user, app, or config
            # paths remain fatal, and every later layer is checked without exemptions.
            n, flags = inspect_layer(stream)
            files += n
            findings += flags
    if findings:
        raise ValueError('credential marker')
    print('Checked', len(doc['layers']), 'layers and', files, 'regular files')


if __name__ == '__main__':
    try:
        audit(Path(sys.argv[1]), sys.argv[2])
    except Exception as error:
        sys.exit('Audit blocked: ' + (str(error) if type(error) is ValueError and str(error) in {'credential marker','restricted path','config marker','manifest digest','blob digest'} else type(error).__name__))
