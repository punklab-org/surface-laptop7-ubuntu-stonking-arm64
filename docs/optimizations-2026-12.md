<!-- SPDX-License-Identifier: GPL-2.0-only -->
# Surface Laptop 7: December 2026 configuration and open issues

Updated 13 December 2026 from one Romulus13 running Ubuntu 26.10 ARM64,
kernel 7.3.0-31-qcom-x1e. Historical November successes do not establish
continued stability: later use exposed intermittent input and graphics failures.
No ISO or binary firmware has been rebuilt by this source update.

| Area | Configuration / observation | Status |
| --- | --- | --- |
| Touchpad | Test7 splits regulator GPIO65 and reset GPIO120, power-cycles and recreates HID | Native compilation, boot, short resume and subsequently longer resumes reported working; durations/cycle counts not recorded |
| Test4–6 | Transport fixes, retained power, then feature replay were tried | Retention/replay did not reliably prevent freezes; Test7 supersedes those experiments for further testing |
| Sleep mode | Current test entries use `mem_sleep_default=s2idle` | Confirmed selected; no claim that all standby drain is fixed |
| Power domains | `pd_ignore_unused` removed from the later boot command line; `clk_ignore_unused` retained | Observed boot configuration; not proof of optimal SoC idle states |
| CPU frequency | `scmi_cpufreq` loaded; policy0 driver scmi, governor ondemand | Confirmed; autoload file contains scmi_cpufreq |
| Power profiles | power-profiles-daemon exposed placeholder balanced/power-saver profiles | A profile label alone did not establish CPU power control |
| Battery | Approximately 42.68 Wh full vs 52.33 Wh design; charge thresholds 75/80% enabled | Reported capacity about 81.6%; advertised runtime cannot be compared directly to these workloads |
| PMIC | Existing deferred-probe test module retained | Battery status available; not a new PMIC patch |
| IPTSD sleep hook | Shell conditional returned status 1 in pre phase | Replaced by if/post conditional locally; pre phase returned success |
| USB-A multiport | a400000.usb xHCI setup intermittently times out -110 | Parent dwc3-qcom unbind/bind recovered receiver in recorded trial; permanent fix not established |
| Bluetooth | User paired a dual-mode mouse via integrated Bluetooth and removed 2.4 GHz dongle | User confirmed operation; receiver-free use requires Bluetooth-capable mouse |
| Wi-Fi / PCIe | WCN785x custom ath12k stack works; 1c08000.pcie L2-entry timeout persists | Radio-off and driver-unbind tests did not eliminate timeout; no permanent fix claimed |
| Graphics | Wayland, Adreno X1-85 accelerated, Mesa 26.2.4, Mutter 51 | Intermittent transparency/flicker still reported; disabling GNOME extensions did not prove a fix |
| Camera / microphone | Worked in Firefox; Chrome/Meet failed in the recorded session | Browser-specific observation; IR is still experimental |
| GRUB | Test7 optional entry and default-setting script provided | User requested Test7 default after longer-resume success; retain Test6 fallback |

## Reproducible changes

Use [the isolated Test7 package](../experiments/touchpad-powerreset-test7/README.md).
It deliberately does not replace the historical main driver/overlay pair.
Its installer depends on an existing Test6 boot entry and derives root/kernel/
initrd paths from that entry instead of embedding personal root UUIDs.

For CPU frequency autoload, the tested dedicated configuration was:

```text
# /etc/modules-load.d/surface-cpufreq.conf
scmi_cpufreq
```

After reboot check actual policy creation and governor. No new service is added
to force a CPU frequency, governor or power profile on every resume.

The local IPTSD hook correction was:

```bash
#!/bin/bash
if [ "${1:-}" = "post" ]; then
    udevadm trigger --action=add --subsystem-match=hidraw
fi
```

Back up the existing hook before changing it. It is a package/vendor file and
may be overwritten on upgrade. The correction removes the pre-phase shell
failure; it does not by itself repair sensor firmware or suspend reliability.

## Battery evidence limits

Some standby intervals showed substantial loss. An earlier low-drain interval
was encouraging, but neither a consistent before/after comparison nor a general
standby fix was established. One later 12:52–14:45 interval had no new suspend
entry after the 12:51 wake: its loss cannot be labelled confirmed sleep drain.
Wi-Fi L2 warnings alone do not identify the cause. Do not enable global forced
ASPM, remove recovery parameters indiscriminately or claim Windows-equivalent
battery life based on these measurements.

## Remaining work

Repeat long Test7 suspend cycles, check cold boot, taps and gestures; measure
standby loss with battery energy recorded immediately before/after verified
sleep; investigate graphics corruption and USB startup independently. Existing
working Wi-Fi/PMIC/controller modules and recovery entries remain necessary.
