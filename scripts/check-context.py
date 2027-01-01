from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALLOW = {
    'dev-ssh': ['Dockerfile', 'edge-dev-entrypoint', 'edge-cpu-limits.sh', 'edge-mirror-setup.sh'],
    'dev-python': ['Dockerfile'],
    'dev-cuda': ['Dockerfile', 'edge-gpu-check'],
    'derivatives/jupyterlab': ['Dockerfile'],
    'derivatives/comfyui': ['Dockerfile'],
    'derivatives/vllm': ['Dockerfile'],
}


def check(base):
    for name, files in ALLOW.items():
        root = base / name
        rules = ['**', *('!' + f for f in files), '.env', '*.pem', '*.key', '*.db', '.ssh', '.git']
        if root.is_symlink() or {p.name for p in root.iterdir()} != {*files, '.dockerignore'}:
            raise ValueError(f'{name}: unexpected build context')
        if any(p.is_symlink() or not p.is_file() for p in root.iterdir()):
            raise ValueError(f'{name}: regular files only')
        if (root / '.dockerignore').read_text().splitlines() != rules:
            raise ValueError(f'{name}: ignore policy changed')


if __name__ == '__main__':
    check(ROOT)
