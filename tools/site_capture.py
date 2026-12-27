"""Cattura e approvazione delle schermate della release, indipendenti da GitCode."""
import argparse
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import zlib

ROOT = Path(__file__).resolve().parents[1]
STAMP = ROOT / 'images/screenshots-release.json'
CONFIG = ROOT / 'tools/site_capture.json'
EXTENSIONS = {'.rs', '.js', '.ts', '.tsx', '.jsx', '.svelte', '.html', '.css', '.scss', '.qml', '.ui', '.py', '.json', '.c', '.cpp', '.h', '.hpp', '.sh'}
SKIP = {'sito.json', 'adl.json', 'package-lock.json', 'Cargo.lock'}


def git(*args, input=None):
    result = subprocess.run(['git', *args], cwd=ROOT, input=input, text=True, capture_output=True)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or 'Comando Git non riuscito')
    return result.stdout.strip()


def read_json(path, default=None):
    return json.loads(path.read_text(encoding='utf-8-sig')) if path.is_file() else default


def source_file(name):
    return (Path(name).suffix.lower() in EXTENSIONS and Path(name).name not in SKIP
            and not name.startswith(('tools/', 'images/', '.github/', 'docs/', 'target/')))


def source_state():
    files = [p for p in git('ls-files', '--cached', '--others', '--exclude-standard', '-z').split('\0') if p and source_file(p)]
    files += ['tools/site_capture.json'] if CONFIG.is_file() else []
    state = []
    for name in sorted(set(files)):
        path = ROOT / name
        if path.is_symlink():
            raise RuntimeError('Sorgente collegato non consentito: ' + name)
        if path.is_file():
            state.append((name, hashlib.sha256(path.read_bytes()).hexdigest()))
    return hashlib.sha256(json.dumps(state).encode()).hexdigest(), files


def version():
    for filename in ['src-tauri/tauri.conf.json', 'Cargo.toml', 'src-tauri/Cargo.toml', 'package.json']:
        path = ROOT / filename
        if not path.is_file():
            continue
        text = path.read_text(encoding='utf-8-sig')
        if filename.endswith('.json'):
            value = json.loads(text).get('version')
        else:
            section = re.search(r'^\[(?:workspace\.package|package)\]\s*\n(.*?)(?=^\[|\Z)', text, re.M | re.S)
            match = re.search(r'^version\s*=\s*"([^"]+)"', section[1], re.M) if section else None
            value = match[1] if match else None
        if value:
            return value
    if (ROOT / 'VERSION').is_file():
        return (ROOT / 'VERSION').read_text().strip()
    if (ROOT / 'cfs.py').is_file():
        found = re.search(r'^# version = "([^"]+)"', (ROOT / 'cfs.py').read_text(encoding='utf-8'), re.M)
        if found: return found[1]
    return str(read_json(ROOT / 'sito.json', {}).get('versione') or '')


def check():
    saved = read_json(STAMP, {})
    digest, _ = source_state()
    if saved.get('source_fingerprint') != digest or saved.get('version') != version():
        raise RuntimeError('Schermate da aggiornare per questa versione. Eseguire python tools/site_capture.py capture prima di commit, tag e release; poi includere immagini e manifesto nel commit.')
    for name, expected in saved.get('hashes', {}).items():
        path = ROOT / name
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise RuntimeError('Schermata modificata dopo l\u2019approvazione: ' + name)
    if not saved.get('hashes'):
        raise RuntimeError('Nessuna schermata approvata per questa versione')


def pre_push():
    # Il controllo non modifica commit o riferimenti durante un push.
    needed = False
    head = git('rev-parse', 'HEAD')
    for line in sys.stdin.read().splitlines():
        local_ref, local_sha, _, remote_sha = line.split()
        if not local_ref.startswith('refs/heads/') or set(local_sha) == {'0'}:
            continue
        if local_sha != head:
            raise RuntimeError('Pubblicare il ramo corrente per controllare le schermate della sua build')
        if set(remote_sha) == {'0'}:
            needed = True
        else:
            names = git('diff', '--name-only', remote_sha, local_sha).splitlines()
            needed |= any(source_file(name) or (name == 'tools/site_capture.json' and STAMP.is_file()) for name in names)
    if needed:
        check()


