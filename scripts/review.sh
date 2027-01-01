#!/usr/bin/env bash
set -euo pipefail
identity=https://github.com/medjedai/containers/.github/workflows/audit.yml@refs/heads/main
[[ $(awk 'END{print NR}' ghcr.lock) == 3 ]]
for image in edge-dev-ubuntu edge-dev-python edge-dev-ubuntu-cuda; do
  ref=$(grep -E "^ghcr[.]io/medjedai/$image@sha256:[a-f0-9]{64}$" ghcr.lock)
  [[ $ref != *$'\n'* ]]
  if [[ $1 == sign ]]; then
    cosign sign --yes "$ref"
  fi
  cosign verify --certificate-identity "$identity" --certificate-oidc-issuer https://token.actions.githubusercontent.com "$ref" >/dev/null
  echo "Verified $ref"
done
