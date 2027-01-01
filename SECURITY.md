# Security policy

## Reporting

Report a suspected credential leak privately to the maintainers. Do not include the credential value, the matched line or a full secret in the issue, the log or the commit message. The screening tools report redacted path identifiers for exactly this reason.

## Release process

`audit.yml` signs the reviewed image digests after all layer checks and SPDX exports pass. The signature records a post-build review of a specific digest. It is not a build-provenance attestation and it does not sign the SPDX files themselves.

Layer screening is rule based and cannot prove that an image contains no secrets. Two known upstream markers are tolerated only when the affected layer matches the pinned official Ubuntu base layer byte for byte. Every later layer is screened strictly.

The base layer exception is narrow by design. A modified base layer, or any change to a later layer, fails the audit.

## Docker Hub

The Docker Hub copy is a mirror of a locked and signed GHCR release. The mirror workflow verifies the signature before it contacts Docker Hub, and it confirms the digest after every copy.

## Visibility

Public packages cannot be made private again. Change the visibility of an individual package only after its audit and signature succeeded.
