import importlib.util
import json
import os
from pathlib import Path
import signal
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('helper', Path(__file__).parents[1] / 'src/helper.py')
h = importlib.util.module_from_spec(spec)
spec.loader.exec_module(h)

FIXTURE = '''# Samples: 500
[Device]
Vendor = 0x045E
Product = 0x0C77
[Contacts]
SizeMin = 0.2
SizeMax = 1.5
AspectMin = 1
AspectMax = 2.4
'''

class Backend(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.dev = {'path': '/dev/hidraw99', 'unit': 'iptsd@dev-hidraw99.service', 'id': '045E:0C77'}
    def tearDown(self):
        self.tmp.cleanup()
    def directory(self, path):
        path.mkdir(parents=True, exist_ok=True)
    def test_reject_invalid_values(self):
        valid = dict(SizeMin=.2, SizeMax=2, AspectMin=1, AspectMax=2.5)
        for key, value in [('SizeMin', -1), ('SizeMax', float('nan')), ('AspectMin', .5), ('AspectMax', float('inf'))]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                h.validate({**valid, key: value})
    def test_measured_format_and_device_scope(self):
        p = self.root / 'result.conf'
        p.write_text(FIXTURE)
        values, samples = h.parse_result(p)
        self.assertEqual(samples, 500)
        self.assertEqual(values['SizeMin'], .2)
        for text in (FIXTURE.replace('500', '0'), FIXTURE.replace('0x0C77', '0x0C76')):
            p.write_text(text)
            with self.assertRaises(ValueError):
                h.parse_result(p)
    def test_hid_detection_never_selects_touchscreen(self):
        for n, ident in [(1, '0018:0000045E:00000C76'), (2, '001C:0000045E:00000C77')]:
            p = self.root / f'hidraw{n}/device'
            p.mkdir(parents=True)
            (p / 'uevent').write_text(f'HID_ID={ident}\nHID_NAME=Example\n')
        with patch.object(h, 'HID_ROOT', self.root):
            self.assertEqual(h.device()['path'], '/dev/hidraw2')
            (self.root / 'hidraw2/device/uevent').unlink()
            with self.assertRaises(RuntimeError):
                h.device()
    def test_transaction_rolls_back_restart_failure(self):
        config = self.root / 'conf/app.conf'
        self.directory(config.parent)
        config.write_bytes(b'old settings')
        attempts = []
        def restart(action, unit):
            attempts.append((action, unit))
            if len(attempts) == 1:
                raise RuntimeError('simulated restart failure')
        with patch.object(h, 'CONFIG', config), patch.object(h, 'device', return_value=self.dev), \
             patch.object(h, 'active', return_value=True), patch.object(h, 'trusted_dir', self.directory), \
             patch.object(h, 'service', side_effect=restart):
            with self.assertRaises(RuntimeError):
                h.transact(b'new settings')
        self.assertEqual(config.read_bytes(), b'old settings')
        self.assertEqual(len(attempts), 2)
    def test_reject_symlink_configuration(self):
        target = self.root / 'app.conf'
        target.symlink_to('/etc/passwd')
        with patch.object(h, 'CONFIG', target), self.assertRaises(RuntimeError):
            h.old_config()
    def test_apply_restore_roundtrip(self):
        state = self.root / 'state'
        token = 'a' * 32
        folder = state / 'sessions' / token
        folder.mkdir(parents=True)
        result = dict(session=token, device='045E:0C77', samples=500,
                      values=dict(SizeMin=.2, SizeMax=1.5, AspectMin=1, AspectMax=2.4))
        (folder / 'result.json').write_text(json.dumps(result))
        config = self.root / 'conf/app.conf'
        config.parent.mkdir()
        config.write_text('previous config\n')
        with patch.object(h, 'STATE', state), patch.object(h, 'CONFIG', config), \
             patch.object(h, 'trusted_dir', self.directory), patch.object(h, 'device', return_value=self.dev), \
             patch.object(h, 'active', return_value=True), patch.object(h, 'service'), \
             patch.object(h.time, 'sleep'), patch.object(h, 'emit'):
            h.apply(token)
            self.assertIn('Product = 0x0C77', config.read_text())
            h.restore()
            self.assertEqual(config.read_text(), 'previous config\n')
            self.assertFalse((state / 'previous.json').exists())
    def calibration_process(self, text, fail=False):
        executable = self.root / 'fake-calibrator'
        executable.write_text('#!/usr/bin/python3\nimport signal,time,sys\n'
            + ("print('Samples: 0', flush=True)\nsys.exit(4)\n" if fail else
               'def finish(*args):\n    open("iptsd_calib_045E_0C77_123_2mm.conf", "w").write(' + repr(text) + ')\n    sys.exit(0)\n'
               'signal.signal(signal.SIGINT,finish)\nprint("Samples: 500",flush=True)\nwhile True: time.sleep(.01)\n'))
        executable.chmod(0o755)
        class TrustedTestBinary:
            def stat(self):
                return SimpleNamespace(st_uid=0, st_mode=0o100755)
            def __str__(self):
                return str(executable)
        actions = []
        events = []
        def service(action, unit):
            actions.append(action)
        with patch.object(h, 'CALIBRATOR', TrustedTestBinary()), patch.object(h, 'STATE', self.root / 'state'), \
             patch.object(h, 'trusted_dir', self.directory), patch.object(h, 'device', return_value=self.dev), \
             patch.object(h, 'active', side_effect=lambda _: not actions or actions[-1] == 'start'), \
             patch.object(h, 'service', side_effect=service), \
             patch.object(h, 'emit', side_effect=lambda kind, **data: events.append((kind, data))):
            if fail:
                with self.assertRaises(RuntimeError):
                    h.calibrate(.4)
            else:
                h.calibrate(.4)
        self.assertEqual(actions, ['stop', 'start'])
        return events
    def test_real_child_capture_and_restart(self):
        events = self.calibration_process(FIXTURE)
        self.assertEqual(events[-1][0], 'result')
        self.assertEqual(events[-1][1]['samples'], 500)
    def test_restart_after_calibrator_failure(self):
        self.calibration_process(FIXTURE, fail=True)

if __name__ == '__main__':
    unittest.main()
