<!-- raport-ai:2026-12-21 -->
# Raport tygodniowy AI — 21.12.2026

## Podsumowanie  
W tygodniu automat działał z pewnymi problemami, głównie związane z brakami danych i błędami w pobieraniu informacji. Wiele części strony nie aktualizuje się zgodnie z oczekiwaniami, co może wpływać na jakość danych. Jednak ogólnie system działa, a większość błędów nie prowadzi do poważnych problemów.

## Co działa  
- Automat zbiera dane co 10 minut.  
- Codzienna kontrola strony i źródeł jest wykonywana.  
- Automat reaguje na błędy i próbuje je naprawić.  
- Wiele części strony działa bez problemów.

## Co się psuje  
- **obce_th** – 30 dni bez danych (najdłużej)  
- **polska2_knf** – 4 dni bez danych (średnia ważność)  
- **bea** – 43,2 godziny bez danych (średnia ważność)  
- **nastr_alt** – 40,2 godziny bez danych (wysoka ważność)  
- **surowce_ceny** – 35,5 godziny bez danych (wysoka ważność)  
- **rwa-emitenci** – 31 godzin bez danych (średnia ważność)  
- **szlaki_cies** – 27,6 godziny bez danych (najwyższa ważność)  
- **polska2_sdds** – 27,3 godziny bez danych (najwyższa ważność)  
- **porty_pt** – 26,4 godziny bez danych (najwyższa ważność)  
- **porty_sw** – 26,4 godziny bez danych (najwyższa ważność)  

## Co zrobić  
1. Sprawdź, czy źródła danych dla **obce_th** i **szlaki_cies** są dostępne – automat nie może sam ich naprawić.  
2. Sprawdź, czy **polska2_knf** i **bea** mają dostęp do danych – automat nie może sam ich naprawić.  
3. Sprawdź, czy **nastr_alt** i **surowce_ceny** są dostępne – automat nie może sam ich naprawić.  
4. Sprawdź, czy **rwa-emitenci** i **polska2_sdds** są dostępne – automat nie może sam ich naprawić.  
5. Sprawdź, czy **porty_pt** i **porty_sw** są dostępne – automat nie może sam ich naprawić.  

## Czego nie wiadomo  
- Nie wiadomo, dlaczego **obce_th** i **szlaki_cies** nie mają danych.  
- Nie wiadomo, dlaczego **polska2_knf** i **bea** nie mają danych.  
- Nie wiadomo, dlaczego **nastr_alt** i **surowce_ceny** nie mają danych.  
- Nie wiadomo, dlaczego **rwa-emitenci** i **polska2_sdds** nie mają danych.  
- Nie wiadomo, dlaczego **porty_pt** i **porty_sw** nie mają danych.

## Co psuje się najczęściej (60 dni)
Policzone przez automat, nie przez AI.

| część | razem bez odpowiedzi | ile razy | najdłużej | trwa teraz |
|---|---|---|---|---|
| obce_th | 30,0 dnia | 1 | 30,0 dnia | nie |
| polska2_knf | 4,0 dnia | 2 | 2,7 dnia | tak |
| bea | 43,2 godz. | 2 | 41,3 godz. | nie |
| nastr_alt | 40,2 godz. | 9 | 10,7 godz. | tak |
| surowce_ceny | 35,5 godz. | 9 | 11,7 godz. | tak |
| rwa-emitenci | 31,0 godz. | 3 | 12,5 godz. | nie |
| szlaki_cies | 27,6 godz. | 1 | 27,6 godz. | nie |
| polska2_sdds | 27,3 godz. | 1 | 27,3 godz. | nie |
| porty_pt | 26,4 godz. | 1 | 26,4 godz. | nie |
| porty_sw | 26,4 godz. | 1 | 26,4 godz. | nie |

---
_Raport przygotowany automatycznie przez AI (Qwen3-8B, model otwarty na serwerze GitHuba — bez opłat) na podstawie plików kontroli z 2026-12-21; tokeny: wejście 7954, wyjście 747. AI może się mylić — liczby sprawdzisz w kontrola/ostatnia.md._
