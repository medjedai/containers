# Maintainer guide

## Repository map

- `configs/images.json` — single source of truth for versions, parents and build arguments.
- `dev-ssh/`, `dev-python/`, `dev-cuda/` — the shared Ubuntu base and its two toolchain layers.
- `derivatives/` — application images built on top of the base images.
- `scripts/versions.py` — reads the config and produces the build plan, the CI matrix and the rendered metadata.
- `scripts/images.py` — builds, verifies and publishes the images.
- `scripts/audit.sh`, `scripts/review.sh` — layer screening, SBOM export and Cosign verification.
- `scripts/generate-readme.py`, `scripts/generate-release-notes.py` — documentation generators.
- `release.lock.json` — the reviewed release: tag and digest per image.

## Change a version

Edit `configs/images.json` only. The build plan, the CI matrix, the README tables, the audit list and the mirror list all follow from it.

```sh
python3 scripts/versions.py plan     # ordered build plan with resolved build arguments
python3 scripts/versions.py matrix   # GitHub Actions matrix payload
python3 scripts/generate-readme.py   # refresh the README tables
python3 -B scripts/test_versions.py  # regression tests
```

For a new version combination add a `variants` entry instead of editing the base image. A variant inherits the build context of the image it derives from and only overrides versions and build arguments.

When a build context gains a file, update both the `.dockerignore` file and the allowlist in `scripts/check-context.py`. The context check fails the build otherwise.

## Build and publish

1. Run `images.yml` with the target `build`. The job builds every configured image in dependency order, runs the verification commands from the config and uploads the candidate SBOM artifact.
2. Inspect the artifact, then run `images.yml` with the target `ghcr`. The job pushes a unique tag, verifies each pushed digest against the built image and writes `release.lock.json`.
3. The publish job commits `release.lock.json` to `main`. Review that commit, because it is the release record.
4. Run `audit.yml`. Every image in the configuration is screened layer by layer and exported as SPDX. The final job signs the locked digests with Cosign and verifies the signatures.
5. Download the `sbom-*` artifacts before their 30-day expiry. Each artifact carries a digest file that must match `release.lock.json`.
6. Run `mirror.yml` to copy the locked release to Docker Hub. It verifies the signatures first and refuses to run without a matching lock file. Docker Hub needs a `DOCKERHUB_TOKEN` with repository read and write scope.
7. Run `release.yml` with the release tag to publish the notes generated from the commit history.

`docs.yml` fails when the committed README no longer matches the configuration. Run `python3 scripts/generate-readme.py` and commit the result.

## GPU verification

`gpu-test.yml` runs on a self-hosted runner with the `gpu` label. It pulls the locked CUDA image, runs the driver level check and executes a real device matrix multiplication. The standard build only checks the declared versions, so the hardware test stays a separate, explicit step.

## Troubleshooting

- A GHCR anonymous pull returning `401` means package visibility or the organization package-creation policy still needs attention. Do not claim public availability until `docker pull` works without credentials.
- A Docker Hub insufficient-scopes error requires a replacement token with read and write permission. Update the repository Actions secret and rerun the mirror workflow. Never put token values in issues, logs or commits.
- An audit hit names the area and a hashed path identifier, never the matched content. Reproduce the file locally, decide whether it is upstream package data or a real credential, then fix the image. Add a regression sample to `scripts/test_markers.py` instead of loosening the rule.
- If review fails, pause mirroring. Fix the candidate or restore the previous lock file and the matching mirror tag together.
