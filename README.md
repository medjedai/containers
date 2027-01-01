# containers
Linux amd64 development images include edge-dev-ubuntu, edge-dev-python and edge-dev-ubuntu-cuda.

Run images.yml with build for local runner tests and SPDX reports or ghcr for candidates. Review and update ghcr.lock with the exact release digests. Run audit.yml on main and download the sbom-* artifacts within 30 days. Verify with Cosign installed and GHCR read access using bash scripts/review.sh verify. Run mirror.yml only for the locked release matching its destination tag.
