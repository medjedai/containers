#!/usr/bin/env bash
set -euo pipefail
name=$1
case "$name" in edge-dev-ubuntu|edge-dev-python|edge-dev-ubuntu-cuda) ;; *) exit 2 ;; esac
work=$(mktemp -d)
trap 'rm -r -- "$work"' EXIT
if [[ $2 == local ]]; then
  skopeo copy "docker-daemon:$name:build" "dir:$work/image"
  digest="sha256:$(sha256sum "$work/image/manifest.json" | cut -d' ' -f1)"
  source="docker:$name:build"
else
  ref=$(grep -E "^ghcr[.]io/medjedai/$name@sha256:[0-9a-f]{64}$" ghcr.lock)
  [[ $(wc -l <<< "$ref") == 1 ]]
  digest=$(cut -d@ -f2 <<< "$ref")
  skopeo copy --preserve-digests --retry-times 3 "docker://$ref" "dir:$work/image"
  source="registry:$ref"
fi
python3 scripts/layers.py "$work/image" "$digest"
mkdir -p reports
syft scan "$source" -o "spdx-json=reports/$name.spdx.json" --quiet
jq -e '.spdxVersion and (.packages|length > 0)' "reports/$name.spdx.json" >/dev/null
gitleaks dir reports --redact=100 --no-banner >/dev/null 2>&1 || { echo 'SBOM screening blocked'; exit 1; }
echo "$digest" > "reports/$name.digest"
