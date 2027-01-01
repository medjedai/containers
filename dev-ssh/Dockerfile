ARG BASE_IMAGE=ubuntu:24.04@sha256:541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09
FROM ${BASE_IMAGE}

# Do NOT run ssh-keygen -A here: host private keys must never be baked into
# image layers. edge-dev-entrypoint generates a fresh host keypair per
# container before starting sshd.
RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      openssh-server sudo ca-certificates curl git python3 python3-pip vim \
 && rm -rf /var/lib/apt/lists/* \
 && find /etc/ssh -maxdepth 1 -name 'ssh_host_*' -delete \
 && mkdir -p /run/sshd /root/.ssh \
 && chmod 700 /root/.ssh \
 && printf '%s\n' \
      'PermitRootLogin prohibit-password' \
      'PubkeyAuthentication yes' \
      'PasswordAuthentication no' \
      'KbdInteractiveAuthentication no' \
      'UsePAM no' \
      'AllowTcpForwarding no' \
      'AllowAgentForwarding no' \
      'X11Forwarding no' \
      'MaxAuthTries 3' \
      'LoginGraceTime 30' \
      'MaxStartups 10:30:60' \
      'ClientAliveInterval 300' \
      'ClientAliveCountMax 2' \
      'AllowUsers root' \
      'PrintMotd no' \
      'Subsystem sftp internal-sftp' \
      > /etc/ssh/sshd_config

# Individual P2P mode: the reviewed image must ship tailscale/tailscaled so
# the agent can join the container to the dedicated customer tailnet. The
# daemon is started by the agent (docker exec) only for P2P leases; non-P2P
# leases never receive /dev/net/tun or NET_ADMIN.
RUN curl -fsSL https://pkgs.tailscale.com/stable/ubuntu/noble.noarmor.gpg \
      -o /usr/share/keyrings/tailscale-archive-keyring.gpg \
 && echo "deb [signed-by=/usr/share/keyrings/tailscale-archive-keyring.gpg] https://pkgs.tailscale.com/stable/ubuntu noble main" \
      > /etc/apt/sources.list.d/tailscale.list \
 && apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends tailscale \
 && rm -rf /var/lib/apt/lists/* \
 && command -v tailscale && command -v tailscaled

# Keep large caches (pip, HuggingFace, uv, XDG) on the persistent per-lease
# /scratch volume instead of filling the container's writable overlay layer.
# The edge-agent mounts the volume with volume-nocopy; edge-dev-entrypoint
# creates these directories at container start.
ENV XDG_CACHE_HOME=/scratch/.cache \
    PIP_CACHE_DIR=/scratch/.cache/pip \
    HF_HOME=/scratch/.cache/huggingface \
    UV_CACHE_DIR=/scratch/.cache/uv \
    PIP_DISABLE_PIP_VERSION_CHECK=1

COPY edge-dev-entrypoint /usr/local/bin/edge-dev-entrypoint
COPY edge-mirror-setup.sh /usr/local/bin/edge-mirror-setup
COPY edge-cpu-limits.sh /etc/profile.d/zz-edge-cpu-limits.sh
RUN chmod 0755 /usr/local/bin/edge-dev-entrypoint /usr/local/bin/edge-mirror-setup \
 && chmod 0644 /etc/profile.d/zz-edge-cpu-limits.sh


# sshd runs as root inside the container; the host overlay publish and the
# customer public key (injected into /root/.ssh/authorized_keys by the agent)
# are the only access path. No password is configured.
ENTRYPOINT ["/usr/local/bin/edge-dev-entrypoint"]
