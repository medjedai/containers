#!/usr/bin/env python3
"""Single source of truth for image versions, build order and release metadata.

Every consumer (build, publish, audit, review, mirror, README) reads the same
`configs/images.json` file so a version bump never needs edits in several
places at once.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / 'configs' / 'images.json'
LOCK_PATH = ROOT / 'release.lock.json'
PLACEHOLDER = re.compile(r'\{\{([a-z0-9_]+)\}\}')


class ConfigError(ValueError):
    pass


def load(path=None):
    path = Path(path) if path else CONFIG_PATH
    try:
        config = json.loads(path.read_text())
    except FileNotFoundError:
        raise ConfigError(f'missing config: {path}')
    except json.JSONDecodeError as exc:
        raise ConfigError(f'invalid config {path}: {exc}')
    validate(config)
    return config


def resolved_entries(config):
    return entries(config)


def validate(config):
    if config.get('schema') != 1:
        raise ConfigError('unsupported schema')
    if not config.get('platform'):
        raise ConfigError('platform is required')
    base = config.get('base', {}).get('ubuntu', {})
    if not re.fullmatch(r'sha256:[0-9a-f]{64}', base.get('digest', '')):
        raise ConfigError('base.ubuntu.digest must be a pinned sha256 digest')
    entries = resolved_entries(config)
    ids = [entry['id'] for entry in entries]
    if len(ids) != len(set(ids)):
        raise ConfigError('duplicate image id')
    known = set(ids)
    for entry in entries:
        for field in ('id', 'context', 'title', 'summary'):
            if not entry.get(field):
                raise ConfigError(f'{entry.get("id", "?")}: missing {field}')
        parent = entry.get('parent')
        if parent is not None and parent not in known:
            raise ConfigError(f'{entry["id"]}: unknown parent {parent}')
        if entry.get('kind') == 'variant' and entry.get('of') not in known:
            raise ConfigError(f'{entry["id"]}: unknown variant base {entry.get("of")}')
        if parent and parent == entry['id']:
            raise ConfigError(f'{entry["id"]}: self parent')
    for entry in entries:
        seen = {entry['id']}
        cursor = entry.get('parent')
        while cursor:
            if cursor in seen:
                raise ConfigError(f'{entry["id"]}: parent cycle')
            seen.add(cursor)
            cursor = next(e.get('parent') for e in entries if e['id'] == cursor)
    for entry in entries:
        context = ROOT / entry['context']
        if not context.is_dir():
            raise ConfigError(f'{entry["id"]}: missing context {entry["context"]}')
        if not (context / 'Dockerfile').is_file():
            raise ConfigError(f'{entry["id"]}: context has no Dockerfile')
        render(entry.get('title', ''), entry.get('versions', {}))
        render(entry.get('summary', ''), entry.get('versions', {}))
        for command in entry.get('verify', []):
            render(command, entry.get('versions', {}))


def render(text, versions):
    """Replace {{name}} placeholders with the pinned version values."""
    def replace(match):
        key = match.group(1)
        if key not in versions:
            raise ConfigError(f'unknown version placeholder {{{{{key}}}}}')
        return str(versions[key])

    return PLACEHOLDER.sub(replace, text)


def entries(config):
    """All buildable entries, variants included, in declared order.

    A variant reuses the build context of the image it derives from, so only
    the version pins and build arguments differ between them.
    """
    by_id = {entry['id']: entry for entry in config['images']}
    resolved = []
    for entry in config['images']:
        resolved.append(dict(entry))
    for variant in config.get('variants', []):
        base = by_id[variant['of']]
        merged = dict(base)
        merged.update(variant)
        merged['context'] = variant.get('context', base['context'])
        merged.setdefault('verify_entrypoint', base.get('verify_entrypoint', 'sh'))
        resolved.append(merged)
    return resolved


def plan(config=None):
    """Topologically ordered build plan.

    Parents always come before their children so a single sequential build can
    reuse the parent as a local build argument.
    """
    config = config or load()
    all_entries = entries(config)
    by_id = {entry['id']: entry for entry in all_entries}
    ordered, visiting, done = [], set(), set()

    def visit(entry_id):
        if entry_id in done:
            return
        if entry_id in visiting:
            raise ConfigError(f'cycle detected at {entry_id}')
        visiting.add(entry_id)
        parent = by_id[entry_id].get('parent')
        if parent:
            visit(parent)
        visiting.discard(entry_id)
        done.add(entry_id)
        ordered.append(render_entry(by_id[entry_id]))

    for entry in all_entries:
        visit(entry['id'])
    return ordered


def render_entry(entry):
    """Copy of an entry with every version placeholder resolved."""
    resolved = dict(entry)
    version_map = entry.get('versions', {})
    resolved['title'] = render(entry.get('title', ''), version_map)
    resolved['summary'] = render(entry.get('summary', ''), version_map)
    resolved['verify'] = [render(command, version_map)
                          for command in entry.get('verify', [])]
    return resolved


def base_ref(entry, config=None):
    """Docker reference used as BASE_IMAGE build argument."""
    config = config or load()
    parent = entry.get('parent')
    if parent:
        return f'{parent}:build'
    ubuntu = config['base']['ubuntu']
    return f"ubuntu:{ubuntu['version']}@{ubuntu['digest']}"


def image_entry(entry_id, config=None):
    config = config or load()
    for entry in entries(config):
        if entry['id'] == entry_id:
            return entry
    raise ConfigError(f'unknown image {entry_id}')


def matrix(config=None):
    """GitHub Actions matrix payload built from the configuration."""
    config = config or load()
    include = []
    for entry in plan(config):
        include.append({
            'id': entry['id'],
            'context': entry['context'],
            'parent': entry.get('parent') or '',
            'kind': entry.get('kind', 'base'),
            'title': render(entry['title'], entry.get('versions', {})),
            'summary': render(entry['summary'], entry.get('versions', {})),
            'versions': entry.get('versions', {}),
            'build_args': entry.get('build_args', {}),
            'verify_entrypoint': entry.get('verify_entrypoint', 'sh'),
            'verify': [render(command, entry.get('versions', {}))
                       for command in entry.get('verify', [])],
        })
    return {'include': include}


def image_ids(config=None):
    return [entry['id'] for entry in entries(config or load())]


def locked_images(config=None):
    """Configured images that are present in the reviewed release lock."""
    lock = load_lock()
    if not lock:
        return []
    known = set(image_ids(config))
    return sorted(image for image in lock['images'] if image in known)


def load_lock(path=None):
    path = Path(path) if path else LOCK_PATH
    if not path.is_file():
        return None
    data = json.loads(path.read_text())
    if not data.get('tag') or not data.get('images'):
        raise ConfigError(f'invalid release lock: {path}')
    return data


def main(argv):
    if len(argv) < 2:
        print('usage: versions.py {plan|matrix|ids|lock}', file=sys.stderr)
        return 2
    command = argv[1]
    if command == 'plan':
        output = [{'id': entry['id'],
                   'context': entry['context'],
                   'parent': entry.get('parent') or '',
                   'base': base_ref(entry),
                   'kind': entry.get('kind', 'base'),
                   'versions': entry.get('versions', {}),
                   'build_args': entry.get('build_args', {}),
                   'verify_entrypoint': entry.get('verify_entrypoint', 'sh'),
                   'verify': [render(command, entry.get('versions', {}))
                              for command in entry.get('verify', [])]}
                  for entry in plan()]
    elif command == 'matrix':
        output = matrix()
    elif command == 'ids':
        output = image_ids()
    elif command == 'locked':
        output = locked_images()
    elif command == 'lock':
        output = load_lock()
        if output is None:
            print('no release lock yet', file=sys.stderr)
            return 1
    else:
        print(f'unknown command {command}', file=sys.stderr)
        return 2
    if command in ('ids', 'locked', 'lock'):
        print(json.dumps(output, separators=(',', ':'), ensure_ascii=False))
    else:
        print(json.dumps(output, indent=2, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
