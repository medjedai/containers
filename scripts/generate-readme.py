#!/usr/bin/env python3
"""Regenerate the image and digest tables inside README.md.

The markers below are the only part of README.md the generator touches, so
prose stays hand written while version data always comes from the config.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import versions  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / 'README.md'
IMAGES_START = '<!-- images:start -->'
IMAGES_END = '<!-- images:end -->'
DIGESTS_START = '<!-- digests:start -->'
DIGESTS_END = '<!-- digests:end -->'


def version_text(entry):
    versions_map = entry.get('versions', {})
    if not versions_map:
        return '—'
    return ' · '.join(f'{key} {value}' for key, value in versions_map.items())


def images_table(config):
    rows = ['| Image | Contents | Versions |',
            '| --- | --- | --- |']
    for entry in versions.entries(config):
        title = versions.render(entry['title'], entry.get('versions', {}))
        summary = versions.render(entry['summary'], entry.get('versions', {}))
        badge = 'variant' if entry.get('kind') == 'variant' else entry.get('kind', 'base')
        rows.append(f'| `{entry["id"]}` | {summary} | {version_text(entry)} |')
    return '\n'.join(rows)


def digests_table(config):
    lock = versions.load_lock()
    if not lock:
        return '_No reviewed release yet. Run the audit workflow to create `release.lock.json`._'
    rows = ['| Image | Tag | Digest |', '| --- | --- | --- |']
    for image, digest in sorted(lock['images'].items()):
        rows.append(f'| `{image}` | `{lock["tag"]}` | `{digest}` |')
    return '\n'.join(rows)


def replace_block(text, start_marker, end_marker, body):
    start = text.index(start_marker) + len(start_marker)
    end = text.index(end_marker)
    return text[:start] + '\n\n' + body + '\n\n' + text[end:]


def main():
    config = versions.load()
    text = README.read_text()
    text = replace_block(text, IMAGES_START, IMAGES_END, images_table(config))
    text = replace_block(text, DIGESTS_START, DIGESTS_END, digests_table(config))
    README.write_text(text)
    print(f'updated {README.relative_to(ROOT)}')


if __name__ == '__main__':
    main()
