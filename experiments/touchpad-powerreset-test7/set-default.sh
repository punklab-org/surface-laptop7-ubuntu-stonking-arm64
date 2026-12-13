#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
[ "$EUID" = 0 ] || { echo 'Run with sudo bash set-default.sh'; exit 1; }
entry=/etc/grub.d/59_surface_touchpad_split_test7
config=/etc/default/grub.d/99-surface-default.cfg
test "$(cat /sys/module/spi_hid/version)" = surface-pm-split-test7
test -x "$entry"
test -f "$config"
grep -Fq -- '--id surface-touchpad-split-test7' /boot/grub/grub.cfg
backup=$(mktemp -d /root/grub-default-test7.XXXXXX)
cp -a "$config" "$backup/default.cfg"
cp -a /boot/grub/grub.cfg "$backup/grub.cfg"
rollback() {
 result=$?
 trap - ERR
 cp -a "$backup/default.cfg" "$config"
 cp -a "$backup/grub.cfg" /boot/grub/grub.cfg
 echo "Previous configuration restored. Backup: $backup"
 exit "$result"
}
trap rollback ERR
cat > "$config" <<'CFG'
GRUB_DEFAULT=surface-touchpad-split-test7
GRUB_TIMEOUT_STYLE=menu
GRUB_TIMEOUT=10
CFG
update-grub
grub-script-check /boot/grub/grub.cfg
trap - ERR
echo "Test7 selected as default; previous entries retained. Backup: $backup"
