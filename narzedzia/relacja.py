"""Relacja na Instagram (1080x1920) z gotowej grafiki 1080x1350: ta sama grafika, a nad nia nazwa dzialu.

Uzycie: relacja.py <grafika.png> <dzial>   rysuje <grafika>-relacja.png
"""
import pathlib, subprocess, sys, tempfile

import grafiki_telegram as g


def rysuj(plik, dzial):
    plik = pathlib.Path(plik).resolve()
    cel = plik.with_name(plik.stem + '-relacja.png')
    # gorne 250 i dolne 300 punktow zaslania sama aplikacja, dlatego grafika stoi w srodku
    kod = (f'<!doctype html><html><meta charset="utf-8"><style>{g.CSS}html,body{{width:1080px;height:1920px;margin:0;padding:0;background:#000;overflow:hidden;display:block}}'
           f'.dz{{position:absolute;left:72px;top:226px;background:#0A84FF;color:#fff;font-family:IS;font-size:34px;font-weight:700;border-radius:99px;padding:10px 30px}}img{{position:absolute;left:0;top:270px;width:1080px;height:1350px}}</style>'
           f'<body><img src="file://{plik}"><div class="dz">{g.esc(dzial)}</div></body></html>')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        f = pathlib.Path(t) / 'r.html'
        f.write_text(kod, encoding='utf8')
        cel.unlink(missing_ok=True)
        op = [o for o in g.OPCJE if not o.startswith('--window-size')]
        subprocess.run([g.CHROME, *op, '--window-size=1080,1920', '--allow-file-access-from-files', f'--user-data-dir={t}/p', f'--screenshot={cel}', f'file://{f}'], capture_output=True, timeout=60)
    if not cel.exists() or cel.read_bytes()[16:24] != (1080).to_bytes(4, 'big') + (1920).to_bytes(4, 'big'):
        raise ValueError('nie powstala grafika relacji')
    return cel


if __name__ == '__main__':
    print(rysuj(sys.argv[1], sys.argv[2]))
