<!-- SPDX-License-Identifier: GPL-2.0-only -->
<!-- Copyright (C) 2026 Francesco Pungitore / PunkLab -->
# Surface Laptop 7: resume optimizations and hardware validation

> December update: later use exposed intermittent freezes. See [Test7](../experiments/touchpad-powerreset-test7/README.md) and [current status](optimizations-2026-12.md). The Test3 results below are historical.

## Tested configuration

- Microsoft Surface Laptop 7, 13.8-inch, Romulus13.
- Snapdragon X Plus X1P64100; Ubuntu 26.10 ARM64.
- Kernel `7.3.0-31-qcom-x1e`, package version `7.3.0-31.31`.
- Secure Boot disabled; project-specific firmware, Device Tree and controller modules.
- Hardware observations collected on one machine on 11–12 November 2026.

These are experimental, configuration-specific results, not a compatibility
guarantee for other Surface models, kernels or adapters.

## Changes and measured results

| Change | Observation | Scope |
| --- | --- | --- |
| SPI-HID Test2 | Resume settling wait reduced from 2000 to 500 ms | Measured callback fell from about 2.45 s to 0.92 s; does not measure the whole login delay |
| SPI-HID Test3 | Unsolicited device-descriptor handling queues full descriptor initialization before HID registration | Two recorded resume tests showed no previous missing-report-descriptor errors; user confirmed working touchpad |
| PMIC deferred probe | Return `-EPROBE_DEFER` instead of `-ENODEV` when the platform PMIC instance is not ready | Battery reporting worked in the tested boot/resume configuration |
| PCIe3 disabled in a separate DTB | `/soc@0/pcie@1bd0000` set to `disabled` | Empty PCI domain `0003` had a roughly 1.07 s resume callback; login was reported faster with the test DTB |
| logind delay limit | `InhibitDelayMaxSec=5`, replacing the locally configured 30 s limit | Rapid close/reopen worked in the reported trial; this bounds inhibitor delay and is not a general cancellation fix |

The latest post-PCIe test measured SPI-HID at about 918 ms, Wi-Fi at 506 ms,
and the SSD and Wi-Fi root controllers at about 315 and 312 ms. Callback
times may overlap and must not simply be added as total resume time.

## USB-C to HDMI: verified working

The laptop was connected to an external monitor through a USB-C to HDMI
adapter. External video, audio through the monitor and suspend/resume with
the monitor connected were reported working.

There is no native HDMI output on this laptop. The adapter model, monitor
model, resolution and refresh rate were not recorded. This test does not
establish support for all adapters, docks, resolutions or refresh rates.

## Build the modules

Install build tools and the headers matching the running kernel, then run:

```bash
bash scripts/14-build-resume-modules.sh
```

The script copies sources into a new build directory, compiles both modules
and checks their version/vermagic. It does not install or load modules and
does not change GRUB, firmware, Device Trees or initramfs files.

## Boot integration used for validation

The tested boot configuration preserves the working kernel, firmware,
controller drivers and original Surface initrd. It loads additional uncompressed
`newc` cpio archives for PMIC and SPI-HID; Test3 is the last archive so its
module replaces the earlier copy at the same path.

```text
initrd /boot/initrd.img-surface-touchpad-test /boot/surface-pmic-defer-test1.cpio /boot/surface-touchpad-pm-test3.cpio
```

Create each archive from a staging tree containing the module at its exact
existing initrd path. For this kernel the tested touchpad path is
`usr/lib/modules/7.3.0-31-qcom-x1e/updates/touchpad-test/spi-hid.ko`.
Determine the PMIC path from the original initrd rather than guessing it.
Verify archive contents against the built modules before adding a separate
GRUB entry. Copy the existing working entry: retain its root filesystem,
kernel parameters and hardware-specific settings. Do not substitute a generic
GRUB example with another machine's root UUID.

The new entry uses `mem_sleep_default=deep`. A previous working entry and its
original initrd/DTB are retained for recovery. After boot, verify:

```bash
cat /sys/module/spi_hid/version
cat /sys/module/pmic_glink/version
cat /sys/power/mem_sleep
```

