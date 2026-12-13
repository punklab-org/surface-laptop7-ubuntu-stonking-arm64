#!/bin/bash
# Optional boot entry only: keep default, system module and original DTB intact.
set -euo pipefail
[ "$EUID" = 0 ] || { echo 'Eseguire con sudo bash prepara-avvio.sh PERCORSO_MODULO'; exit 1; }
root=$(cd -- "$(dirname -- "$0")" && pwd)
module=${1:?Indicare il modulo compilato}
expected=7.3.0-31-qcom-x1e
reference=/etc/grub.d/58_surface_touchpad_replay_test6
entry=/etc/grub.d/59_surface_touchpad_split_test7
addon=/boot/surface-touchpad-split-test7.cpio
dtb=/boot/surface-touchpad-split-test7.dtb
relative="usr/lib/modules/$expected/updates/touchpad-test/spi-hid.ko"
test "$(uname -r)" = "$expected"
test "$(modinfo -F version "$module")" = surface-pm-split-test7
test "$(modinfo -F vermagic "$module")" = "$(modinfo -F vermagic spi_hid)"
test -x "$reference"
for path in "$entry" "$addon" "$dtb"; do test ! -e "$path"; done
command -v fdtput >/dev/null
backup=$(mktemp -d /root/surface-touchpad-test7.XXXXXX)
cp -a /boot/grub/grub.cfg "$backup/grub.cfg"
cp -a "$reference" "$backup/reference"
original=$(python3 - "$reference" <<'PY'
from pathlib import Path
import shlex,sys
lines=[shlex.split(l) for l in Path(sys.argv[1]).read_text().splitlines() if l.strip().startswith('devicetree ')]
if len(lines)!=1 or len(lines[0])!=2: raise SystemExit('Riga devicetree inattesa')
p=Path(lines[0][1])
if not p.is_absolute() or not p.is_file(): raise SystemExit('DTB originale non disponibile')
print(p)
PY
)
python3 "$root/patch_dtb.py" "$original" "$backup/test7.dtb"
cp -a "$original" "$backup/original.dtb"
mkdir -p "$backup/tree/$(dirname "$relative")"
install -m 644 "$module" "$backup/tree/$relative"
(cd "$backup/tree"; find . -print0 | cpio --null -o --format=newc --owner=0:0 > "$backup/addon.cpio")
python3 - "$reference" "$backup/entry" <<'PY'
from pathlib import Path
import re,shlex,sys
s=Path(sys.argv[1]).read_text()
if s.count('--id surface-touchpad-replay-test6')!=1: raise SystemExit('Voce Test6 inattesa')
s=s.replace('--id surface-touchpad-replay-test6','--id surface-touchpad-split-test7')
s,n=re.subn(r"(?m)^menuentry '[^']+'", "menuentry 'Ubuntu Surface - touchpad alimentazione e reset Test7'",s)
if n!=1: raise SystemExit('Titolo inatteso')
lines=s.splitlines(); counts=dict(linux=0,initrd=0,devicetree=0)
for i,l in enumerate(lines):
 w=shlex.split(l)
 if not w or w[0] not in counts: continue
 counts[w[0]]+=1
 if w[0]=='linux':
  if not Path(w[1]).is_file(): raise SystemExit('Kernel assente')
  w=[v for v in w if v!='pd_ignore_unused']
  w=[('mem_sleep_default=s2idle' if v.startswith('mem_sleep_default=') else v) for v in w]
  if 'mem_sleep_default=s2idle' not in w: w.append('mem_sleep_default=s2idle')
  lines[i]='    '+' '.join(w)
 elif w[0]=='devicetree':
  lines[i]='    devicetree /boot/surface-touchpad-split-test7.dtb'
 elif w[0]=='initrd':
  if not any('surface-touchpad-replay-test6.cpio' in v for v in w): raise SystemExit('Addon Test6 non trovato')
  if not all(Path(v).is_file() for v in w[1:]): raise SystemExit('Initrd/addon originale mancante')
  lines[i]=l+' /boot/surface-touchpad-split-test7.cpio'
if any(v!=1 for v in counts.values()): raise SystemExit('Struttura GRUB inattesa')
Path(sys.argv[2]).write_text('\n'.join(lines)+'\n')
PY
sh "$backup/entry" > "$backup/menu.cfg"
grub-script-check "$backup/menu.cfg"
rollback() {
 result=$?
 trap - ERR
 rm -f -- "$entry" "$addon" "$dtb"
 cp -a "$backup/grub.cfg" /boot/grub/grub.cfg
 echo "Configurazione GRUB precedente ripristinata. Backup: $backup"
 exit "$result"
}
trap rollback ERR
install -m 644 "$backup/addon.cpio" "$addon"
install -m 644 "$backup/test7.dtb" "$dtb"
install -m 755 "$backup/entry" "$entry"
update-grub
grub-script-check /boot/grub/grub.cfg
grep -Fq -- '--id surface-touchpad-split-test7' /boot/grub/grub.cfg
trap - ERR
echo 'Voce pronta: Ubuntu Surface - touchpad alimentazione e reset Test7'
echo 'Default Test6, DTB originale e driver di sistema conservati.'
echo "Backup: $backup"
