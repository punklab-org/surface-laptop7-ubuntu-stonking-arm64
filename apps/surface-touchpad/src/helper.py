#!/usr/bin/python3
"""Narrow privileged backend; supports only the Surface 045e:0c77 touchpad."""
import configparser
import contextlib
import fcntl
import json
import math
import os
from pathlib import Path
import re
import selectors
import signal
import stat
import subprocess
import sys
import tempfile
import time
import uuid

HID_ROOT = Path('/sys/class/hidraw')
STATE = Path('/var/lib/surface-touchpad')
CONFIG = Path('/etc/iptsd.d/99-surface-touchpad-045e-0c77.conf')
CALIBRATOR = Path('/usr/bin/iptsd-calibrate')
ENV = {'PATH': '/usr/sbin:/usr/bin:/sbin:/bin', 'LANG': 'C.UTF-8', 'LC_ALL': 'C.UTF-8'}
KEYS = ('SizeMin', 'SizeMax', 'AspectMin', 'AspectMax')
ANSI = re.compile(r'\x1b\[[0-?]*[ -/]*[@-~]')

def emit(kind, **data):
    print(json.dumps({'type': kind, **data}), flush=True)

def device():
    found = []
    for p in sorted(HID_ROOT.glob('hidraw*')):
        if not re.fullmatch(r'hidraw\d+', p.name):
            continue
        try:
            values = dict(line.split('=', 1) for line in (p / 'device/uevent').read_text().splitlines() if '=' in line)
        except OSError:
            continue
        ident = values.get('HID_ID', '').upper().split(':')
        if len(ident) == 3 and int(ident[1], 16) == 0x045e and int(ident[2], 16) == 0x0c77:
            found.append({'path': '/dev/' + p.name, 'unit': f'iptsd@dev-{p.name}.service',
                          'name': values.get('HID_NAME', 'Surface Touchpad'), 'id': '045E:0C77'})
    if len(found) != 1:
        raise RuntimeError(f'Atteso un touchpad Surface 045E:0C77, rilevati {len(found)}. Nessun touchscreen verrà modificato.')
    return found[0]

def run(*args, check=True):
    return subprocess.run(args, env=ENV, capture_output=True, text=True, timeout=25, check=check)

def service(action, unit):
    return run('/usr/bin/systemctl', action, unit)

def active(unit):
    return run('/usr/bin/systemctl', 'is-active', '--quiet', unit, check=False).returncode == 0

def trusted_dir(path):
    path.mkdir(parents=True, exist_ok=True, mode=0o755)
    for p in (path, *path.parents):
        st = p.lstat()
        if not stat.S_ISDIR(st.st_mode) or st.st_uid != 0 or st.st_mode & 0o022:
            raise RuntimeError(f'Directory non sicura: {p}')

