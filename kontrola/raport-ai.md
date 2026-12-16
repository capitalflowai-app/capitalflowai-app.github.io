<!-- raport-ai:2026-12-16 -->
# Raport tygodniowy AI — 16.12.2026

## Podsumowanie  
Wszystko działa w granicach dopuszczalnych. Automat zbiera dane, strona działa, nie ma poważnych awarii. Jednak są drobne uwagi, głównie związane z nieprawidłowym działaniem części „obce_th” i niektórymi źródłami danych. Warto zwrócić uwagę na te problemy, ale nie są krytyczne.

## Co działa  
- Automat zbiera dane co 10 minut.  
- Strona główna działa poprawnie.  
- Przebiegi automatów są w granicach czasowych.  
- Strona działa bez błędów JavaScriptu.  
- Strażnik harmonogramów działa poprawnie.  
- Brak poważnych błędów w ostatnich 7 dni.  
- Pliki danych są aktualne, z wyjątkiem kilku źródeł.  

## Co się psuje  
- **obce_th** — nie działa od 21.11.2026 (24 dni), 2694 nieudanych przebiegów. (wysoka)  
- **HKEX** — 1 dzień bez odpowiedzi, plik nieczytelny. (średnia)  
- **obce.json** — częściowo nie działa (th). (średnia)  
- **surowce/pozycje/iceab** — nie działa od 2026-10-27 (50 dni). (średnia)  
- **Rosja/rezerwy walutowe** — dane z 2025-11 (380 dni). (niska)  
- **Fundusze hedgingowe w USA** — dane z 2026-06-30 (168 dni). (niska)  
- **Stablecoiny (Tether)** — raport z 2026-12-07 (8 dni). (niska)  
- **Ethereum i L2** — kolejki odstępują się o więcej niż 25 min. (niska)  
- **Europa/fundusze** — dane z 2026-Q2 (168 dni). (niska)  
- **Wieloryby** — rozbieżność salda ≠ przelewy netto (nie typowa). (niska)  
- **Rosja/iloraz importu/eksportu** — dane nieco starsze niż przewidywane. (niska)  
- **Tokenizowane aktywa (xStocks)** — pominięte tokeny bez dowodu rezerw. (niska)  

## Co zrobić  
1. **Napraw część „obce_th”** — automat nie naprawił sam; jeśli trwa dłużej niż 3 dni, uruchom naprawę (np. z pliku `kontrola/ostatnia.md`) lub poproś osobę techniczną. (czynność właściciela)  
2. **Sprawdź źródła bez odpowiedzi** — „obce_th”, „th” w `obce.json`, „surowce/pozycje/iceab”. (czynność właściciela)  
3. **Sprawdź dane z „surowce/pozycje/iceab”** — od 2026-10-27 (50 dni). (czynność właściciela)  
4. **Sprawdź dane z „Rosja/rezerwy walutowe”** — od 2025-11 (380 dni). (czynność właściciela)  
5. **Sprawdź dane z „Fundusze hedgingowe w USA”** — od 2026-06-30 (168 dni

_(Raport został ucięty z powodu limitu długości.)_

---
_Raport przygotowany automatycznie przez AI (Qwen3-8B, model otwarty na serwerze GitHuba — bez opłat) na podstawie plików kontroli z 2026-12-16; tokeny: wejście 7339, wyjście 853. AI może się mylić — liczby sprawdzisz w kontrola/ostatnia.md._
