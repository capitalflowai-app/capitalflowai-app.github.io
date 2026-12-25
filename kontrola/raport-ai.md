<!-- raport-ai:2026-12-25 -->
# Raport tygodniowy AI — 25.12.2026

## Podsumowanie  
Są drobne uwagi. Błędy kontroli: 0, uwagi: 19. Nie odpowiada teraz 14 z 319 części danych, reszta działa.

_Policzone z kontroli, nie przez AI._

## Co działa  
- Automat przeprowadził 88 przebiegów w ciągu 24 godzin.  
- Strona główna działa poprawnie.  
- Strażnik harmonogramów działa zgodnie z planem.  
- Wszystkie pliki danych mają wiek poniżej 24 godzin.  

## Co się psuje  
- **polska2_knf** — bez odpowiedzi od 18.12 17:05 UTC (6,7 dnia); automat ponawia sam.
- **bis** — bez odpowiedzi od 23.12 15:41 UTC (41,8 godz.); automat ponawia sam.
- **rosja_bis** — bez odpowiedzi od 23.12 16:49 UTC (40,7 godz.); automat ponawia sam.
- **spw** — bez odpowiedzi od 23.12 16:49 UTC (40,7 godz.); automat ponawia sam.
- **prad_mx** — bez odpowiedzi od 23.12 23:06 UTC (34,4 godz.); automat ponawia sam.
- **bis2_ids** — bez odpowiedzi od 24.12 00:35 UTC (32,9 godz.); automat ponawia sam.
- **bis2_lbs** — bez odpowiedzi od 24.12 00:35 UTC (32,9 godz.); automat ponawia sam.
- **polska_dlug_det** — bez odpowiedzi od 24.12 00:35 UTC (32,9 godz.); automat ponawia sam.
- **polska_dlug_pos** — bez odpowiedzi od 24.12 00:35 UTC (32,9 godz.); automat ponawia sam.
- **polska_dlug_of** — bez odpowiedzi od 24.12 08:05 UTC (25,4 godz.); automat ponawia sam.
- **surowce_zapasy** — bez odpowiedzi od 24.12 19:07 UTC (14,4 godz.); automat ponawia sam.
- **polska_pszenica** — bez odpowiedzi od 25.12 03:25 UTC (6,1 godz.); automat ponawia sam.
- **zboza_dzien_ue** — bez odpowiedzi od 25.12 04:21 UTC (5,2 godz.); automat ponawia sam.
- **surowce_ceny** — bez odpowiedzi od 25.12 09:30 UTC (0,0 godz.); automat ponawia sam.

_Lista z kontroli (kontrola 25.12 09:42 UTC), nie z AI. Części naprawione nie są tu wymieniane._

## Co zrobić  
1. Uruchom naprawę części „bis” — automat nie naprawił tego sam.  
2. Uruchom naprawę części „spw” — automat nie naprawił tego sam.  
3. Sprawdź dostępność źródeł: polska2_knf, polska_dlug_det, polska_dlug_of, polska_dlug_pos, prad_mx, rosja_bis.  
4. Sprawdź, czy wydawca danych nie przeniósł danych (np. surowce.pozycje.iceab.murban.h.d).  
5. Sprawdź, czy dane z „stopy/wprost” są aktualne.  
6. Sprawdź, czy dane z „prąd w Europie” są aktualne.

## Czego nie wiadomo  
- Dlaczego część „bis” i „spw” nie działa.  
- Dlaczego niektóre źródła danych nie odpowiadają.  
- Dlaczego niektóre dane z „stopy/wprost” i „prąd w Europie” są starsze niż 8 godzin.

## Co psuje się najczęściej (60 dni)
Policzone przez automat, nie przez AI.

| część | razem bez odpowiedzi | ile razy | najdłużej | trwa teraz |
|---|---|---|---|---|
| obce_th | 30,0 dnia | 1 | 30,0 dnia | nie |
| polska2_knf | 7,6 dnia | 2 | 6,3 dnia | tak |
| surowce_ceny | 2,2 dnia | 27 | 11,7 godz. | nie |
| szlaki_cies | 2,1 dnia | 3 | 27,6 godz. | nie |
| porty_pt | 2,1 dnia | 2 | 26,4 godz. | nie |
| nastr_alt | 2,0 dnia | 11 | 10,7 godz. | nie |
| bea | 45,4 godz. | 3 | 41,3 godz. | nie |
| prad_str | 43,4 godz. | 7 | 25,5 godz. | tak |
| porty_sw | 34,4 godz. | 3 | 26,4 godz. | nie |
| bis | 33,4 godz. | 1 | 33,4 godz. | tak |

---
_Raport przygotowany automatycznie przez AI (Qwen3-8B, model otwarty na serwerze GitHuba — bez opłat) na podstawie plików kontroli z 2026-12-25; tokeny: wejście 4665, wyjście 703. AI może się mylić — liczby sprawdzisz w kontrola/ostatnia.md._