def atomic(path, data):
    trusted_dir(path.parent)
    if path.is_symlink():
        raise RuntimeError(f'Collegamento simbolico non ammesso: {path}')
    fd, tmp = tempfile.mkstemp(prefix='.surface-touchpad-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    finally:
        if os.path.lexists(tmp):
            os.unlink(tmp)

def validate(values):
    if set(values) != set(KEYS):
        raise ValueError('Parametri di calibrazione incompleti o inattesi.')
    v = {k: float(values[k]) for k in KEYS}
    if not all(math.isfinite(x) for x in v.values()):
        raise ValueError('Misure non finite.')
    if not (0 <= v['SizeMin'] < v['SizeMax'] <= 10):
        raise ValueError('Dimensioni del contatto non valide.')
    if not (1 <= v['AspectMin'] <= v['AspectMax'] <= 20):
        raise ValueError('Rapporto di forma non valido.')
    return v

def parse_result(path):
    text = path.read_text()
    samples = re.search(r'(?m)^#\s*Samples:\s*(\d+)\s*$', text)
    if not samples or int(samples[1]) < 100:
        raise ValueError('Campioni insufficienti: ripetere con un dito in movimento.')
    cp = configparser.ConfigParser()
    cp.optionxform = str
    cp.read_string(text)
    if int(cp['Device']['Vendor'], 0) != 0x045e or int(cp['Device']['Product'], 0) != 0x0c77:
        raise ValueError('La misura non appartiene al touchpad 045E:0C77.')
    return validate(dict(cp['Contacts'])), int(samples[1])

def calibrate(duration=30):
    dev = device()
    st = CALIBRATOR.stat()
    if st.st_uid != 0 or st.st_mode & 0o022:
        raise RuntimeError('Lo strumento di calibrazione deve essere installato da root e non modificabile dagli altri utenti.')
    if not active(dev['unit']):
        raise RuntimeError('IPTSD non è attivo per questo dispositivo. Ripristinare prima il servizio.')
    trusted_dir(STATE)
    trusted_dir(STATE / 'sessions')
    token = uuid.uuid4().hex
    folder = STATE / 'sessions' / token
    folder.mkdir(mode=0o700)
    proc = None
    stopped = False
    samples = 0
    data = b''
    old_handlers = {}
    cancelled = [False]
    for sig in (signal.SIGTERM, signal.SIGINT):
        old_handlers[sig] = signal.signal(sig, lambda *_: cancelled.__setitem__(0, True))
    try:
        emit('preparing', message='Sospensione temporanea del solo servizio touchpad…')
        stopped = True
        service('stop', dev['unit'])
        if active(dev['unit']):
            raise RuntimeError('Il servizio non si è arrestato.')
        proc = subprocess.Popen([str(CALIBRATOR), dev['path']], cwd=folder,
                                env=ENV, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                start_new_session=True)
        start = time.monotonic()
        sel = selectors.DefaultSelector()
        sel.register(proc.stdout, selectors.EVENT_READ)
        while proc.poll() is None and time.monotonic() - start < duration and not cancelled[0]:
            for key, _ in sel.select(timeout=0.25):
                chunk = os.read(key.fileobj.fileno(), 65536)
                if not chunk:
                    sel.unregister(key.fileobj)
                    continue
                data = (data + chunk)[-262144:]
                clean = ANSI.sub('', data.decode(errors='replace'))
                counts = re.findall(r'Samples:\s*(\d+)', clean)
                if counts:
                    samples = int(counts[-1])
            emit('progress', elapsed=min(duration, round(time.monotonic() - start, 1)),
                 duration=duration, samples=samples)
        sel.close()
        if proc.poll() is None:
            # Upstream on_stop can fail with no contacts; do not ask it to compute empty percentiles.
            os.killpg(proc.pid, signal.SIGINT if samples >= 100 and not cancelled[0] else signal.SIGKILL)
        try:
            tail = proc.communicate(timeout=8)[0]
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            tail = proc.communicate(timeout=5)[0]
            raise RuntimeError('Lo strumento non risponde. IPTSD verrà riattivato.')
        data += tail
        if cancelled[0]:
            raise RuntimeError('Calibrazione interrotta; configurazione invariata.')
        if samples < 100:
            raise RuntimeError('Campioni insufficienti o formato output non riconosciuto. Nessuna modifica applicata.')
        if proc.returncode != 0:
            raise RuntimeError(f'Calibratore terminato con codice {proc.returncode}. Nessuna modifica applicata.')
        matches = list(folder.glob('iptsd_calib_045E_0C77_*_2mm.conf'))
        if len(matches) != 1:
            raise RuntimeError('File di calibrazione raccomandato non riconosciuto.')
        values, count = parse_result(matches[0])
        result = {'session': token, 'values': values, 'samples': count, 'device': dev['id']}
        atomic(folder / 'result.json', json.dumps(result).encode())
    finally:
        if proc is not None and proc.poll() is None:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(proc.pid, signal.SIGKILL)
            proc.wait(timeout=5)
        try:
            if stopped:
                service('start', dev['unit'])
                if not active(dev['unit']):
                    raise RuntimeError('IPTSD non è ripartito: avviare il servizio manualmente o riavviare il sistema.')
        finally:
            for sig, handler in old_handlers.items():
                signal.signal(sig, handler)
    emit('result', **result)

def old_config():
    if CONFIG.is_symlink():
        raise RuntimeError('Il file di configurazione è un collegamento simbolico: operazione rifiutata.')
    if CONFIG.exists() and not CONFIG.is_file():
        raise RuntimeError('Percorso configurazione inatteso.')
    return CONFIG.read_bytes() if CONFIG.exists() else None

def put_config(data):
    if data is None:
        if CONFIG.exists():
            if CONFIG.is_symlink():
                raise RuntimeError('Collegamento simbolico inatteso.')
            CONFIG.unlink()
    else:
        atomic(CONFIG, data)

def transact(data):
    dev = device()
    if not active(dev['unit']):
        raise RuntimeError('Servizio IPTSD non attivo: nessuna modifica.')
    old = old_config()
    put_config(data)
    try:
        service('restart', dev['unit'])
        time.sleep(0.75)
        if not active(dev['unit']):
            raise RuntimeError('IPTSD non ha accettato la nuova configurazione.')
    except Exception:
        put_config(old)
        with contextlib.suppress(Exception):
            service('restart', dev['unit'])
        raise
    return old

def apply(token):
    if not re.fullmatch(r'[a-f0-9]{32}', token):
        raise ValueError('Sessione non valida.')
    result = json.loads((STATE / 'sessions' / token / 'result.json').read_text())
    values = validate(result['values'])
    if result.get('device') != '045E:0C77' or result.get('samples', 0) < 100:
        raise ValueError('Misure non valide.')
    text = '# Managed by Surface Touchpad; measured with iptsd-calibrate.\n[Device]\nVendor = 0x045E\nProduct = 0x0C77\n\n[Contacts]\n'
    text += ''.join(f'{key} = {values[key]:.3f}\n' for key in KEYS)
    previous = old_config()
    trusted_dir(STATE)
    atomic(STATE / 'previous.json', json.dumps({'content': previous.decode() if previous is not None else None}).encode())
    transact(text.encode())
    emit('applied', message='Calibrazione applicata. IPTSD è attivo.', values=values)

def restore():
    path = STATE / 'previous.json'
    if not path.is_file():
        raise RuntimeError('Non esiste una configurazione precedente salvata da questa app.')
    data = json.loads(path.read_text())['content']
    transact(data.encode() if data is not None else None)
    path.unlink()
    emit('restored', message='Configurazione precedente ripristinata.')

def status():
    try:
        dev = device()
        emit('status', device=dev, active=active(dev['unit']), calibrator=CALIBRATOR.is_file(),
             configured=CONFIG.is_file())
    except Exception as e:
        emit('status', device=None, active=False, calibrator=CALIBRATOR.is_file(), message=str(e))

def main():
    args = sys.argv[1:]
    if args == ['status']:
        status()
        return
    if os.geteuid() != 0:
        raise RuntimeError('È richiesta l’autenticazione amministratore tramite Polkit.')
    trusted_dir(STATE)
    with (STATE / 'operation.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError('Un’altra operazione di calibrazione è già in corso.')
        if args == ['calibrate']:
            calibrate()
        elif len(args) == 2 and args[0] == 'apply':
            apply(args[1])
        elif args == ['restore']:
            restore()
        else:
            raise ValueError('Operazione non ammessa.')

if __name__ == '__main__':
    try:
        main()
    except BrokenPipeError:
        sys.exit(1)
    except Exception as e:
        try:
            emit('error', message=str(e))
        except BrokenPipeError:
            pass
        sys.exit(1)
