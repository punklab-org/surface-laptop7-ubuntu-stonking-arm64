#!/bin/bash
set -euo pipefail
project=$(cd -- "$(dirname -- "$0")" && pwd)
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
mkdir -p "$stage/DEBIAN" "$stage/usr/bin" \
    "$stage/usr/share/surface-touchpad" "$stage/usr/lib/surface-touchpad" \
    "$stage/usr/share/applications" "$stage/usr/share/icons/hicolor/scalable/apps" \
    "$stage/usr/share/polkit-1/actions" "$stage/usr/share/doc/surface-touchpad"
cat > "$stage/DEBIAN/control" <<'EOF'
Package: surface-touchpad
Version: 0.1.0
Section: utils
Priority: optional
Architecture: all
Maintainer: Punklab <noreply@punklab.invalid>
Depends: python3 (>= 3.10), python3-gi, python3-cairo, python3-gi-cairo, gir1.2-gtk-4.0, gir1.2-adw-1 (>= 1.2), gsettings-desktop-schemas, pkexec, systemd
Description: GNOME settings and measured IPTSD calibration for Surface touchpad
 Native GTK4/libadwaita utility for Surface 045E:0C77 touchpads.
 Requires a working, separately installed iptsd and iptsd-calibrate.
EOF
cat > "$stage/usr/bin/surface-touchpad" <<'EOF'
#!/bin/sh
exec /usr/bin/python3 /usr/share/surface-touchpad/app.py "$@"
EOF
chmod 755 "$stage/usr/bin/surface-touchpad"
install -m 644 "$project/src/app.py" "$stage/usr/share/surface-touchpad/app.py"
install -m 755 "$project/src/helper.py" "$stage/usr/lib/surface-touchpad/helper.py"
install -m 644 "$project/data/org.punklab.SurfaceTouchpad.desktop" "$stage/usr/share/applications/"
install -m 644 "$project/data/org.punklab.SurfaceTouchpad.policy" "$stage/usr/share/polkit-1/actions/"
install -m 644 "$project/data/org.punklab.SurfaceTouchpad.svg" "$stage/usr/share/icons/hicolor/scalable/apps/"
install -m 644 "$project/README.md" "$project/LICENSE" "$stage/usr/share/doc/surface-touchpad/"
mkdir -p "$project/dist"
dpkg-deb --root-owner-group --build "$stage" "$project/dist/surface-touchpad_0.1.0_all.deb"
