#!/bin/bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")" && pwd)
expected=7.3.0-31-qcom-x1e
if [ "$(uname -r)" != "$expected" ] || [ "$(uname -m)" != aarch64 ]; then
    echo "Eseguire sul Surface con kernel $expected (aarch64)."
    exit 1
fi
test -f "/lib/modules/$expected/build/Makefile" || {
    echo 'Header del kernel mancanti. Nessuna modifica eseguita.'; exit 1;
}
mkdir -p "$HOME/Sviluppo-Surface"
work=$(mktemp -d "$HOME/Sviluppo-Surface/touchpad-split-test7.XXXXXX")
cp -a "$root/driver" "$work/driver"
echo "Compilazione isolata in: $work"
if ! make -C "/lib/modules/$expected/build" M="$work/driver" W=1 -j2 modules > "$work/build.log" 2>&1; then
    tail -70 "$work/build.log"
    exit 1
fi
module="$work/driver/spi-hid.ko"
test "$(modinfo -F version "$module")" = surface-pm-split-test7
modinfo "$module" | grep -E '^(filename|version|vermagic):'
echo 'Compilazione completata. Nessun modulo installato o caricato.'
echo "Log: $work/build.log"
printf 'Per preparare la voce separata, dopo avere verificato la compilazione:\nsudo bash %q %q\n' "$root/prepara-avvio.sh" "$module"
