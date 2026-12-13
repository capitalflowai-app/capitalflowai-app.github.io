#!/usr/bin/env python3
"""v572: próbny przebieg zbieracza z nagraniem — które zapytania i błędy należą do której części danych.
Użycie (osobny proces, BEZ kluczy, w kopii repozytorium): python3 naprawa_nagranie.py <katalog> <wynik.json> [plik danych,plik danych]
Trzeci argument: poprzednie wersje tych plików danych są postarzane o POSTARZ_DNI dni (tylko znaczniki czasu z ostatnich dni), żeby zbieracz zapytał źródło od
razu, a nie oddał świeżej pamięci.
Nagranie: {'rc', 's', 'ok': {część: stan}, 'errors', 'zapytania': [...], 'bledy': [...], 'ustawienia': [...]}; zdarzenia mają wspólną numerację 'i'.
Tylko odczyt: zbieracz zapisuje data/ w katalogu kopii, nic nie jest wysyłane."""
import datetime as dt
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

PROBKA = 60000      # bajtów odpowiedzi w nagraniu
TEKST = 9000        # znaków próbki po zdekodowaniu
POSTARZ_DNI = 3
CZAS = re.compile(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:\d{2})?')


def postarz(x, teraz, dni=POSTARZ_DNI):
    """Znaczniki czasu (data z godziną) z ostatnich 'dni' dni przesunięte wstecz; daty obserwacji (sam dzień) bez zmian."""
    if isinstance(x, dict):
        return {k: postarz(v, teraz, dni) for k, v in x.items()}
    if isinstance(x, list):
        return [postarz(v, teraz, dni) for v in x]
    if isinstance(x, str) and CZAS.fullmatch(x):
        t = dt.datetime.fromisoformat(x.replace('Z', '+00:00'))
        t = t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)
        if abs(teraz - t) < dt.timedelta(days=dni):
            return (t - dt.timedelta(days=dni)).isoformat()
    return x


def lancuch(klatka, plik):
    """Nazwy funkcji zbieracza od zewnętrznej do wewnętrznej."""
    out = []
    while klatka is not None:
        if klatka.f_code.co_filename == plik and klatka.f_code.co_name not in ('<module>', '<lambda>', '<genexpr>', '<listcomp>', '<dictcomp>'):
            out.append(klatka.f_code.co_name)
        klatka = klatka.f_back
    return out[::-1]


def main(kat, wynik, postarzone=()):
    os.chdir(kat)
    sys.path.insert(0, os.getcwd())
    import zbieraj_dane as zd
    plik = zd.__file__
    n, zap, bl, ust = [0], [], [], []

    def nr():
        n[0] += 1
        return n[0]

    def probka(b, naglowki):
        if (naglowki or {}).get('Content-Encoding', '').strip().lower() == 'gzip' or b[:2] == b'\x1f\x8b':
            try:
                b = zd._http_gzip.decompress(b)
            except Exception:   # noqa: BLE001
                return None
        if b[:4] in (b'PK\x03\x04', b'%PDF') or b'\x00' in b[:400]:
            return f'[plik binarny {b[:4]!r}, {len(b)} B]'
        return b.decode('utf-8', 'replace')[:TEKST]

    if postarzone:
        poprzedni = zd.previous
        zd.previous = lambda nazwa, *a, **k: (postarz(poprzedni(nazwa, *a, **k), dt.datetime.now(dt.timezone.utc)) if nazwa in postarzone else poprzedni(nazwa, *a, **k))
    stare = urllib.request.OpenerDirector.open

    def otworz(self, req, data=None, timeout=None):
        url = req if isinstance(req, str) else req.full_url
        w = {'i': nr(), 'url': url[:600], 'metoda': 'GET' if isinstance(req, str) else req.get_method(), 'fn': lancuch(sys._getframe(1), plik)}
        zap.append(w)
        t = time.monotonic()
        try:
            r = stare(self, req, data) if timeout is None else stare(self, req, data, timeout)
        except urllib.error.HTTPError as e:
            w.update(kod=e.code, adres=str(e.headers.get('Location') or '')[:300], typ=e.headers.get('Content-Type'))
            raise
        except Exception as e:
            w.update(blad=f'{type(e).__name__}: {e}'[:200])
            raise
        finally:
            w['s'] = round(time.monotonic() - t, 1)
        w.update(kod=r.status, typ=r.headers.get('Content-Type'), adres=r.geturl()[:600] if r.geturl() != url else '')
        czytaj = r.read

        def read(*a):
            b = czytaj(*a)
            if b and 'probka' not in w:
                w['b'] = len(b)
                w['probka'] = probka(b[:PROBKA] if b[:2] != b'\x1f\x8b' else b, r.headers)
            return b
        r.read = read
        return r
    urllib.request.OpenerDirector.open = otworz

    class Ok(dict):
        def __setitem__(self, k, v):
            f = sys._getframe(1)
            g = f
            while g is not None and not (g.f_code.co_name == 'main' and g.f_code.co_filename == plik):
                g = g.f_back
            ust.append({'i': nr(), 'czesc': k, 'v': v, 'fn': lancuch(f, plik), 'w': f.f_lineno, 'wm': g.f_lineno if g else None})
            dict.__setitem__(self, k, v)
    zd.META['ok'] = Ok(zd.META['ok'])

    def obsluzony(kod, _odl, e):
        if kod.co_filename != plik or len(bl) > 4000:
            return
        fn, tb = [], e.__traceback__
        while tb is not None:
            if tb.tb_frame.f_code.co_filename == plik:
                fn.append(tb.tb_frame.f_code.co_name)
                linia = tb.tb_lineno
            tb = tb.tb_next
        if fn:
            bl.append({'i': nr(), 'typ': type(e).__name__, 'tekst': str(e)[:400], 'fn': lancuch(sys._getframe(1), plik) + [x for x in fn[1:] if not x.startswith('<')], 'w': linia})
    M = sys.monitoring
    M.use_tool_id(M.PROFILER_ID, 'naprawa')
    M.register_callback(M.PROFILER_ID, M.events.EXCEPTION_HANDLED, obsluzony)
    M.set_events(M.PROFILER_ID, M.events.EXCEPTION_HANDLED)
    t0 = time.monotonic()
    try:
        rc = zd.main() or 0
    except BaseException as e:   # noqa: BLE001
        rc = f'{type(e).__name__}: {e}'[:300]
    M.set_events(M.PROFILER_ID, 0)
    with io.open(wynik, 'w', encoding='utf-8') as f:
        json.dump({'rc': rc, 's': round(time.monotonic() - t0, 1), 'ok': dict(zd.META['ok']), 'errors': list(zd.META['errors']), 'zapytania': zap, 'bledy': bl, 'ustawienia': ust}, f, ensure_ascii=False, default=str)
    return 0


if __name__ == '__main__':
    sys.exit(main(os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), tuple(x for x in (sys.argv[3] if len(sys.argv) > 3 else '').split(',') if x)))
