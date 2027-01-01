#!/usr/bin/env python3
"""Build release notes from git history.

`--tag` creates notes for an upcoming release, `--since <ref>` compares two
refs. The output is Markdown suitable for a GitHub release body.
"""

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.run(['git', *args], cwd=ROOT, text=True,
                          stdout=subprocess.PIPE, check=True).stdout.strip()


def commits(since):
    output = git('log', f'{since}..HEAD', '--pretty=format:%h\t%s')
    return [line for line in output.splitlines() if line]


def group(entries):
    groups = {'Added': [], 'Changed': [], 'Fixed': [], 'Other': []}
    for entry in entries:
        subject = entry.split('\t', 1)[-1]
        lowered = subject.lower()
        if lowered.startswith(('add', 'feat', 'new', 'introduce')):
            groups['Added'].append(subject)
        elif lowered.startswith(('fix', 'bug', 'patch', 'repair')):
            groups['Fixed'].append(subject)
        elif lowered.startswith(('update', 'change', 'bump', 'upgrade', 'refactor', 'docs')):
            groups['Changed'].append(subject)
        else:
            groups['Other'].append(subject)
    return groups


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--since', default=None, help='compare against this ref')
    parser.add_argument('--tag', default=None, help='release tag for the header')
    parser.add_argument('--output', default=None, help='write notes to this file')
    args = parser.parse_args()

    since = args.since
    if since is None:
        tags = git('tag', '--sort=-creatordate').splitlines()
        since = tags[0] if tags else git('rev-list', '--max-parents=0', 'HEAD')
    entries = commits(since)
    groups = group(entries)

    lines = []
    if args.tag:
        lines.append(f'## {args.tag}')
        lines.append('')
    lines.append(f'Changes since `{since}`.')
    lines.append('')
    if not entries:
        lines.append('No commits recorded yet.')
    for name, subjects in groups.items():
        if not subjects:
            continue
        lines.append(f'### {name}')
        lines.append('')
        for subject in subjects:
            lines.append(f'- {subject}')
        lines.append('')
    notes = '\n'.join(lines).rstrip() + '\n'
    if args.output:
        Path(args.output).write_text(notes)
    else:
        sys.stdout.write(notes)
    return 0


if __name__ == '__main__':
    sys.exit(main())