Expected module versions: `surface-pm-test3` and `surface-pmic-defer-test1`;
`deep` should be selected in square brackets.

## Optional PCIe3 experiment: machine-specific

On the tested machine, `1bd0000.pcie` mapped to domain `0003`, which had only
a root bridge and no enumerated endpoint. Wi-Fi was on domain `0004` and the
NVMe SSD on `0006`. Upstream Romulus DT sources associate PCIe3 with an SD
card reader. An empty bus alone does not prove the hardware can never be used.

Before trying this experiment, verify the mapping and endpoint inventory on
your own machine. Do not apply it if the port is needed by an installed device.
Modify a COPY of the known-working DTB and use a separate recovery-capable
boot entry. The change used in the trial was:

```bash
# candidate.dtb must be a separate copy, not the original working DTB.
fdtget -t s candidate.dtb /soc@0/pcie@1bd0000 compatible
fdtput -t s candidate.dtb /soc@0/pcie@1bd0000 status disabled
fdtget -t s candidate.dtb /soc@0/pcie@1bd0000 status
```

Do not publish a personal DTB containing a machine-specific Bluetooth address.
This repository records the single-node change instead of distributing the
author's personal DTB. The experiment does not claim to repair the SD reader.

## Desktop preparation delay

A rapid close/reopen trial showed GNOME Shell holding a delay inhibitor until
the configured 30 s timeout. The system suspended after the lid had reopened.
Manual `Super+L` screen locking worked. The tested mitigation was an independent
logind drop-in containing:

```ini
[Login]
InhibitDelayMaxSec=5
```

An administrator can place this in a new file under `/etc/systemd/logind.conf.d/`
and reload logind with `systemctl kill --kill-whom=main --signal=HUP systemd-logind`.
Check the effective value rather than assuming configuration precedence:

```bash
busctl get-property org.freedesktop.login1 /org/freedesktop/login1 \
    org.freedesktop.login1.Manager InhibitDelayMaxUSec
```

The tested value is `t 5000000`. Verify screen locking still works before
testing rapid lid transitions. This setting limits the wait for all delay
inhibitors; it does not implement lid-event debouncing or cancellation of a
pending sleep request. Remove the dedicated drop-in and reload to roll back.

## Remaining observations

- The optimized source/boot configuration was tested locally; the project's
  existing Ubuntu and Debian ISO assets have not been rebuilt by this update.
- A Wi-Fi PCIe L2-entry timeout and occasional service-announcement errors
  remain in the logs. No fix for these is claimed.
- Earlier tests reported wake on charger insertion with the lid closed; later
  `deep` trials did not reproduce it. Treat this as an intermittent observation,
  not a proven resolved issue.
- Internal audio once required restarting the user PipeWire/WirePlumber services
  and reopening/reloading Firefox. Do not claim a permanent audio-resume fix.
- GNOME logs contained missing `gdm-authd` PAM-service warnings and touch-jump
  warnings. This update does not modify authentication or claim to fix these.
- No long-duration battery-drain comparison between `deep` and `s2idle` was made.
- The 5 s drop-in and Test3 boot archive were made persistent and verified after
  reboot. Longer-term rapid-lid and suspend/resume testing remains advisable.

## Provenance and licensing

The SPI-HID source retains its existing Microsoft/community attribution and GPL
headers. `spi-hid-surface-pm-test3.patch` is incremental against the previously
bundled Test1 source; the older Test1 patch remains available for history.
Do not apply either patch again to source that already contains its changes.

The PMIC source was taken from the locally downloaded Ubuntu
`linux-qcom-x1e` source package version `7.3.0-31.31`. Its original copyright
and GPL-2.0-only header are retained. The local module-version marker is for
test identification. The patch records the local change, not a claim of
original authorship of the upstream driver or of the deferred-probe approach.
Existing `SOURCES.json` is retained. Source hashes are recorded in
`optimization-validation.json`; no personal firmware or Bluetooth address is
included. These local test results do not imply upstream acceptance.

References:
- https://docs.kernel.org/admin-guide/pm/sleep-states.html
- https://www.freedesktop.org/software/systemd/man/latest/logind.conf.html
- https://www.freedesktop.org/software/systemd/man/latest/systemd-logind.html
