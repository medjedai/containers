ARG BASE_IMAGE=edge-dev-ubuntu:build
FROM ${BASE_IMAGE}

ARG BUILD_MIRROR=global
ARG TORCH_VERSION=2.8.0
ARG TORCH_CUDA_VERSION=12.8
ARG CUDA_NVCC_PKG=cuda-nvcc-12-8=12.8.93-1
ARG CUDA_CUDART_DEV_PKG=cuda-cudart-dev-12-8=12.8.90-1
ARG CUDA_CCCL_PKG=cuda-cccl-12-8=12.8.90-1
ARG CUDA_KEYRING_URL=https://developer.download.nvidia.com/compute/cuda/repos/ubuntu2404/x86_64/cuda-keyring_1.1-1_all.deb
ARG CUDA_KEYRING_SHA256=d2a6b11c096396d868758b86dab1823b25e14d70333f1dfa74da5ddaf6a06dba
ARG CUDA_HOME_PATH=/usr/local/cuda-12.8

RUN set -eux; \
    if [ "${BUILD_MIRROR}" = "cn" ]; then edge-mirror-setup cn; else edge-mirror-setup global; fi; \
    curl -fsSL "${CUDA_KEYRING_URL}" -o /tmp/cuda-keyring.deb; \
    echo "${CUDA_KEYRING_SHA256}  /tmp/cuda-keyring.deb" | sha256sum -c -; \
    mkdir -p /tmp/cuda-keyring; \
    dpkg-deb -x /tmp/cuda-keyring.deb /tmp/cuda-keyring; \
    install -m 0644 /tmp/cuda-keyring/usr/share/keyrings/cuda-archive-keyring.gpg /usr/share/keyrings/cuda-archive-keyring.gpg; \
    install -m 0644 /tmp/cuda-keyring/etc/apt/preferences.d/cuda-repository-pin-600 /etc/apt/preferences.d/cuda-repository-pin-600; \
    printf '%s\n' 'deb [signed-by=/usr/share/keyrings/cuda-archive-keyring.gpg] https://developer.download.nvidia.com/compute/cuda/repos/ubuntu2404/x86_64/ /' > /etc/apt/sources.list.d/cuda.list; \
    rm -rf /tmp/cuda-keyring /tmp/cuda-keyring.deb; \
    apt-get update; \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        "${CUDA_NVCC_PKG}" "${CUDA_CUDART_DEV_PKG}" "${CUDA_CCCL_PKG}" \
        python3-dev ninja-build build-essential; \
    rm -rf /var/lib/apt/lists/*; \
    ln -sfn "${CUDA_HOME_PATH}" /usr/local/cuda

ENV CUDA_HOME=/usr/local/cuda \
    PATH=/usr/local/cuda/bin:${PATH} \
    LD_LIBRARY_PATH=/usr/local/cuda/lib64 \
    LIBRARY_PATH=/usr/local/cuda/lib64

# Pinned torch from PyPI (or mirror configured by edge-mirror-setup), then verify:
#  1. exact torch version, CUDA backend built in, torch CUDA == expected 12.8
#  2. nvcc release (major.minor) == torch.version.cuda
#  3. nvcc can compile a kernel using <torch/extension.h> for sm_86 (RTX 3060 native,
#     also forward-compatible within major 8); build needs no GPU
#  4. precompile Python bytecode for faster first `import torch`
# Finally restore runtime apt/pip sources to global defaults.
# PyPI torch wheels carry a local CUDA tag (e.g. 2.8.0+cu128), so compare the
# version prefix and separately assert torch.version.cuda / nvcc release.
ARG NUMPY_VERSION=2.1.2
RUN set -eux; \
    python3 -m pip install --break-system-packages --no-cache-dir "torch==${TORCH_VERSION}" "numpy==${NUMPY_VERSION}"; \
    python3 -m pip check; \
    python3 -c "import re, subprocess, torch; \
assert torch.__version__.split('+')[0] == '${TORCH_VERSION}', torch.__version__; \
assert torch.backends.cuda.is_built(), 'torch built without CUDA'; \
assert torch.version.cuda == '${TORCH_CUDA_VERSION}', torch.version.cuda; \
out = subprocess.check_output(['nvcc', '--version'], text=True); \
m = re.search(r'release ([0-9]+[.][0-9]+)', out); \
assert m and m.group(1) == torch.version.cuda, (out, torch.version.cuda); \
print('verified torch', torch.__version__, 'CUDA', torch.version.cuda, 'nvcc', m.group(1))"; \
    INC=$(python3 -c "import sysconfig; from torch.utils.cpp_extension import include_paths; print(' '.join('-I' + p for p in list(include_paths('cuda')) + [sysconfig.get_path('include')]))"); \
    printf '%s\n' \
        '#include <torch/extension.h>' \
        '__global__ void edge_probe_kernel(float* p) { *p = 1.0f; }' \
        'void edge_probe(torch::Tensor t) { edge_probe_kernel<<<1, 1>>>(t.data_ptr<float>()); }' \
        > /tmp/edge_probe.cu; \
    nvcc -std=c++17 -O1 -arch=sm_86 --expt-relaxed-constexpr -Xcompiler -fPIC $INC \
        -c /tmp/edge_probe.cu -o /tmp/edge_probe.o; \
    rm -f /tmp/edge_probe.cu /tmp/edge_probe.o; \
    python3 -m compileall -q -j 0 -x '(/tests?/|/testing/)' \
        "$(python3 -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])')" || true; \
    edge-mirror-setup global; \
    rm -rf /root/.cache /tmp/pip-*

COPY edge-gpu-check /usr/local/bin/edge-gpu-check
RUN chmod 0755 /usr/local/bin/edge-gpu-check && /usr/local/bin/edge-gpu-check --ports-only --strict-ports
