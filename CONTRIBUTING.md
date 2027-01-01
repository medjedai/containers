# Maintainer guide

## Repository map

- `dev-ssh/` builds the shared Ubuntu 24.04 development base.
- `dev-python/` adds Python 3.12 and NumPy 2.1.2.
- `dev-cuda/` adds CUDA 12.8 and PyTorch 2.8.0.
- `images.sh` builds, tests and publishes all three Linux AMD64 images.
- `ghcr.lock` is the reviewed GHCR digest source of truth.
- `scripts/` checks build contexts, image layers, SBOMs and Cosign signatures.

## Make a change

Keep each Docker build context limited to its Dockerfile, required scripts and deliberate inputs. Update the matching `.dockerignore` and context allowlist when adding files. Pin third-party tools or packages where practical. Run `python3 scripts/check-context.py` and `python3 -B scripts/test_audit.py` before opening a pull request.

For package updates, check every dependent build argument and test. The CI suite checks SSH configuration, Python and CUDA package versions. Physical GPU execution requires a compatible NVIDIA runner and is not part of the standard workflow.

## Build and publish

1. Review the Dockerfile, context allowlist and ignore file together.
2. Open Actions → Medjed base images → Run workflow → `build`. Inspect the job and download its candidate SBOM artifact.
3. After review, run the same workflow with `ghcr`. It creates a unique run tag and prints the pushed digest. The workflow is restricted to `main`.
4. Update `ghcr.lock` with the exact digest for each reviewed release. Keep one image per line. In the same change, update the hardcoded Docker Hub destination tag in [mirror.yml](.github/workflows/mirror.yml) to the unique GHCR run tag. Reusing an old tag can overwrite a previous release.
5. Run Actions → Audit and sign locked images on `main`. Confirm all three audits and the review job succeeded. Archive/download the SPDX artifacts before their 30-day expiry.
6. Update the [README](README.md) image table and examples if behavior changed.
7. Run Mirror verified GHCR release to Docker Hub only after the lock file and signatures match. Docker Hub needs a `DOCKERHUB_TOKEN` with repository read/write scope.

The signatures record post-build review of the locked digest. They are not a build-provenance attestation. Layer screening is rule-based and cannot prove that an image contains no secrets.

## Troubleshooting

- A GHCR anonymous pull returning `401` means package visibility or organization package-creation policy still needs attention. Do not claim public availability until `docker pull` works without credentials.
- A Docker Hub insufficient-scopes error requires a replacement token with read and write permission. Update the repository Actions secret, then rerun the mirror workflow. Never put token values in issues, logs or commits.
- If an audit hits a known upstream marker, inspect only the redacted path identifier and layer classification. Keep the base-layer exception narrow. Never print matched credential text.
- If review fails, pause mirroring. Fix the candidate or restore the previous lock and matching mirror tag together.
