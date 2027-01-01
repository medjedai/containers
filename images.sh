#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
images=(edge-dev-ubuntu edge-dev-python edge-dev-ubuntu-cuda)
case ${1:-build} in
  build)
    build=(docker build --platform linux/amd64 --load --provenance=false --label org.opencontainers.image.source=https://github.com/medjedai/containers --label "org.opencontainers.image.revision=${GITHUB_SHA:-local}")
    "${build[@]}" -t edge-dev-ubuntu:build dev-ssh
    for variant in python cuda; do
      image=edge-dev-python
      if [[ $variant == cuda ]]; then image=edge-dev-ubuntu-cuda; fi
      "${build[@]}" --build-arg BASE_IMAGE=edge-dev-ubuntu:build -t "$image:build" "dev-$variant"
    done
    for image in "${images[@]}"; do
      docker run --rm --network none --entrypoint sh "$image:build" -ec '
        test -z "$(find /etc/ssh -name "ssh_host_*")"
        test -x /usr/local/bin/edge-dev-entrypoint
        command -v tailscaled
        ssh-keygen -q -t ed25519 -N "" -f /etc/ssh/ssh_host_ed25519_key
        /usr/sbin/sshd -t'
    done
    docker run --rm --network none --entrypoint python edge-dev-python:build -c 'import numpy,sys; assert sys.version_info[:2]==(3,12) and numpy.__version__=="2.1.2"'
    docker run --rm --network none --entrypoint python3 edge-dev-ubuntu-cuda:build -c 'import torch; assert torch.version.cuda=="12.8" and torch.__version__.split("+")[0]=="2.8.0"'
    ;;
  publish)
    [[ $GITHUB_SHA =~ ^[a-f0-9]{40}$ && $GITHUB_RUN_ID =~ ^[0-9]+$ && $GITHUB_RUN_ATTEMPT =~ ^[0-9]+$ ]] || exit 2
    tag="sha-${GITHUB_SHA:0:12}-$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT"
    registries=(ghcr.io/medjedai)
    case $TARGET in
      both) registries+=(docker.io/medjedai) ;;
      ghcr) ;;
      *) exit 2 ;;
    esac
    for image in "${images[@]}"; do
      for registry in "${registries[@]}"; do
        ref="$registry/$image:$tag"
        docker tag "$image:build" "$ref"
        docker push "$ref"
        digest=$(docker buildx imagetools inspect "$ref" | awk '$1 == "Digest:" && !seen++ {print $2}')
        [[ $digest =~ ^sha256:[0-9a-f]{64}$ ]] || exit 1
        docker pull "$registry/$image@$digest"
        test "$(docker image inspect --format '{{.Id}}' "$registry/$image@$digest")" = "$(docker image inspect --format '{{.Id}}' "$image:build")"
        printf '%s  %s@%s\n' "$ref" "$registry/$image" "$digest" | tee -a "$GITHUB_STEP_SUMMARY"
      done
    done ;;
  *) exit 2 ;;
esac
