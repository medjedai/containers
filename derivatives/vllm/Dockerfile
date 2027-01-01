ARG BASE_IMAGE=edge-dev-ubuntu-cuda:build
FROM ${BASE_IMAGE}

# OpenAI compatible inference server. vllm 0.10.2 pins torch 2.8.0, which
# matches the CUDA image, so the CUDA build stays usable. The upstream tornado
# test fixture ships a private key, so the test directory never reaches the
# published layer.
ARG VLLM_VERSION=0.10.2
RUN set -eux; \
    python3 -m pip install --break-system-packages --no-cache-dir "vllm==${VLLM_VERSION}"; \
    python3 -m pip check; \
    python3 -c "import torch, vllm; assert torch.__version__.split('+')[0] == '2.8.0', torch.__version__; print(vllm.__version__)"; \
    find /usr/lib/python3 -type d -path '*/tornado/test' -prune -exec rm -rf {} +; \
    rm -rf /root/.cache /tmp/pip-*

EXPOSE 8000

ENTRYPOINT ["python3", "-m", "vllm.entrypoints.openai.api_server", "--host", "0.0.0.0", "--port", "8000"]
