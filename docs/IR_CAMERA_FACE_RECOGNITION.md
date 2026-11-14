# Surface Laptop 7 — IR Camera and Face Recognition

SPDX-License-Identifier: GPL-2.0-only

Copyright (C) 2026 PunkLab contributors

## 1. Test environment

- Device: Microsoft Surface Laptop 7 (ARM64)
- Operating system: Ubuntu 26.10
- Kernel: 7.3.0-31-qcom-x1e
- IR sensor: STMicroelectronics VD55G0
- Display manager: GNOME GDM3

## 2. IR camera

The VD55G0 infrared camera was successfully operated under Linux.

Validated configuration:

- Video device: /dev/video0
- Sensor: VD55G0
- Pixel format: GREY (RAW8)
- Resolution: 640 x 480
- Frame size: 307200 bytes
- Infrared illumination: functional

The IR illumination can be controlled through the
V4L2 led_mode control.

Example:

    v4l2-ctl -d /dev/v4l-subdev27 --set-ctrl=led_mode=1

To disable illumination:

    v4l2-ctl -d /dev/v4l-subdev27 --set-ctrl=led_mode=0

Device numbering may change between boots.

## 3. Face recognition

The experimental recognition pipeline uses:

- OpenCV
- YuNet for face detection
- SFace for face recognition
- Face alignment
- Normalized feature vectors
- Cosine similarity

Two experimental applications were tested:

- SurfaceFacePanel 0.3: GTK4 graphical interface
- SurfaceFace Auth 0.4: command-line diagnostics

The facial reference is stored locally.

No biometric reference data is included in this repository.

## 4. Experimental results

| Test | Samples | Minimum | Median | Maximum |
|---|---:|---:|---:|---:|
| Registered person, GDM | 10/10 | 0.8523 | 0.8566 | 0.8757 |
| Second person, GDM | 10/10 | 0.7129 | 0.7340 | 0.7513 |
| Registered person, repeated test | 10/10 | 0.7284 | 0.7686 | 0.7864 |

An additional acquisition failed to detect a usable face
in all 10 samples.

The results demonstrate a working experimental recognition
pipeline, but also show variation between acquisitions.

These scores are similarity measurements, not authentication
probabilities.

The dataset is insufficient to establish a secure
authentication threshold.

## 5. GNOME / GDM integration

The diagnostic recognition program was successfully executed
during the GDM PAM authentication flow.

Observed results:

- PAM successfully invoked the diagnostic program.
- The IR camera was accessible.
- Face detection and recognition completed.
- The traditional password remained mandatory.

The integration used pam_exec.so in a non-authorizing mode.

The diagnostic program does not grant login access.

A warning related to the missing user-session DBus environment
was observed, but did not prevent image acquisition.

## 6. Current limitations

- No validated biometric authentication threshold.
- No reliable liveness or presentation-attack detection.
- Recognition scores vary between acquisitions.
- No production-ready passwordless facial login.
- Further testing is required under different conditions.

## 7. Security

This is an experimental implementation.

It must not be considered equivalent to Windows Hello.

The experimental diagnostic results must not be used directly
to authorize access through PAM.

## 8. Licensing

This original documentation is distributed under
GNU GPL version 2 only (GPL-2.0-only).

OpenCV, NumPy, PyGObject, YuNet, SFace and other third-party
components retain their respective licenses.

No third-party models or biometric data are distributed
with this document.
