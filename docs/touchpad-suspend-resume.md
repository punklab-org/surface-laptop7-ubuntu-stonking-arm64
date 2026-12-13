<!-- SPDX-License-Identifier: GPL-2.0-only -->
<!-- Copyright (C) 2026 Francesco Pungitore / PunkLab -->
# Surface Laptop 7 touchpad suspend/resume

> December update: later use exposed intermittent freezes. See [Test7](../experiments/touchpad-powerreset-test7/README.md) and [current status](optimizations-2026-12.md). The Test3 results below are historical.

The original bundled driver stopped responding after suspend. Test1 introduced
system-sleep callbacks, device reset and HID recreation so IPTSD could reconnect.
Test2 retained this recovery and reduced the fixed resume settling wait from
2000 to 500 ms. The measured callback fell from about 2.45 s to 0.92 s.

Test3, now bundled, changes unsolicited device-descriptor handling to queue the
full descriptor-fetch path before HID registration. This addresses the observed
premature HID-creation path; it is not a new reduction in the settling delay.
Two recorded resume tests had no previous missing-report-descriptor errors,
and the user confirmed working touchpad input. This remains limited validation.

The source already includes Test3. Do not apply its incremental patch again.
The Test1 patch is retained as historical material.

For hardware details, build instructions, recovery strategy, USB-C to HDMI
validation and remaining limitations, see
[resume optimizations](surface-resume-optimizations.md).

Existing attribution and GPL licensing are retained. Existing ISO assets are
not updated by a source-only repository update.
