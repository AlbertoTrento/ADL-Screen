"""Acquisisce il display fisico o l'output reale del menu ADL Script tramite SSH."""
import base64
import getpass
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import tempfile
import zlib
import zipfile
import site_capture as core


def read_device(config):
    password = os.environ.get('ADL_CAPTURE_SSH_PASSWORD') or getpass.getpass('Password SSH della K1C: ')
    request = dict(host=config['host'], adapter=config['adapter'], password=password)
    result = subprocess.run(['node', str(Path(__file__).with_suffix('.cjs'))], input=json.dumps(request), text=True, encoding='utf-8', capture_output=True, timeout=30)
    if result.returncode: raise RuntimeError(result.stderr.strip() or 'Lettura SSH non riuscita')
    return json.loads(result.stdout)


def png_display(data, destination):
    pixels=base64.b64decode(data['pixels']); width,height,stride=data['width'],data['height'],data['stride']
    if len(set(pixels[::97]))<4: raise RuntimeError('Display in riposo o uniforme: nessuna immagine sostituita')
    # Il pannello fisico 480x800 è ruotato: ricompone esattamente i suoi pixel a 800x480.
    rows=[]
    for y in range(width):
        row=bytearray(b'\0')
        for x in range(height):
            offset=x*stride+(width-1-y)*4
            row.extend(pixels[offset:offset+3][::-1])
        rows.append(row)
    def chunk(name, body): return struct.pack('>I',len(body))+name+body+struct.pack('>I',zlib.crc32(name+body)&0xffffffff)
    destination.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',height,width,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(rows),6))+chunk(b'IEND',b''))


def capture():
    config=core.read_json(core.CONFIG)['external_capture']; fingerprint,_=core.source_state()
    data=read_device(config)
    with tempfile.TemporaryDirectory(prefix='adl-device-shots-') as tmp:
        image=Path(tmp)/'01.png'
        if config['adapter']=='k1c-display':
            tag=data['release']['version']
            changed=core.git('diff','--name-only',tag).splitlines()
            if any(core.source_file(name) for name in changed): raise RuntimeError('La versione installata del display non corrisponde ai sorgenti correnti')
            cache=core.ROOT/'target/site-capture-artifacts'/tag; cache.mkdir(parents=True,exist_ok=True)
            asset=cache/'powerscreen-k1c.zip'
            if not asset.exists(): subprocess.run(['gh','release','download',tag,'--repo','AlbertoTrento/ADL-Screen','--pattern',asset.name,'--dir',str(cache)],check=True)
            with zipfile.ZipFile(asset) as archive:
                names=[n for n in archive.namelist() if n.rstrip('/').split('/')[-1]=='powerscreen']
                if len(names)!=1 or hashlib.sha256(archive.read(names[0])).hexdigest()!=data['binary_sha256']: raise RuntimeError('Il display installato non coincide con il pacchetto della release')
            png_display(data,image)
            context={'adapter':config['adapter'],'release_ref':tag,'binary_sha256':data['binary_sha256']}
        else:
            changed=core.git('diff','--name-only',data['source_commit']).splitlines()
            if any(core.source_file(name) for name in changed): raise RuntimeError('ADL Script installato non corrisponde ai sorgenti correnti')
            import tkinter as tk
            output=re.sub(r'\x1b\[[0-9;]*[A-Za-z]','',data['output']).strip('\n')
            if 'ADL SCRIPT FOR CREALITY' not in output: raise RuntimeError('Menu reale non ricevuto')
            window=tk.Tk(); window.title('ADL Script — output del menu installato')
            label=tk.Label(window,text=output,font=('Consolas',14),background='#101820',foreground='#e8f3f5',justify='left',padx=24,pady=20)
            label.pack(); window.update(); window.after(800,window.quit);window.mainloop()
            hwnd=window.winfo_id(); hwnd=__import__('ctypes').windll.user32.GetParent(hwnd) or hwnd
            core.capture_window(hwnd,image); window.destroy()
            context={'adapter':config['adapter'],'installed_source_commit':data['source_commit'],'output_sha256':hashlib.sha256(data['output'].encode()).hexdigest()}
        core.publish([image],fingerprint,context=context)
