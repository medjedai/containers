#!/bin/sh
# Package mirror switcher for platform-reviewed dev containers.
#
# Default is OFFICIAL international sources (Ubuntu archive + PyPI).
# Run `edge-mirror-setup cn` inside a container in mainland China when needed.
#   edge-mirror-setup [global|cn]
#   EDGE_MIRROR_REGION=cn edge-mirror-setup
set -eu

REGION="${EDGE_MIRROR_REGION:-global}"
case "${1:-}" in
    cn|global) REGION="$1" ;;
    "") ;;
    *) echo "usage: $0 [global|cn]" >&2; exit 2 ;;
esac

CODENAME=$(. /etc/os-release 2>/dev/null && echo "${VERSION_CODENAME:-noble}")
[ -n "$CODENAME" ] || CODENAME=noble

if [ "$REGION" = "cn" ]; then
    APT_MAIN="https://mirrors.aliyun.com/ubuntu/"
    APT_SECURITY="https://mirrors.aliyun.com/ubuntu/"
    PIP_INDEX="https://mirrors.cloud.tencent.com/pypi/simple/"
    PIP_TRUSTED="mirrors.cloud.tencent.com"
else
    APT_MAIN="http://archive.ubuntu.com/ubuntu/"
    APT_SECURITY="http://security.ubuntu.com/ubuntu/"
    PIP_INDEX="https://pypi.org/simple"
    PIP_TRUSTED=""
fi

if [ -f /etc/apt/sources.list.d/ubuntu.sources ]; then
    cat > /etc/apt/sources.list.d/ubuntu.sources <<SRC
Types: deb
URIs: ${APT_MAIN}
Suites: ${CODENAME} ${CODENAME}-updates ${CODENAME}-backports
Components: main restricted universe multiverse
Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg

Types: deb
URIs: ${APT_SECURITY}
Suites: ${CODENAME}-security
Components: main restricted universe multiverse
Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg
SRC
elif [ -f /etc/apt/sources.list ]; then
    if [ "$REGION" = "cn" ]; then
        sed -i -E 's#https?://(archive|security)\.ubuntu\.com/ubuntu/?#https://mirrors.aliyun.com/ubuntu/#g' /etc/apt/sources.list
    else
        sed -i -E 's#https?://(mirrors\.aliyun\.com|mirrors\.cloud\.tencent\.com)/ubuntu/?#http://archive.ubuntu.com/ubuntu/#g' /etc/apt/sources.list
    fi
fi

{
    echo '[global]'
    echo "index-url = ${PIP_INDEX}"
    if [ -n "$PIP_TRUSTED" ]; then
        echo "trusted-host = ${PIP_TRUSTED}"
    fi
    echo 'timeout = 60'
} > /etc/pip.conf

echo "edge-mirror-setup: region=${REGION} apt_main=${APT_MAIN} apt_security=${APT_SECURITY} pip_index=${PIP_INDEX}"
