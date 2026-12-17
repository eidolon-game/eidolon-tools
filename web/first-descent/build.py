"""Build the one allowed static file. Run from any working directory."""
from pathlib import Path
import base64
import hashlib
import re

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'dist'


def read(path):
    item = ROOT / path
    if item.resolve() != item or not item.is_file():
        raise ValueError(f'Unexpected file {path}')
    return item.read_bytes()


def render():
    html = read('src/page.html').decode()
    for part in ('style.css', 'world.js', 'art.js', 'ui.js'):
        marker = '/*' + part.split('.')[0].upper() + '*/'
        if html.count(marker) != 1:
            raise ValueError(marker)
        html = html.replace(marker, read('src/' + part).decode())
    for name in ('title', 'depth', 'stone'):
        data = read(f'assets/{name}.webp')
        if data[:4] != b'RIFF' or data[8:12] != b'WEBP':
            raise ValueError(name)
        html = html.replace(f'@@{name}@@', base64.b64encode(data).decode())
    if '@@' in html or re.search(r'https?://(?!www.w3.org/2000/svg)|sourceMappingURL|fetch\(|WebSocket|XMLHttpRequest', html, re.I):
        raise ValueError('External reference or unresolved placeholder')
    output = html.encode()
    if len(output) > 1_200_000:
        raise ValueError('1.2 MB budget exceeded')
    return output


def build():
    data = render()
    if OUT.is_symlink():
        raise ValueError('Invalid dist')
    OUT.mkdir(exist_ok=True)
    file = OUT / 'index.html'
    for item in OUT.iterdir():
        if item != file or item.is_symlink() or not item.is_file() or item.stat().st_nlink != 1:
            raise ValueError(f'Unexpected output {item}')
    file.write_bytes(data)
    print(f'{hashlib.sha256(data).hexdigest()}  dist/index.html  {len(data)} bytes')


if __name__ == '__main__':
    build()
