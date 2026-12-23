<!-- raport-ai:2026-12-23 -->
# Raport tygodniowy AI — 23.12.2026

## Podsumowanie  
W tygodniu automat działał z drobnymi problemami. Większość części działała bez przeszkód, ale kilka części (np. polska2_knf, surowce_ceny, polska2_sdds) miało problemy z dostępem do danych. Warto zwrócić uwagę na te części, ponieważ mogą wpływać na jakość danych na stronie. Ogólnie: są drobne uwagi.

## Co działa  
- Większość części automatu działa bez przeszkód.  
- Strona nie ma błędów, a przeglądarka działa poprawnie.  
- Automat zbiera dane co 10 minut i kontroluje źródła codziennie.

## Co się psuje  
- **polska2_knf** — bez odpowiedzi od 18.12 17:05 UTC (4,6 dnia); automat ponawia sam.
- **surowce_ceny** — bez odpowiedzi od 23.12 02:37 UTC (4,6 godz.); automat ponawia sam.
- **polska2_sdds** — bez odpowiedzi od 23.12 05:27 UTC (1,8 godz.); automat ponawia sam.
- **bop** — bez odpowiedzi od 23.12 07:14 UTC (0,0 godz.); automat ponawia sam.
- **tgb** — bez odpowiedzi od 23.12 07:14 UTC (0,0 godz.); automat ponawia sam.

_Lista z kontroli (kontrola 23.12 07:28 UTC), nie z AI. Części naprawione nie są tu wymieniane._

## Co zrobić  
1. Sprawdź, czy dostawca danych dla **polska2_knf** ma problemy z publikacją – automat nie naprawi tego sam, trzeba czekać na wydawcę.  
2. Sprawdź, czy dane z **surowce_ceny** są aktualne – automat nie naprawi tego sam, trzeba czekać na wydawcę.  
3. Sprawdź, czy dane z **polska2_sdds** są aktualne – automat nie naprawi tego sam, trzeba czekać na wydawcę.  
4. Sprawdź, czy dane z **bop** i **tgb** są aktualne – automat nie naprawi tego sam, trzeba czekać na wydawcę.

## Czego nie wiadomo  
- Nie wiadomo, dlaczego **polska2_knf** nie dostarcza danych od 4,6 dni.  
- Nie wiadomo, dlaczego **surowce_ceny** nie dostarczają danych od 4,6 godz.  
- Nie wiadomo, dlaczego **polska2_sdds** nie dostarczają danych od 1,8 godz.  
- Nie wiadomo, dlaczego **bop** i **tgb** nie dostarczają danych od 0,0 godz.  
- Nie wiadomo, dlaczego **polska2_knf** nie dostarcza danych od 4,6 dni.

## Co psuje się najczęściej (60 dni)
Policzone przez automat, nie przez AI.

| część | razem bez odpowiedzi | ile razy | najdłużej | trwa teraz |
|---|---|---|---|---|
| obce_th | 30,0 dnia | 1 | 30,0 dnia | nie |
| polska2_knf | 4,0 dnia | 2 | 2,7 dnia | tak |
| porty_pt | 2,1 dnia | 2 | 26,4 godz. | nie |
| szlaki_cies | 2,0 dnia | 2 | 27,6 godz. | nie |
| nastr_alt | 44,2 godz. | 10 | 10,7 godz. | nie |
| bea | 43,2 godz. | 2 | 41,3 godz. | nie |
| surowce_ceny | 42,9 godz. | 19 | 11,7 godz. | nie |
| porty_sw | 34,4 godz. | 3 | 26,4 godz. | nie |
| rwa-emitenci | 31,0 godz. | 3 | 12,5 godz. | nie |
| polska2_sdds | 27,3 godz. | 1 | 27,3 godz. | nie |

---
_Raport przygotowany automatycznie przez AI (Qwen3-8B, model otwarty na serwerze GitHuba — bez opłat) na podstawie plików kontroli z 2026-12-23; tokeny: wejście 8359, wyjście 719. AI może się mylić — liczby sprawdzisz w kontrola/ostatnia.md._
