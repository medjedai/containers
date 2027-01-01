ARG BASE_IMAGE=edge-dev-python:build
FROM ${BASE_IMAGE}

# Notebook server on top of the shared Python image. Caches and runtime files
# live on the persistent /scratch volume instead of the container overlay.
ARG JUPYTERLAB_VERSION=4.7.0
RUN /opt/venv/bin/python -m pip install --no-cache-dir "jupyterlab==${JUPYTERLAB_VERSION}" \
 && /opt/venv/bin/python -m pip check \
 && find /opt/venv -type d -path '*/tornado/test' -prune -exec rm -rf {} + \
 && rm -rf /root/.cache /tmp/pip-*

ENV JUPYTER_CONFIG_DIR=/scratch/.jupyter \
    JUPYTER_DATA_DIR=/scratch/.local/share/jupyter \
    JUPYTER_RUNTIME_DIR=/scratch/.local/share/jupyter/runtime \
    IPYTHONDIR=/scratch/.ipython

EXPOSE 8888

ENTRYPOINT ["/opt/venv/bin/jupyter", "lab", "--ip=0.0.0.0", "--port=8888", "--no-browser", "--allow-root"]
