ARG BASE_IMAGE=edge-dev-ubuntu-cuda:build
FROM ${BASE_IMAGE}

# ComfyUI on top of the CUDA image. The upstream requirements leave torch
# unpinned, so a constraints file keeps the CUDA 12.8 / torch pair intact.
# The upstream tornado test fixture ships a private key, so the test directory
# never reaches the published layer.
ARG COMFYUI_REF=v0.50.0
ARG TORCH_VERSION=2.8.0
RUN set -eux; \
    printf 'torch==%s\ntorchvision==0.23.0\ntorchaudio==%s\n' "${TORCH_VERSION}" "${TORCH_VERSION}" > /tmp/constraints.txt; \
    git clone --depth 1 --branch "${COMFYUI_REF}" https://github.com/Comfy-Org/ComfyUI.git /opt/comfyui; \
    rm -rf /opt/comfyui/.git; \
    cd /opt/comfyui; \
    python3 -m pip install --break-system-packages --no-cache-dir -r requirements.txt -c /tmp/constraints.txt; \
    python3 -m pip check; \
    rm -f /tmp/constraints.txt; \
    python3 -c "import torch; assert torch.__version__.split('+')[0] == '${TORCH_VERSION}', torch.__version__"; \
    find /usr/lib/python3 -type d -path '*/tornado/test' -prune -exec rm -rf {} +; \
    rm -rf /root/.cache /tmp/pip-*

WORKDIR /opt/comfyui
EXPOSE 8188

ENTRYPOINT ["python3", "main.py", "--listen", "0.0.0.0", "--port", "8188"]
