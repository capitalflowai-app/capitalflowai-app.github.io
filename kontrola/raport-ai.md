<!-- raport-ai:2026-12-24 -->
# Raport tygodniowy AI — 24.12.2026

## Podsumowanie  
W tym tygodniu automat działa z pewnymi problemami. Większość części nie odpowiada, co może wpływać na aktualność danych. Warto zwrócić uwagę na kilka krytycznych punktów, ale nie ma poważnych awarii.

## Co działa  
- Automat codziennie zbiera dane z źródeł.  
- Kontrola strony nie wskazuje błędów technicznych.  
- Strona jest dostępna i działa poprawnie.  

## Co się psuje  
- **polska2_knf** — bez odpowiedzi od 18.12 17:05 UTC (5,5 dnia); automat ponawia sam.
- **bis** — bez odpowiedzi od 23.12 15:41 UTC (14,2 godz.); automat ponawia sam.
- **surowce_zapasy** — bez odpowiedzi od 23.12 15:41 UTC (14,2 godz.); automat ponawia sam.
- **rosja_bis** — bez odpowiedzi od 23.12 16:49 UTC (13,1 godz.); automat ponawia sam.
- **spw** — bez odpowiedzi od 23.12 16:49 UTC (13,1 godz.); automat ponawia sam.
- **polska_pszenica** — bez odpowiedzi od 23.12 23:06 UTC (6,8 godz.); automat ponawia sam.
- **prad_mx** — bez odpowiedzi od 23.12 23:06 UTC (6,8 godz.); automat ponawia sam.
- **prad_str** — bez odpowiedzi od 23.12 23:38 UTC (6,2 godz.); automat ponawia sam.
- **zboza_dzien_ue** — bez odpowiedzi od 24.12 00:13 UTC (5,7 godz.); automat ponawia sam.
- **bis2_ids** — bez odpowiedzi od 24.12 00:35 UTC (5,3 godz.); automat ponawia sam.
- **bis2_lbs** — bez odpowiedzi od 24.12 00:35 UTC (5,3 godz.); automat ponawia sam.
- **polska_dlug_det** — bez odpowiedzi od 24.12 00:35 UTC (5,3 godz.); automat ponawia sam.
- **polska_dlug_pos** — bez odpowiedzi od 24.12 00:35 UTC (5,3 godz.); automat ponawia sam.
- **prad_pf** — bez odpowiedzi od 24.12 01:14 UTC (4,7 godz.); automat ponawia sam.

_Lista z kontroli (kontrola 24.12 06:04 UTC), nie z AI. Części naprawione nie są tu wymieniane._

## Co zrobić  
1. Sprawdź, czy źródła danych (np. bis, polska2_knf) są dostępne — automat nie może ich naprawić, musisz skontaktować się z wydawcą.  
2. Sprawdź, czy pliki likwidacje.json i narzedzia-at.json są dostępne — automat nie może ich naprawić, musisz skontaktować się z wydawcą.  
3. Sprawdź, czy dane z surowców (np. ropa Murban) są aktualne — automat nie może ich naprawić, musisz skontaktować się z wydawcą.  
4. Sprawdź, czy dane z TARGET (salda krajów strefy euro) są aktualne — automat nie może ich naprawić, musisz skontaktować się z wydawcą.  
5. Sprawdź, czy plik ARKB jest aktualny — automat nie może go naprawić, musisz skontaktować się z wydawcą.

## Czego nie wiadomo  
- Nie wiadomo, dlaczego niektóre źródła nie odpowiadają.  
- Nie wiadomo, dlaczego dane z niektórych źródeł są starsze niż przewidziane.  
- Nie wiadomo, dlaczego niektóre pliki (np. likwidacje.json) nie są dostępne.

## Co psuje się najczęściej (60 dni)
Policzone przez automat, nie przez AI.

| część | razem bez odpowiedzi | ile razy | najdłużej | trwa teraz |
|---|---|---|---|---|
| obce_th | 30,0 dnia | 1 | 30,0 dnia | nie |
| polska2_knf | 6,6 dnia | 2 | 5,3 dnia | tak |
| surowce_ceny | 2,1 dnia | 23 | 11,7 godz. | nie |
| szlaki_cies | 2,1 dnia | 3 | 27,6 godz. | nie |
| porty_pt | 2,1 dnia | 2 | 26,4 godz. | nie |
| bea | 45,4 godz. | 3 | 41,3 godz. | nie |
| nastr_alt | 44,2 godz. | 10 | 10,7 godz. | nie |
| porty_sw | 34,4 godz. | 3 | 26,4 godz. | nie |
| rwa-emitenci | 31,0 godz. | 3 | 12,5 godz. | nie |
| polska2_sdds | 29,3 godz. | 2 | 27,3 godz. | nie |

---
_Raport przygotowany automatycznie przez AI (Qwen3-8B, model otwarty na serwerze GitHuba — bez opłat) na podstawie plików kontroli z 2026-12-24; tokeny: wejście 4063, wyjście 992. AI może się mylić — liczby sprawdzisz w kontrola/ostatnia.md._
