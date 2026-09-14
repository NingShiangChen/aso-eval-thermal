# Version map

| Framework version | Private commit | Used for |
|---|---|---|
| **v0.2.9** (this repository) | d39ed02 | main manuscript analyses, except the cross-platform and cross-model runs |
| v0.2.1 | 81df43c | cross-platform and cross-model runs |

This public repository is a snapshot of v0.2.9 with documentation and packaging
changes only; executable code, validation thresholds and backend versions are
those of the manuscript analyses. v0.2.1 is archived privately and available on
request.

This repository corresponds to the full-framework configuration (C4) used in the
manuscript.

`requirements-lock.txt` records the actual manuscript-analysis environment
(macOS 15.6, Intel x86_64, Python 3.12.4). It therefore differs from the unused
platform-specific dependency versions recorded in the private source snapshot.
