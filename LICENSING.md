<!-- SPDX-License-Identifier: GPL-2.0-only -->
<!-- Copyright (C) 2026 Francesco Pungitore / PunkLab.org -->
# Licensing and attribution

## Original PunkLab contributions

Copyright (C) 2026 Francesco Pungitore / PunkLab.org.

The original integration code and documentation contributed by the project
maintainer are licensed under the GNU General Public License, version 2 only
(SPDX: `GPL-2.0-only`), except where a file has an explicit different license.
This grant covers the maintainer's copyrightable original contributions; it
does not claim ownership of or relicense third-party material.

In particular, this notice explicitly covers:

- the original text and arrangement of `docs/Guida_completa_Ubuntu_Surface_Laptop_7.html`, which includes the full GPLv2 text and preserves the terms of reproduced third-party material;
- `scripts/14-build-resume-modules.sh`;
- `docs/surface-resume-optimizations.md`;
- the maintainer's original text in `docs/touchpad-suspend-resume.md` and `README.md`;
- the original selection and arrangement of `docs/optimization-validation.json`
  and `SOURCES.json`, to the extent protected by copyright;
- this licensing policy.

The full license text is in [LICENSE](LICENSE). **Version 2 only** is intended:
the grant does not include an option to use a later GPL version. The stock
license's explanatory appendix does not replace this project-specific notice.

You may use, study, modify and redistribute the covered material, including
commercially, subject to the applicable GPLv2 conditions. When distributing
covered binaries or modified versions, comply with GPLv2's corresponding-source,
license and notice requirements. No warranty is provided, to the extent
permitted by law; see sections 11 and 12 of LICENSE.

## Component-specific terms take precedence

This repository aggregates material with multiple provenances. The root license
is not a declaration that every bundled component has been relicensed.

| Component | Applicable terms |
| --- | --- |
| `kernel/modules/pmic-glink/pmic_glink.c` | Existing `GPL-2.0-only` SPDX header and upstream copyright notices are retained. The local modification remains under those terms. |
| `kernel/modules/spi-hid/` | Existing GPLv2 notices and Microsoft/community attribution are retained. The maintainer's local driver changes are released under `GPL-2.0-only`, subject to the existing source terms. No upstream author's copyright is reassigned. |
| Other kernel source and kernel patches | Applicable upstream file licenses, SPDX identifiers and notices remain authoritative. Patches do not override the license of the code they modify. |
| `vendor/iptsd/` | Its existing [LICENSE](vendor/iptsd/LICENSE) and upstream file notices remain authoritative. |
| `apps/surface-touchpad/` | Its existing [LICENSE](apps/surface-touchpad/LICENSE) remains authoritative. This licensing update does not change or publish the separately staged app files. |
| Other vendored code, tools, overlays and imported patches | Retain their original licenses and attribution. Consult file notices and [SOURCES.json](SOURCES.json); a source URL alone is not a license grant. |
| Firmware, distribution packages and ISO contents | Each component retains its own terms. The root GPLv2 grant does not grant redistribution rights to third-party firmware, proprietary files, trademarks or every file in an ISO. |

Preserve existing license files, source headers, authorship credits and required
notices. If a component has unclear terms, establish those terms before
redistributing it; do not infer permission merely from its public availability.

## Provenance and scope of this update

SOURCES.json records the previously documented source origins and revisions.
The optimization documentation records the local kernel package source and
test scope. This commit adds licensing notices; it does not rebuild or publish
ISO images, change the installed kernel, or certify that every historical
third-party asset has undergone a complete licensing audit.

Facts such as hardware test results are not made exclusive by this notice.
PunkLab and contributor names identify their authors and are not transferred
by the software license.
