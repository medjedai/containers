#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
case ${1:-build} in
  build) python3 scripts/images.py build ;;
  publish) python3 scripts/images.py publish ;;
  *) exit 2 ;;
esac