def install_hook():
    directory = Path(git('rev-parse', '--git-path', 'hooks'))
    if not directory.is_absolute():
        directory = ROOT / directory
    custom = git('config', '--get', 'core.hooksPath') if subprocess.run(['git', 'config', '--get', 'core.hooksPath'], cwd=ROOT, capture_output=True).returncode == 0 else ''
    if custom:
        directory = Path(custom)
        if not directory.is_absolute():
            directory = ROOT / directory
    hook = directory / 'pre-push'
    marker = '# ADL-SITE-CAPTURE v1'
    if hook.exists() and marker not in hook.read_text(encoding='utf-8-sig'):
        raise RuntimeError('Esiste gi\u00e0 un hook pre-push: collegare il controllo senza sostituire l\u2019hook esistente')
    directory.mkdir(parents=True, exist_ok=True)
    hook.write_text('#!/bin/sh\n' + marker + '\nexec python tools/site_capture.py pre-push "$@"\n', encoding='utf-8', newline='\n')
    hook.chmod(0o755)
    print('Controllo schermate collegato al push di questo checkout.')


def launch_command(executable):
    config = read_json(CONFIG, {})
    if config.get('blocked_reason'):
        raise RuntimeError(config['blocked_reason'])
    if executable:
        command = [str(Path(executable).resolve())]
    else:
        command = config.get('launch') or read_json(ROOT / '.gitcode/capture-plan.json', {}).get('launch')
    if command:
        return command, config
    # Considera solo binari di release del progetto, mai copie installate o installer.
    candidates = []
    for directory in ['target/release', 'src-tauri/target/release']:
        for path in (ROOT / directory).glob('*.exe'):
            if not any(word in path.stem.lower() for word in ['setup', 'install', 'unins']):
                candidates.append(path)
    if len(candidates) != 1:
        raise RuntimeError('Impostare launch in tools/site_capture.json oppure --executable con il binario appena compilato. Per plugin e firmware indicare una procedura di cattura del loro host.')
    return [str(candidates[0])], config


def capture_window(hwnd, destination, minimum=(320, 200)):
    user, gdi = ctypes.windll.user32, ctypes.windll.gdi32
    user.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    user.GetDC.argtypes = [wintypes.HWND]
    user.GetDC.restype = ctypes.c_void_p
    user.PrintWindow.argtypes = [wintypes.HWND, ctypes.c_void_p, wintypes.UINT]
    user.ReleaseDC.argtypes = [wintypes.HWND, ctypes.c_void_p]
    gdi.CreateCompatibleDC.argtypes = [ctypes.c_void_p]
    gdi.CreateCompatibleDC.restype = ctypes.c_void_p
    gdi.CreateDIBSection.argtypes = [ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT, ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p, wintypes.DWORD]
    gdi.CreateDIBSection.restype = ctypes.c_void_p
    gdi.SelectObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    gdi.SelectObject.restype = ctypes.c_void_p
    gdi.DeleteObject.argtypes = [ctypes.c_void_p]
    gdi.DeleteDC.argtypes = [ctypes.c_void_p]
    rectangle = wintypes.RECT()
    if not user.GetClientRect(hwnd, ctypes.byref(rectangle)):
        raise RuntimeError('Area della finestra non leggibile')
    width, height = rectangle.right, rectangle.bottom
    if width < minimum[0] or height < minimum[1] or width * height > 40_000_000:
        raise RuntimeError('Misure della finestra non valide')
    header = struct.pack('<IiiHHIIiiII', 40, width, -height, 1, 32, 0, width * height * 4, 0, 0, 0, 0)
    info = ctypes.create_string_buffer(header + b'\0' * 12)
    bits = ctypes.c_void_p()
    dc = user.GetDC(hwnd)
    memory = gdi.CreateCompatibleDC(ctypes.c_void_p(dc))
    bitmap = gdi.CreateDIBSection(ctypes.c_void_p(dc), info, 0, ctypes.byref(bits), None, 0)
    if not dc or not memory or not bitmap:
        raise RuntimeError('Impossibile creare la superficie di cattura')
    old = gdi.SelectObject(ctypes.c_void_p(memory), ctypes.c_void_p(bitmap))
    try:
        if not user.PrintWindow(hwnd, ctypes.c_void_p(memory), 3):
            raise RuntimeError('La finestra non permette la cattura')
        pixels = ctypes.string_at(bits, width * height * 4)
        # Rifiuta una superficie vuota anzich\u00e9 pubblicare un rettangolo nero.
        if len(set(pixels[::97])) < 8:
            raise RuntimeError('La cattura \u00e8 vuota o non contiene un\u2019interfaccia leggibile')
        rgb = bytearray(width * height * 3)
        rgb[0::3], rgb[1::3], rgb[2::3] = pixels[2::4], pixels[1::4], pixels[0::4]
        scanlines = bytearray()
        for y in range(height):
            scanlines.append(0)
            scanlines.extend(rgb[y * width * 3:(y + 1) * width * 3])
        def chunk(name, data):
            return struct.pack('>I', len(data)) + name + data + struct.pack('>I', zlib.crc32(name + data) & 0xffffffff)
        destination.write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(bytes(scanlines))) + chunk(b'IEND', b''))
    finally:
        gdi.SelectObject(ctypes.c_void_p(memory), ctypes.c_void_p(old))
        gdi.DeleteObject(ctypes.c_void_p(bitmap))
        gdi.DeleteDC(ctypes.c_void_p(memory))
        user.ReleaseDC(hwnd, ctypes.c_void_p(dc))


