#!/usr/bin/env python3
"""Patch only reset pin ownership and regulator startup delay in an existing DTB."""
from pathlib import Path
import struct, subprocess, sys, shutil


def read_tree(path):
    blob = Path(path).read_bytes()
    if len(blob) < 40:
        raise ValueError('DTB troppo corto')
    magic, total, off_struct, off_strings, off_reserve, version, last, cpu, sz_strings, sz_struct = struct.unpack_from('>10I', blob)
    if magic != 0xd00dfeed or version < 17 or last > 17 or total > len(blob):
        raise ValueError('Header DTB non supportato')
    if off_struct + sz_struct > total or off_strings + sz_strings > total:
        raise ValueError('DTB fuori limite')
    strings = blob[off_strings:off_strings+sz_strings]
    def cstring(data, start):
        end = data.index(b'\0', start)
        return data[start:end].decode(), end+1
    nodes, props, stack = set(), {}, []
    p, end = off_struct, off_struct+sz_struct
    while p < end:
        token, = struct.unpack_from('>I', blob, p); p += 4
        if token == 1:
            name, p = cstring(blob, p); p = (p+3)&~3
            stack.append(name)
            nodes.add('/'+'/'.join(stack[1:]))
        elif token == 2:
            stack.pop()
        elif token == 3:
            length, nameoff = struct.unpack_from('>II', blob, p); p += 8
            if p+length > end or nameoff >= len(strings):
                raise ValueError('Proprieta DTB non valida')
            name, _ = cstring(strings, nameoff)
            key = ('/'+'/'.join(stack[1:]), name)
            if key in props:
                raise ValueError('Proprieta duplicata')
            props[key] = blob[p:p+length]; p = (p+length+3)&~3
        elif token == 4:
            continue
        elif token == 9:
            if stack:
                raise ValueError('Nodi DTB non bilanciati')
            break
        else:
            raise ValueError('Token DTB non valido')
    else:
        raise ValueError('DTB privo di terminatore')
    reserve = []
    p = off_reserve
    while True:
        if p+16 > total:
            raise ValueError('Riserva memoria non valida')
        address, size = struct.unpack_from('>QQ', blob, p); p += 16
        reserve.append((address, size))
        if not address and not size:
            break
    return nodes, props, tuple(reserve), cpu


def cells(data):
    if len(data)%4:
        raise ValueError('Celle DTB non valide')
    return struct.unpack('>'+str(len(data)//4)+'I', data)


def plan(path):
    tree = read_tree(path)
    props = tree[1]
    if b'microsoft,romulus13' not in props[('/', 'compatible')].split(b'\0'):
        raise ValueError('Questa prova richiede Surface Laptop 7 Romulus13')
    tp = '/soc@0/geniqup@8c0000/spi@88c000/touchpad@0'
    if props[(tp,'pinctrl-names')] != b'active\0reset\0':
        raise ValueError('Nomi pinctrl inattesi')
    if props[(tp,'compatible')] != b'hid-over-spi\0':
        raise ValueError('Compatibile touchpad inatteso')
    handles = {cells(v)[0]: node for (node, key), v in props.items() if key == 'phandle'}
    def resolve(key):
        values = cells(props[(tp,key)])
        if len(values) != 1:
            raise ValueError('Riferimento DT inatteso: '+key)
        return handles[values[0]]
    states = [resolve('pinctrl-0'),resolve('pinctrl-1')]
    if states[0] == states[1]:
        raise ValueError('Stati reset non distinti')
    changes = {}
    for i, node in enumerate(states):
        if props[(node,'pins')] != b'gpio65\0gpio120\0':
            raise ValueError('La configurazione di reset non corrisponde a quella analizzata')
        if (node, 'output-high' if i == 0 else 'output-low') not in props:
            raise ValueError('Polarita del reset inattesa')
        changes[(node,'pins')] = b'gpio120\0'
    reg = resolve('vdd-supply')
    gpio = cells(props[(reg,'gpio')])
    if len(gpio) != 3 or gpio[1:] != (65,0) or (reg,'enable-active-high') not in props:
        raise ValueError('Regolatore diverso da GPIO65 attivo alto')
    if handles[gpio[0]] != '/soc@0/pinctrl@f100000':
        raise ValueError('Controller GPIO inatteso')
    if cells(props[(reg,'startup-delay-us')]) != (100000,):
        raise ValueError('Ritardo originale inatteso')
    changes[(reg,'startup-delay-us')] = struct.pack('>I',1000000)
    return tree, changes


def patch(source, target):
    source, target = Path(source), Path(target)
    if source.resolve() == target.resolve() or target.exists():
        raise ValueError('Destinazione gia esistente o uguale alla sorgente')
    if not shutil.which('fdtput'):
        raise ValueError('Manca fdtput (pacchetto device-tree-compiler)')
    before, changes = plan(source)
    shutil.copyfile(source,target)
    try:
        for (node, key), value in changes.items():
            cmd = ['fdtput','-t','s',str(target),node,key,'gpio120'] if key == 'pins' else ['fdtput','-t','u',str(target),node,key,'1000000']
            subprocess.run(cmd, check=True)
        after = read_tree(target)
        expected = dict(before[1]); expected.update(changes)
        if after[0] != before[0] or after[1] != expected or after[2:] != before[2:]:
            raise ValueError('Il DTB ha modifiche estranee alle tre proprieta previste')
    except BaseException:
        target.unlink(missing_ok=True)
        raise
    print('DTB verificato: solo due proprieta pins e il ritardo del regolatore modificati.')
    for node,key in changes:
        print(node+': '+key)

if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('Uso: patch_dtb.py ORIGINALE.dtb NUOVO.dtb')
    try:
        patch(*sys.argv[1:])
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as e:
        raise SystemExit(str(e))
