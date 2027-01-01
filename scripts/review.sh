#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
identity=https://github.com/medjedai/containers/.github/workflows/audit.yml@refs/heads/main
mapfile -t refs < <(python3 -c 'import json;d=json.load(open("release.lock.json"));[print(f"ghcr.io/medjedai/{k}@{v}") for k,v in sorted(d["images"].items())]')
[[ ${#refs[@]} -gt 0 ]] || { echo 'release lock is empty'; exit 1; }
for ref in "${refs[@]}"; do
  [[ $ref =~ ^ghcr[.]io/medjedai/[a-z0-9-]+@sha256:[0-9a-f]{64}$ ]] || exit 2
  if [[ ${1:-} == sign ]]; then
    cosign sign --yes "$ref"
  fi
  cosign verify --certificate-identity "$identity" --certificate-oidc-issuer https://token.actions.githubusercontent.com "$ref" >/dev/null
  echo "Verified $ref"
done
