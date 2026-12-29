"""Wiadomosci ze swiata i zrzuty wykresow od Petera: te same karty i teksty na wszystkie portale. Tresc sprawdza wczesniej wiadomosc.py albo zrzut.py na Macu.

Zrzut to wiadomosc z polem "obraz" (data:image/jpeg;base64,...), "wymiar" [szerokosc, wysokosc], "czas_wykresu" oraz podpisem "opis" w kazdym jezyku.
"""
import datetime as dt

import grafiki_telegram as g, sens, tematy as t, uklad


def karty(d, plik):
    """d: tresc z wiadomosc.py plus "nazwy" (zrodla) i "data" (RRRR-MM-DD)."""
    if d.get('obraz'):
        return karty_zrzut(d, plik)
    dz, naz = dt.date.fromisoformat(d['data']), ', '.join(d['nazwy'])
    k = [g.karta(j, f(dz), d[j]['tytul'], '', g.punkty(d[j]['punkty'], h, d[j]['dlaczego']), s + naz, d.get('flagi') or ()) for j, f, h, s in
         (('en', t.de, sens.NAGL[0], 'Sources: '), ('pl', t.dp, sens.NAGL[1], 'Źródła: '))]
    g.zapisz(*k, plik)


def karty_zrzut(d, plik):
    for wys in (500, 440, 390):  # gdy tekst jest dluzszy, wykres robi sie troche mniejszy
        try:
            return _karty_zrzut(d, plik, wys)
        except ValueError as e:
            blad = e
    raise blad


def _karty_zrzut(d, plik, wys):
    dz, (w, h) = dt.date.fromisoformat(d['data']), d['wymiar']
    k = min(936 / w, wys / h)
    ob = f'<img src="{d["obraz"]}" style="display:block;margin:0 auto;width:{w*k:.0f}px;height:{h*k:.0f}px;border-radius:14px">'
    r = []
    for j, f in (('en', t.de), ('pl', t.dp)):
        lin = ''.join(f'<div style="display:grid;grid-template-columns:40px 1fr;font-size:29px;line-height:1.28"><span style="color:{c}">{z}</span><span>{g.esc(x)}</span></div>' for z, c, x in zip('▲▼', (g.GR, g.RD), d[j]['punkty']))
        r.append(g.karta(j, f(dz), d[j]['tytul'], d[j]['opis'], ob + f'<div style="display:grid;gap:12px;margin-top:18px">{lin}</div>', 'Charts by TradingView. ' + ('A description, not a forecast.', 'To opis, a nie prognoza.')[j == 'pl'], sens_=g.esc(d[j]['dlaczego'])))
    g.zapisz(*r, plik)


def tekst(d, portal):
    dz = t.dd(dt.date.fromisoformat(d['data']))
    h = ['#' + x for x in d.get('hasztagi') or []] or sens.HASZ['wiadomosci']
    if portal == 'x':
        for ile in (2, 1):
            s = f'🇬🇧 {d["en"]["tytul"]}\n🇵🇱 {d["pl"]["tytul"]}\n\n{dz} · {uklad.NIE_PORADA}\n{" ".join(h[:ile])}'
            if uklad.waga_x(s) <= uklad.LIMIT_X:
                return s
        raise ValueError('tekst na X jest za dlugi')
    if d.get('obraz'):
        a, b = (f'{d[j]["tekst"]}\n🔼 {d[j]["punkty"][0]}\n🔽 {d[j]["punkty"][1]}' for j in ('en', 'pl'))
        s = f'🇬🇧 {a}\n\n🇵🇱 {b}\n\n📅 Charts by TradingView, {dz}, {d["czas_wykresu"]}\n{uklad.STRONA}\n{uklad.NIE_PORADA}\n\n{sens.INNE[portal]}\n{" ".join(h[:5])}'
        return uklad.linki_discord(s) if portal == 'discord' else s
    s = f'🇬🇧 {d["en"]["tekst"]}\n\n🇵🇱 {d["pl"]["tekst"]}\n\n📅 {", ".join(d["nazwy"])}, {dz}\n{uklad.STRONA}\n{uklad.NIE_PORADA}\n\n{sens.INNE[portal]}\n{" ".join(h[:5])}'
    return uklad.linki_discord(s) if portal == 'discord' else s
