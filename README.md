# Medjed AI · Development containers

[![Build](https://github.com/medjedai/containers/actions/workflows/images.yml/badge.svg)](https://github.com/medjedai/containers/actions/workflows/images.yml) [![Audit](https://github.com/medjedai/containers/actions/workflows/audit.yml/badge.svg)](https://github.com/medjedai/containers/actions/workflows/audit.yml)

Ubuntu development environments for **Linux AMD64**. Choose a shell, a Python workspace or a CUDA toolchain. The Python and CUDA images each extend the same Ubuntu image, so Docker can reuse its cached layers.

[Quick start](#quick-start) · [Pinned digests](ghcr.lock) · [Security](SECURITY.md) · [Maintainer guide](CONTRIBUTING.md)

## Choose an image

| Workload | Image under `ghcr.io/medjedai` | Included |
| --- | --- | --- |
| Remote development | [edge-dev-ubuntu](dev-ssh/Dockerfile) | Ubuntu 24.04, OpenSSH, Tailscale |
| CPU data processing | [edge-dev-python](dev-python/Dockerfile) | Python 3.12, NumPy 2.1.2 in a virtual environment |
| GPU training and extension builds | [edge-dev-ubuntu-cuda](dev-cuda/Dockerfile) | PyTorch 2.8.0, CUDA 12.8, nvcc |

## Quick start

With Docker and GHCR read access, run a Python check from a fresh checkout. For private packages, sign in with `docker login ghcr.io` first.

~~~sh
git clone https://github.com/medjedai/containers.git
cd containers
image=$(grep -F 'ghcr.io/medjedai/edge-dev-python@' ghcr.lock)
docker pull --platform linux/amd64 "$image"
docker run --rm --platform linux/amd64 --entrypoint python "$image" -c 'import numpy; print(numpy.__version__)'
~~~

The default entrypoint starts SSH for the Medjed agent, which supplies the user’s public key after startup. For an interactive local shell, override it with `docker run --rm -it --platform linux/amd64 --entrypoint bash "$image"`.

### Check a GPU

On a Linux AMD64 host with an NVIDIA GPU and Docker GPU support, run this from the repository root. It allocates a CUDA tensor and reads the result back to the CPU.

~~~sh
gpu=$(grep -F 'ghcr.io/medjedai/edge-dev-ubuntu-cuda@' ghcr.lock)
docker run --rm --gpus all --entrypoint python3 "$gpu" -c 'import torch; print(torch.ones(4, device="cuda").sum().item())'
~~~

Expect `4.0`. The standard build checks PyTorch and CUDA versions without exercising a physical GPU.

## Verify a release

With Cosign installed, run `bash scripts/review.sh verify` from the repository root to check all three locked digests. Download the corresponding SPDX inventories from the successful [audit run](https://github.com/medjedai/containers/actions/workflows/audit.yml) within 30 days. Match each artifact’s digest file to [ghcr.lock](ghcr.lock).
