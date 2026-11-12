#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Copyright (C) 2026 Francesco Pungitore / PunkLab
set -euo pipefail
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
kver=$(uname -r)
if [ "$kver" != 7.3.0-31-qcom-x1e ]; then
    echo "This build has only been validated for 7.3.0-31-qcom-x1e." >&2
    exit 1
fi
headers="/lib/modules/$kver/build"
test -s "$headers/Makefile"
test -s "$headers/Module.symvers"
work=$(mktemp -d "${TMPDIR:-/tmp}/surface-resume-build.XXXXXX")
cp -a "$repo/kernel/modules/spi-hid" "$work/spi-hid"
cp -a "$repo/kernel/modules/pmic-glink" "$work/pmic-glink"
for name in spi-hid pmic-glink; do
    make -C "$headers" M="$work/$name" clean > "$work/$name.log" 2>&1
    if ! make -C "$headers" M="$work/$name" -j2 modules >> "$work/$name.log" 2>&1; then
        tail -80 "$work/$name.log"
        exit 1
    fi
done
test "$(modinfo -F version "$work/spi-hid/spi-hid.ko")" = surface-pm-test3
test "$(modinfo -F version "$work/pmic-glink/pmic_glink.ko")" = surface-pmic-defer-test1
for module in "$work/spi-hid/spi-hid.ko" "$work/pmic-glink/pmic_glink.ko"; do
    vermagic=$(modinfo -F vermagic "$module")
    test "${vermagic%% *}" = "$kver"
    modinfo -F version "$module"
    sha256sum "$module"
done
echo "Build only: no modules installed or loaded; boot configuration unchanged."
echo "Build output: $work"
