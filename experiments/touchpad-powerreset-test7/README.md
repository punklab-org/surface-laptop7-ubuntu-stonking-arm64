# Touchpad power/reset Test7 (experimental)

For **Romulus13, Ubuntu 26.10, kernel 7.3.0-31-qcom-x1e** only.
This is the current separately tested touchpad experiment; the historical
installation scripts elsewhere in this repository still bundle Test3.
Do not replace only the main driver: Test7 requires its matching Device Tree.

## Observed result, 13 December 2026

The user compiled Test7 natively, booted it and confirmed real pointer movement
after suspend/resume. The log showed descriptor exchange and HID re-probe
result=0. The user subsequently reported successful longer suspensions;
precise durations and cycle counts were not recorded. This is limited testing
on one machine, not a permanent reliability guarantee.

Test6 had successfully replayed feature reports 0x86, 0x84, 0x85 and 0x05 while
contact input could remain frozen. Software ready flags did not prove that the
sensor was streaming. Restarts of IPTSD alone had not reliably recovered it.

## What changes

The examined active Device Tree assigned GPIO65 and GPIO120 to both reset
pinctrl states, while the fixed vdd regulator also used GPIO65. Test7 gives
GPIO65 exclusively to the regulator and uses GPIO120 for reset. The regulator
startup delay changes from 100 ms to 1000 ms. This overlap was observed; it is
not proof that it was the only cause of failures.

The driver derives from Test4, retains feature-response fixes, uses full
power/reset and HID recreation rather than Test6 retention/replay, and refuses
the old dual-GPIO reset DT. Initial pinctrl/regulator errors are checked and
the driver no longer enables runtime PM on behalf of the parent controller.
Descriptor initialization after resume is asynchronous; an initialization
failure can leave input unavailable without failing the system resume itself.
This is an adaptation of the existing transport, not a full Chromium SPI-HID port.

## Build and optional boot setup

```bash
bash experiments/touchpad-powerreset-test7/compila.sh
```

This compiles in a new directory without installing/loading modules. Run the
exact sudo prepara-avvio.sh command printed by the build. Its installer requires
the existing `/etc/grub.d/58_surface_touchpad_replay_test6` setup, matching kernel
headers/tools, Python, cpio, fdtput and GRUB tools. It is not a fresh-install
script and does not recreate Test6 prerequisites on another computer.

The installer patches a copy of the original boot DTB and verifies that exactly
three properties changed; it does not boot a recompiled live Device Tree dump.
It appends Test7 at the same initrd module path, preserves previous files and
creates a separate entry without changing the default. Select
**Ubuntu Surface - touchpad alimentazione e reset Test7** manually first.
Never load the Test7 module manually with the old Device Tree.

After verifying normal input and short/long resume on your machine, optionally:

```bash
sudo bash experiments/touchpad-powerreset-test7/set-default.sh
```

This requires Test7 to be currently loaded, backs up the previous default and
GRUB configuration and retains recovery entries. Default-setting success on the
user machine was not yet supplied when this documentation was written.

## Recovery and verification

Choose Test6 from GRUB to revert. To hide Test7, remove executable permission
from `/etc/grub.d/59_surface_touchpad_split_test7` and run `sudo update-grub`.
Do not delete the working kernel, DTBs, initrd or older addons.

Verify `/sys/module/spi_hid/version`, `transport_state` under
`/sys/bus/spi/devices/spi0.0`, actual pointer movement and kernel messages
containing `Surface PM Test7`. Check taps and two-finger scrolling too.
A zero return code alone is not sufficient hardware validation.

The delivered scripts passed shell/Python syntax checks; DTB tests verified
three-property changes and rejection of an unexpected model/existing output.
Native module compilation and real resume were reported by the user. No new
end-to-end installation or ARM64 build was performed by the repository updater.

See [the Italian notes](LEGGIMI.md) and
[December status](../../docs/optimizations-2026-12.md).
Original source notices are retained; project additions are GPL-2.0-only.
