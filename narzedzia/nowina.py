"""Wiadomosci ze swiata: te same karty i teksty na wszystkie portale. Tresc sprawdza wczesniej wiadomosc.py na Macu."""
import datetime as dt

import grafiki_telegram as g, sens, tematy as t, uklad


def karty(d, plik):
    """d: tresc z wiadomosc.py plus "nazwy" (zrodla) i "data" (RRRR-MM-DD)."""
    dz, naz = dt.date.fromisoformat(d['data']), ', '.join(d['nazwy'])
    k = [g.karta(j, f(dz), d[j]['tytul'], '', g.punkty(d[j]['punkty'], h, d[j]['dlaczego']), s + naz, d.get('flagi') or ()) for j, f, h, s in
         (('en', t.de, sens.NAGL[0], 'Sources: '), ('pl', t.dp, sens.NAGL[1], 'Źródła: '))]
    g.zapisz(*k, plik)


def tekst(d, portal):
    dz = t.dd(dt.date.fromisoformat(d['data']))
    h = ['#' + x for x in d.get('hasztagi') or []] or sens.HASZ['wiadomosci']
    if portal == 'x':
        for ile in (2, 1):
            s = f'🇬🇧 {d["en"]["tytul"]}\n🇵🇱 {d["pl"]["tytul"]}\n\n{dz} · {uklad.NIE_PORADA}\n{" ".join(h[:ile])}'
            if uklad.waga_x(s) <= uklad.LIMIT_X:
                return s
        raise ValueError('tekst na X jest za dlugi')
    inne = '📲 X + Telegram: @capitalflowia' if portal == 'instagram' else '📲 instagram.com/capitalflowia · x.com/capitalflowia' + (' · t.me/capitalflowia' if portal == 'discord' else '')
    s = f'🇬🇧 {d["en"]["tekst"]}\n\n🇵🇱 {d["pl"]["tekst"]}\n\n📅 {", ".join(d["nazwy"])}, {dz}\n{uklad.STRONA}\n{uklad.NIE_PORADA}\n\n{inne}\n{" ".join(h[:5])}'
    return uklad.linki_discord(s) if portal == 'discord' else s