def review(files):
    import tkinter as tk
    from tkinter import messagebox
    window = tk.Tk()
    window.title('Schermate della nuova versione: selezione e approvazione')
    window.geometry('1000x720')
    selected = [tk.BooleanVar(value=True) for _ in files]
    canvas = tk.Canvas(window)
    scrollbar = tk.Scrollbar(window, command=canvas.yview)
    frame = tk.Frame(canvas)
    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.create_window((0, 0), window=frame, anchor='nw')
    canvas.pack(side='left', fill='both', expand=True)
    scrollbar.pack(side='right', fill='y')
    photos = []
    for i, file in enumerate(files):
        image = tk.PhotoImage(file=str(file))
        scale = max(1, (image.width() + 419) // 420, (image.height() + 279) // 280)
        image = image.subsample(scale, scale)
        photos.append(image)
        tile = tk.Frame(frame, padx=10, pady=10)
        tile.grid(row=i // 2, column=i % 2, sticky='n')
        tk.Label(tile, image=image).pack()
        tk.Checkbutton(tile, text=f'Pubblica schermata {i + 1}', variable=selected[i]).pack()
    approved = []
    def accept():
        chosen = [f for f, value in zip(files, selected) if value.get()]
        if not chosen:
            messagebox.showerror('Nessuna schermata', 'Seleziona almeno una schermata oppure annulla.')
            return
        approved.extend(chosen)
        window.destroy()
    tk.Button(frame, text='Approva le schermate selezionate', command=accept).grid(row=(len(files) + 1) // 2, columnspan=2, pady=20)
    frame.update_idletasks()
    canvas.configure(scrollregion=canvas.bbox('all'))
    window.mainloop()
    if not approved:
        raise RuntimeError('Cattura annullata: immagini precedenti conservate')
    return approved


def capture(executable):
    if read_json(CONFIG, {}).get('external_capture'):
        if read_json(CONFIG, {})['external_capture'].get('adapter', '').startswith('k1c-'):
            import site_capture_device
            return site_capture_device.capture()
        import site_capture_external
        return site_capture_external.capture(executable)
    if sys.platform != 'win32':
        raise RuntimeError('La cattura delle finestre richiede Windows con una sessione desktop aperta')
    command, config = launch_command(executable)
    binary = Path(command[0])
    if not binary.is_absolute():
        binary = ROOT / binary
    if not binary.is_file() or binary.suffix.lower() != '.exe' or not binary.resolve().is_relative_to(ROOT):
        raise RuntimeError('La cattura deve usare un eseguibile di release dentro questo progetto')
    fingerprint, sources = source_state()
    newest = max(((ROOT / name).stat().st_mtime for name in sources if source_file(name) and (ROOT / name).is_file()), default=0)
    if binary.stat().st_mtime < newest:
        raise RuntimeError('Il binario precede le ultime modifiche: compilare prima della cattura')
    user = ctypes.windll.user32
    user.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    user.SetForegroundWindow.argtypes = [wintypes.HWND]
    user.IsWindowVisible.argtypes = [wintypes.HWND]
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        pass
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user.EnumWindows.argtypes = [callback_type, wintypes.LPARAM]
    with tempfile.TemporaryDirectory(prefix='adl-shots-') as temporary:
        directory = Path(temporary)
        ack = directory / 'ack.txt'
        environment = dict(os.environ, GITCODE_AUTOSHOT='1', GITCODE_AUTOSHOT_ACK=str(ack))
        environment.update({str(key): str(value) for key, value in config.get('environment', {}).items()})
        process = subprocess.Popen([str(binary), *command[1:]], cwd=ROOT, env=environment, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        files, markers, finished = [], set(), False
        started = last = time.monotonic()
        try:
            while time.monotonic() - started < int(config.get('timeout_seconds', 300)):
                windows = []
                @callback_type
                def visit(hwnd, _):
                    owner = wintypes.DWORD()
                    user.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
                    if owner.value == process.pid:
                        title = ctypes.create_unicode_buffer(1024)
                        user.GetWindowTextW(hwnd, title, len(title))
                        windows.append((hwnd, title.value))
                    return True
                user.EnumWindows(visit, 0)
                for hwnd, title in windows:
                    if title == 'SHOT:DONE':
                        finished = True
                        break
                    if re.match(r'^SHOT:\d+:', title) and title not in markers:
                        if int(title.split(':')[1]) != len(files) + 1:
                            raise RuntimeError('Il giro ha saltato una schermata: cattura interrotta')
                        if not user.IsWindowVisible(hwnd):
                            raise RuntimeError('La vista dichiarata è nascosta: usare una procedura specifica, senza catturare il desktop')
                        user.ShowWindow(hwnd, 9)
                        user.SetForegroundWindow(hwnd)
                        time.sleep(0.7)
                        current = ctypes.create_unicode_buffer(1024)
                        user.GetWindowTextW(hwnd, current, len(current))
                        if current.value != title:
                            raise RuntimeError('Il giro avanza senza attendere la cattura: aggiornare la procedura del progetto')
                        destination = directory / f'{len(files) + 1:02}.png'
                        capture_window(hwnd, destination)
                        user.GetWindowTextW(hwnd, current, len(current))
                        if current.value != title:
                            raise RuntimeError('La vista cambia prima del termine dello scatto: cattura interrotta')
                        files.append(destination)
                        markers.add(title)
                        ack.write_text(title, encoding='utf-8')
                        last = time.monotonic()
                if finished:
                    break
                if process.poll() is not None or time.monotonic() - last > 45:
                    raise RuntimeError('Il programma non ha completato un giro di schermate. Serve una procedura esterna specifica per questa interfaccia o per il suo host; immagini precedenti conservate.')
                time.sleep(0.1)
            if not finished or not files:
                raise RuntimeError('Giro incompleto: immagini precedenti conservate')
        finally:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=10)
        publish(files, fingerprint, binary)


def refresh_media(site, names, approval_hash):
    presentation = site.get('presentazione')
    if isinstance(presentation, dict):
        media = []
        for item in presentation.get('media', []):
            path = str(item.get('percorso', ''))
            if not path.startswith('images/screenshots/'):
                media.append(item)
                continue
            if item.get('stato') == 'obsoleto' or item.get('motivo') == 'non_approvato':
                continue
            if item.get('ruolo') == 'hero_ui':
                path = names[0]
                item['alt'] = 'Interfaccia del software'
                item['didascalia'] = ''
            if path not in names:
                continue
            item['percorso'] = path
            item['fonte'] = dict(item.get('fonte', {}), origine='set_approvato', file_origine=path,
                                 percorso=path, nel_set_approvato=True, set_approvato_sha256=approval_hash,
                                 sha256=hashlib.sha256((ROOT / path).read_bytes()).hexdigest())
            media.append(item)
        if 'media' in presentation:
            presentation['media'] = media
        for key, path in presentation.get('riferimenti_media', {}).items():
            if isinstance(path, str) and path.startswith('images/screenshots/'):
                presentation['riferimenti_media'][key] = names[0]
    # Anche la documentazione incorporata può contenere la vecchia galleria.
    def update(value):
        if isinstance(value, str):
            return re.sub(r'(^## (?:Schermate|Screenshots?)\b[^\n]*\n).*?(?=^## |\Z)',
                          lambda m: m[1] + '\n' + '\n\n'.join(f'![Schermata {i}]({name})' for i, name in enumerate(names, 1)) + '\n\n',
                          value, flags=re.M | re.S | re.I)
        if isinstance(value, dict):
            return {key: update(item) for key, item in value.items()}
        if isinstance(value, list):
            return [update(item) for item in value]
        return value
    return update(site)


def publish(files, fingerprint, binary=None, context=None):
    chosen = review(files)
    previous = read_json(ROOT / 'sito.json', {})
    old_cover = ROOT / str(previous.get('copertina') or 'images/cover.png')
    if not old_cover.resolve().is_relative_to(ROOT):
        raise RuntimeError('La copertina esce dal progetto')
    replace_cover = old_cover.is_file() and any((ROOT / x).is_file() and (ROOT / x).read_bytes() == old_cover.read_bytes() for x in previous.get('screenshot', []))
    if source_state()[0] != fingerprint:
        raise RuntimeError('I sorgenti sono cambiati durante la cattura: ripetere dopo la compilazione')
    destination = ROOT / 'images/screenshots'
    destination.mkdir(parents=True, exist_ok=True)
    if destination.is_symlink():
        raise RuntimeError('La cartella delle schermate non pu\u00f2 essere un collegamento')
    if not destination.resolve().is_relative_to(ROOT):
        raise RuntimeError('La cartella delle schermate esce dal progetto')
    for old in destination.glob('*.png'):
        old.unlink()
    names = []
    for i, file in enumerate(chosen, 1):
        name = f'images/screenshots/{i:02}.png'
        shutil.copyfile(file, ROOT / name)
        names.append(name)
    site = read_json(ROOT / 'sito.json', {})
    cover = site.get('copertina')
    if not cover or not (ROOT / cover).is_file() or replace_cover:
        cover = 'images/cover.png'
        shutil.copyfile(ROOT / names[0], ROOT / cover)
    site['screenshot'], site['copertina'] = names, cover
    if version():
        site['versione'] = version()
    readme = ROOT / 'README.md'
    if readme.is_file():
        text = readme.read_text(encoding='utf-8-sig')
        section = '## Schermate\n\n' + '\n\n'.join(f'![Schermata {i}]({name})' for i, name in enumerate(names, 1)) + '\n\n'
        updated, count = re.subn(r'^## (?:Schermate|Screenshots?)\b[^\n]*\n.*?(?=^## |\Z)', lambda _: section, text, count=1, flags=re.M | re.S | re.I)
        if count:
            readme.write_text(updated.rstrip() + '\n', encoding='utf-8')
    paths = [cover, *names]
    hashes = {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in paths}
    approved = int(time.time() * 1000)
    (ROOT / 'images/screenshots-approved.json').write_text(json.dumps({'schema': 1, 'approved_at': approved, 'order': [Path(name).name for name in names], 'cover': cover, 'hashes': hashes}, indent=2) + '\n', encoding='utf-8')
    site = refresh_media(site, names, hashlib.sha256((ROOT / 'images/screenshots-approved.json').read_bytes()).hexdigest())
    (ROOT / 'sito.json').write_text(json.dumps(site, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    STAMP.write_text(json.dumps({'schema': 1, 'version': version(), 'source_commit': git('rev-parse', 'HEAD'), 'source_fingerprint': fingerprint, 'captured_at': approved, 'binary_sha256': hashlib.sha256(binary.read_bytes()).hexdigest() if binary else None, 'capture_context': context, 'hashes': hashes}, indent=2) + '\n', encoding='utf-8')
    print(f'{len(names)} schermate approvate per la versione {version()}. Includere images/ e sito.json nel commit della release.')


def record_approved():
    approved = read_json(ROOT / 'images/screenshots-approved.json', {})
    if time.time() * 1000 - approved.get('approved_at', 0) > 300_000:
        raise RuntimeError('Registrare solo il set appena approvato nella cattura corrente')
    for name, digest in approved.get('hashes', {}).items():
        path = (ROOT / name).resolve()
        if not path.is_relative_to(ROOT) or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise RuntimeError('Set approvato incoerente: ' + name)
    if not approved.get('hashes'):
        raise RuntimeError('Nessuna immagine approvata')
    STAMP.write_text(json.dumps({'schema': 1, 'version': version(), 'source_commit': git('rev-parse', 'HEAD'), 'source_fingerprint': source_state()[0], 'captured_at': approved['approved_at'], 'hashes': approved['hashes']}, indent=2) + '\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['capture', 'check', 'install-hook', 'pre-push', 'record-approved', 'mark'])
    parser.add_argument('--executable')
    parser.add_argument('--label')
    parser.add_argument('--rect', type=float, nargs=4)
    parser.add_argument('--window-id', type=int)
    parser.add_argument('hook_args', nargs='*')
    args = parser.parse_args()
    if args.action == 'mark':
        import site_capture_external
        site_capture_external.mark(args.label, args.rect, args.window_id)
    elif args.action == 'capture':
        capture(args.executable)
    elif args.action == 'check':
        check()
    elif args.action == 'install-hook':
        install_hook()
    elif args.action == 'record-approved':
        record_approved()
    else:
        pre_push()


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
