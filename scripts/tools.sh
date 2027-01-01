#!/usr/bin/env bash
set -euo pipefail
bin=$(mktemp -d)
echo "$bin" >> "$GITHUB_PATH"
cd "$bin"
fetch() {
  curl -fsSL --retry 3 "https://github.com/$1" -o "$2"
  echo "$3  $2" | sha256sum -c -
}
if [[ $1 == sign ]]; then
  fetch sigstore/cosign/releases/download/v3.1.7/cosign-linux-amd64 cosign 51c91de4d1a42872db0067b48518175e8cb08f6c1d53c21bdc8cb1c552f53afe
  chmod +x cosign
else
  fetch anchore/syft/releases/download/v1.58.0/syft_1.58.0_linux_amd64.tar.gz syft.tar.gz 8bf6b1b9f1cd0b9eaca595f8f4b45f5d2815850a5b0f78d31fac0023772d24e8
  tar -xzf syft.tar.gz syft
  fetch gitleaks/gitleaks/releases/download/v8.30.1/gitleaks_8.30.1_linux_x64.tar.gz leaks.tar.gz 551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb
  tar -xzf leaks.tar.gz gitleaks
fi
