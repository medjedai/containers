# Medjed AI · Development containers

[![Build](https://github.com/medjedai/containers/actions/workflows/images.yml/badge.svg)](https://github.com/medjedai/containers/actions/workflows/images.yml) [![Audit](https://github.com/medjedai/containers/actions/workflows/audit.yml/badge.svg)](https://github.com/medjedai/containers/actions/workflows/audit.yml)

Ubuntu development environments for **Linux AMD64**. Choose a shell, a Python workspace, a CUDA toolchain or a ready-made application image. Every image extends the same Ubuntu base, so Docker reuses its cached layers.

[Quick start](#quick-start) · [Images](#images) · [Security](SECURITY.md) · [Maintainer guide](CONTRIBUTING.md)

## Images

<!-- images:start -->

| Image | Contents | Versions |
| --- | --- | --- |
| `edge-dev-ubuntu` | 通用远程开发底座，含 OpenSSH、Tailscale 与 /scratch 缓存策略。 | ubuntu 24.04 |
| `edge-dev-python` | 在 Ubuntu 底座上提供 Python 3.12 虚拟环境与 NumPy。 | python 3.12 · numpy 2.1.2 |
| `edge-dev-ubuntu-cuda` | 在 Ubuntu 底座上提供 CUDA 12.8、PyTorch 2.8.0 与 nvcc 编译工具链。 | cuda 12.8 · torch 2.8.0 · numpy 2.1.2 |
| `edge-jupyterlab` | 基于 Python 镜像的在线 Notebook，缓存写入 /scratch。 | jupyterlab 4.7.0 · python 3.12 |
| `edge-comfyui` | 基于 CUDA 镜像的 ComfyUI 绘图工作流，torch 版本锁定不覆盖。 | comfyui v0.50.0 · torch 2.8.0 · cuda 12.8 |
| `edge-vllm` | 基于 CUDA 镜像的大模型推理服务，依赖 torch 2.8.0。 | vllm 0.10.2 · torch 2.8.0 · cuda 12.8 |
| `edge-dev-ubuntu-cuda-126` | CUDA 12.6 与 PyTorch 2.7.1 组合，覆盖旧驱动机器。 | cuda 12.6 · torch 2.7.1 · numpy 2.1.2 |

<!-- images:end -->

## Quick start

With Docker and GHCR read access, run a Python check from a fresh checkout. For private packages, sign in with `docker login ghcr.io` first.

~~~sh
git clone https://github.com/medjedai/containers.git
cd containers
image=$(python3 -c 'import json;print(json.load(open("release.lock.json"))["images"]["edge-dev-python"])')
ref="ghcr.io/medjedai/edge-dev-python@$image"
docker pull --platform linux/amd64 "$ref"
docker run --rm --platform linux/amd64 --entrypoint python "$ref" -c 'import numpy; print(numpy.__version__)'
~~~

The default entrypoint starts SSH for the Medjed agent, which supplies the user's public key after startup. For an interactive local shell, override it with `docker run --rm -it --platform linux/amd64 --entrypoint bash "$ref"`.

### Check a GPU

On a Linux AMD64 host with an NVIDIA GPU and Docker GPU support, run this from the repository root. It allocates a CUDA tensor and reads the result back to the CPU.

~~~sh
image=$(python3 -c 'import json;print(json.load(open("release.lock.json"))["images"]["edge-dev-ubuntu-cuda"])')
ref="ghcr.io/medjedai/edge-dev-ubuntu-cuda@$image"
docker run --rm --gpus all --entrypoint python3 "$ref" -c 'import torch; print(torch.ones(4, device="cuda").sum().item())'
~~~

Expect `4.0`. The standard build checks PyTorch and CUDA versions without exercising a physical GPU.

### Run an application image

The derivative images ship their own entrypoint and expose a single port. Start them detached and map the port to the host.

~~~sh
image=$(python3 -c 'import json;print(json.load(open("release.lock.json"))["images"]["edge-jupyterlab"])')
ref="ghcr.io/medjedai/edge-jupyterlab@$image"
docker run --rm -d -p 8888:8888 "$ref"
~~~

| Image | Port | Purpose |
| --- | --- | --- |
| `edge-jupyterlab` | 8888 | Notebook server |
| `edge-comfyui` | 8188 | ComfyUI workflow UI |
| `edge-vllm` | 8000 | OpenAI compatible inference API |

## Pinned digests

<!-- digests:start -->

| Image | Tag | Digest |
| --- | --- | --- |
| `edge-dev-python` | `sha-404e5446391b-53119853522-1` | `sha256:d981a53905a3076ec31cee9323aaca450c253bcb97ea2c3f0bce7ad256ec9d73` |
| `edge-dev-ubuntu` | `sha-404e5446391b-53119853522-1` | `sha256:ca0b459f39c66c1f6ce61343e02f4ba616e69cad799b46b92212615bbe3f9aab` |
| `edge-dev-ubuntu-cuda` | `sha-404e5446391b-53119853522-1` | `sha256:7ee03929cf2d456e553fb198154531bed51d001d1efcad84bb81b13fb88ac028` |

<!-- digests:end -->

## Verify a release

With Cosign installed, run `bash scripts/review.sh verify` from the repository root to check every locked digest. Download the matching SPDX inventories from the successful [audit run](https://github.com/medjedai/containers/actions/workflows/audit.yml) within 30 days. Each artifact carries a digest file that must match [release.lock.json](release.lock.json).
