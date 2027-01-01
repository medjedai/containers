#!/usr/bin/env python3
"""Build, verify and publish the image set described by configs/images.json."""

import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import versions  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PLATFORM = 'linux/amd64'


def run(command, check=True, capture=False):
    result = subprocess.run(command, cwd=ROOT, text=True,
                            stdout=subprocess.PIPE if capture else None,
                            stderr=subprocess.STDOUT if capture else None)
    if check and result.returncode != 0:
        raise SystemExit(f'command failed: {" ".join(command)}')
    return result.stdout if capture else ''


def build(config, entry, revision):
    args = ['docker', 'build', '--platform', PLATFORM, '--load', '--provenance=false',
            '--label', 'org.opencontainers.image.source=https://github.com/medjedai/containers',
            '--label', f'org.opencontainers.image.revision={revision}']
    for key, value in entry.get('build_args', {}).items():
        args += ['--build-arg', f'{key}={value}']
    args += ['--build-arg', f'BASE_IMAGE={versions.base_ref(entry, config)}',
             '-t', f'{entry["id"]}:build', entry['context']]
    print(f'[build] {entry["id"]}')
    run(args)


def verify(entry):
    commands = entry.get('verify', [])
    if not commands:
        return
    entrypoint = entry.get('verify_entrypoint', 'sh')
    print(f'[verify] {entry["id"]}')
    for command in commands:
        run(['docker', 'run', '--rm', '--network', 'none', '--entrypoint', entrypoint,
             f'{entry["id"]}:build', '-c', command] if entrypoint == 'python' else
            ['docker', 'run', '--rm', '--network', 'none', '--entrypoint', 'sh',
             f'{entry["id"]}:build', '-ec', command])


def do_build(config=None):
    config = config or versions.load()
    revision = os.environ.get('GITHUB_SHA', 'local')
    for entry in versions.plan(config):
        build(config, entry, revision)
        verify(entry)
    print(f'[build] {len(versions.plan(config))} images ready')


def publish_tag():
    sha = os.environ.get('GITHUB_SHA', '')
    run_id = os.environ.get('GITHUB_RUN_ID', '')
    attempt = os.environ.get('GITHUB_RUN_ATTEMPT', '')
    if not (len(sha) == 40 and all(c in '0123456789abcdef' for c in sha)):
        raise SystemExit('GITHUB_SHA must be a full commit sha')
    if not run_id.isdigit() or not attempt.isdigit():
        raise SystemExit('GITHUB_RUN_ID and GITHUB_RUN_ATTEMPT are required')
    return f'sha-{sha[:12]}-{run_id}-{attempt}'


def publish(config=None):
    config = config or versions.load()
    tag = publish_tag()
    registries = config.get('registries') or ['ghcr.io/medjedai']
    digests = {}
    summary = os.environ.get('GITHUB_STEP_SUMMARY')
    lines = []
    for entry in versions.plan(config):
        image = entry['id']
        for registry in registries:
            ref = f'{registry}/{image}:{tag}'
            run(['docker', 'tag', f'{image}:build', ref])
            run(['docker', 'push', ref])
            digest = run(['docker', 'buildx', 'imagetools', 'inspect', ref],
                         capture=True)
            digest = next((line.split()[1] for line in digest.splitlines()
                           if line.startswith('Digest:')), '')
            if len(digest) != 71 or not digest.startswith('sha256:'):
                raise SystemExit(f'{ref}: cannot read digest')
            run(['docker', 'pull', f'{registry}/{image}@{digest}'])
            local = run(['docker', 'image', 'inspect', '--format', '{{.Id}}',
                         f'{registry}/{image}@{digest}'], capture=True).strip()
            candidate = run(['docker', 'image', 'inspect', '--format', '{{.Id}}',
                             f'{image}:build'], capture=True).strip()
            if local != candidate:
                raise SystemExit(f'{ref}: digest does not match the built image')
            digests[image] = digest
            lines.append(f'| {ref} | `{digest}` |')
            print(f'[publish] {ref} {digest}')
    lock = {
        'tag': tag,
        'platform': PLATFORM,
        'registries': registries,
        'images': digests,
    }
    (ROOT / 'release.lock.json').write_text(json.dumps(lock, indent=2) + '\n')
    if summary:
        with open(summary, 'a') as handle:
            handle.write('## Published images\n\n| Reference | Digest |\n| --- | --- |\n')
            handle.write('\n'.join(lines) + '\n')
    print(f'[publish] wrote release.lock.json for tag {tag}')


def main(argv):
    if len(argv) < 2 or argv[1] not in ('build', 'publish'):
        print('usage: images.py {build|publish}', file=sys.stderr)
        return 2
    if argv[1] == 'build':
        do_build()
    else:
        publish()
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
