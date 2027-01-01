# Security policy

## Reporting

Report a suspected credential leak privately to the maintainers. Do not include the credential value, the matched line or a full secret in the issue, the log or the commit message. The screening tools report redacted path identifiers for exactly this reason.

## Release process

`audit.yml` signs the reviewed image digests after all layer checks and SPDX exports pass. The signature records a post-build review of a specific digest. It is not a build-provenance attestation and it does not sign the SPDX files themselves.

Layer screening is rule based and cannot prove that an image contains no secrets. The first layer must match the pinned official Ubuntu base layer byte for byte, and it is the only layer where upstream content is accepted without a further check. Every later layer is screened strictly.

A marker needs a confident shape, otherwise third party packages would block every release. A PEM private key block counts only in a text file, because compiled libraries such as gnutls embed their own self test keys. A token must stand on its own, so a base64 blob, a font table or a mangled C++ symbol cannot match it. The rules live in `scripts/layers.py` and their regression tests in `scripts/test_markers.py`.

## Upstream test fixtures

Some Python packages ship a private key as a test fixture, for example the tornado test directory. The derivative images delete that directory during the build, so a public image never carries an upstream test key. A credential marker in a later layer always blocks the release. Fix the image instead of adding an exception.

## Docker Hub

The Docker Hub copy is a mirror of a locked and signed GHCR release. The mirror workflow verifies the signature before it contacts Docker Hub, and it confirms the digest after every copy.

## Visibility

Public packages cannot be made private again. Change the visibility of an individual package only after its audit and signature succeeded.
