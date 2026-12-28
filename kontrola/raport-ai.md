<!-- raport-ai:2026-12-28 -->
# Raport tygodniowy AI — 28.12.2026

## Podsumowanie  
Są drobne uwagi. Błędy kontroli: 0, uwagi: 21. Nie odpowiada teraz 10 z 335 części danych, reszta działa.

_Policzone z kontroli, nie przez AI._

## Co działa  
- Automat wykonuje codzienne przebiegi.  
- Strona główna działa poprawnie.  
- Wiele części automatycznych działa bez problemów.  
- Przebiegi z harmonogramem są zgodne z planem.  
- Pliki danych są aktualne, z wyjątkiem kilku źródeł.  

## Co się psuje  
- **polska2_knf** — bez odpowiedzi od 18.12 17:05 UTC (9,8 dnia); automat ponawia sam.
- **bis** — bez odpowiedzi od 23.12 15:41 UTC (4,8 dnia); automat ponawia sam.
- **rosja_bis** — bez odpowiedzi od 23.12 16:49 UTC (4,8 dnia); automat ponawia sam.
- **bis2_ids** — bez odpowiedzi od 24.12 00:35 UTC (4,5 dnia); automat ponawia sam.
- **bis2_lbs** — bez odpowiedzi od 24.12 00:35 UTC (4,5 dnia); automat ponawia sam.
- **polska_dlug_of** — bez odpowiedzi od 24.12 08:05 UTC (4,2 dnia); automat ponawia sam.
- **metale_cu** — bez odpowiedzi od 25.12 17:22 UTC (2,8 dnia); automat ponawia sam.
- **surowce_zapasy** — bez odpowiedzi od 27.12 18:53 UTC (16,9 godz.); automat ponawia sam.
- **chtw_csi** — bez odpowiedzi od 28.12 11:20 UTC (0,5 godz.); automat ponawia sam.
- **surowce_ceny** — bez odpowiedzi od 28.12 11:30 UTC (0,3 godz.); automat ponawia sam.

_Lista z kontroli (kontrola 28.12 12:01 UTC), nie z AI. Części naprawione nie są tu wymieniane._

## Co zrobić  
1. Sprawdź, czy źródła danych (np. bis, polska2_knf) są dostępne — automat nie naprawi tego sam, trzeba czekać na wydawcę danych.  
2. Sprawdź, czy dane z surowców (np. surowce_zapasy) są aktualne — automat nie naprawi tego sam, trzeba czekać na wydawcę danych.  
3. Sprawdź, czy źródła danych (np. chtw_csi, surowce_ceny) są dostępne — automat nie naprawi tego sam, trzeba czekać na wydawcę danych.  
4. Sprawdź, czy źródła danych (np. polska_dlug_of) są dostępne — automat nie naprawi tego sam, trzeba czekać na wydawcę danych.  
5. Sprawdź, czy źródła danych (np. bis2_ids, bis2_lbs) są dostępne — automat nie naprawi tego sam, trzeba czekać na wydawcę danych.

## Czego nie wiadomo  
- Nie wiadomo, dlaczego niektóre źródła danych nie odpowiadają.  
- Nie wiadomo, dlaczego dane z niektórych źródeł są starsze niż przewidywane.  
- Nie wiadomo, dlaczego niektóre pliki danych (np. etf-zapas, obce/hk/d) zniknęły z pliku.

## Co psuje się najczęściej (60 dni)
Policzone przez automat, nie przez AI.

| część | razem bez odpowiedzi | ile razy | najdłużej | trwa teraz |
|---|---|---|---|---|
| obce_th | 30,0 dnia | 1 | 30,0 dnia | nie |
| polska2_knf | 10,9 dnia | 2 | 9,6 dnia | tak |
| bis | 4,7 dnia | 1 | 4,7 dnia | tak |
| rosja_bis | 4,6 dnia | 1 | 4,6 dnia | tak |
| spw | 4,6 dnia | 1 | 4,6 dnia | nie |
| bis2_ids | 4,3 dnia | 1 | 4,3 dnia | tak |
| bis2_lbs | 4,3 dnia | 1 | 4,3 dnia | tak |
| polska_dlug_det | 4,3 dnia | 1 | 4,3 dnia | tak |
| polska_dlug_pos | 4,3 dnia | 1 | 4,3 dnia | tak |
| surowce_zapasy | 4,0 dnia | 9 | 24,2 godz. | tak |

---
_Raport przygotowany automatycznie przez AI (Qwen3-8B, model otwarty na serwerze GitHuba — bez opłat) na podstawie plików kontroli z 2026-12-28; tokeny: wejście 4613, wyjście 846. AI może się mylić — liczby sprawdzisz w kontrola/ostatnia.md._
