ARG BASE_IMAGE=edge-dev-ubuntu:build
FROM ${BASE_IMAGE}

ARG NUMPY_VERSION=2.1.2
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends python3-venv python3-dev build-essential \
 && rm -rf /var/lib/apt/lists/* \
 && python3 -m venv /opt/venv \
 && /opt/venv/bin/python -m pip install --no-cache-dir "numpy==${NUMPY_VERSION}" \
 && /opt/venv/bin/python -m pip check \
 && printf '%s\n' 'export VIRTUAL_ENV=/opt/venv' 'export PATH=/opt/venv/bin:$PATH' > /etc/profile.d/edge-python.sh
ENV VIRTUAL_ENV=/opt/venv PATH=/opt/venv/bin:$PATH
