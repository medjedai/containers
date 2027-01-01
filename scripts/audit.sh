#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
name=$1
scope=${2:-pinned}
case "$name" in edge-dev-ubuntu|edge-dev-python|edge-dev-ubuntu-cuda|edge-jupyterlab|edge-comfyui|edge-vllm|edge-dev-ubuntu-cuda-126) ;; *) exit 2 ;; esac
work=$(mktemp -d)
trap 'rm -r -- "$work"' EXIT
if [[ $scope == local ]]; then
  skopeo copy "docker-daemon:$name:build" "dir:$work/image"
  digest="sha256:$(sha256sum "$work/image/manifest.json" | cut -d' ' -f1)"
  source="docker:$name:build"
else
  digest=$(python3 -c 'import json,sys;print(json.load(open("release.lock.json"))["images"][sys.argv[1]])' "$name")
  ref="ghcr.io/medjedai/$name@$digest"
  skopeo copy --preserve-digests --retry-times 3 "docker://$ref" "dir:$work/image"
  source="registry:$ref"
fi
base=docker.io/library/ubuntu@sha256:541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09
docker pull --platform linux/amd64 "$base"
diff=$(docker inspect --type image --format '{{json .RootFS.Layers}}' "$base" | jq -er 'if length == 1 then .[0] else error("base changed") end')
[[ $diff =~ ^sha256:[0-9a-f]{64}$ ]]
python3 scripts/layers.py "$work/image" "$digest" "$diff"
mkdir -p reports
syft scan "$source" -o "spdx-json=reports/$name.spdx.json" --quiet
jq -e '.spdxVersion and (.packages|length > 0)' "reports/$name.spdx.json" >/dev/null
gitleaks dir reports --redact=100 --no-banner >/dev/null 2>&1 || { echo 'SBOM screening blocked'; exit 1; }
echo "$digest" > "reports/$name.digest"
