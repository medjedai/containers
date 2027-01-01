#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
image=${1:-edge-dev-ubuntu-cuda}
digest=$(python3 -c 'import json,sys;print(json.load(open("release.lock.json"))["images"][sys.argv[1]])' "$image")
ref="ghcr.io/medjedai/$image@$digest"
echo "[gpu] pulling $ref"
docker pull --platform linux/amd64 "$ref"
echo "[gpu] driver and port check"
docker run --rm --gpus all --entrypoint /usr/local/bin/edge-gpu-check "$ref" --strict-ports
echo "[gpu] torch matmul on the device"
docker run --rm --gpus all --entrypoint python3 "$ref" -c 'import torch; assert torch.cuda.is_available(); a = torch.randn(512, 512, device="cuda"); b = a @ a; torch.cuda.synchronize(); print("matmul ok", float(b[0, 0]), torch.cuda.get_device_name(0))'
echo "[gpu] all checks passed"
