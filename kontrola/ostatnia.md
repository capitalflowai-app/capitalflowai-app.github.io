# Kontrola strony — 23.12.2026, 09:08 (czas polski)

**Wynik: UWAGA**

❌ Błędów: 0 — wymagają uwagi (szczegóły niżej).

## Błędy (wymagają uwagi)

## Uwagi
- źródła bez odpowiedzi w ostatnim przebiegu: polska2_knf
- surowce: ropa i gaz dziennie (strona dzienna T+1, API co tydzień): dane z 2026-12-17 — 3 d 8 h temu (próg 36 h 00 min (godziny robocze) — najwyżej uwaga; spodziewana publikacja 23.12.2026, 13:00)
- surowce: pozycje producentów — ropa Murban, Abu Zabi (stan na wtorek, publ. w piątek): dane z 2026-10-27 — 56 d 8 h temu (próg 14 d 0 h — najwyżej uwaga)
- nagły skok liczby (2; sprawdzone szeregi: 1213) — zła jednostka, podział albo wypłata funduszu, zmiana u wydawcy albo prawdziwy ruch: ucits-przeplywy/seria/g/ew/rows[2] 2026-12-22: 0.991 → 0.745 (7.5× największej wcześniejszej zmiany); ucits-przeplywy/seria/g/usa/rows[2] 2026-12-22: 0.995 → 0.745 (4.3× największej wcześniejszej zmiany)
- TARGET: salda krajów strefy euro (EBC, miesięcznie): dane z 2026-10 — 52 d 8 h temu (miesiąc danych starszy niż 50 dni od końca — źródło spóźnia się z publikacją (zwykle ok. 31 dni); najwyżej uwaga)
- stopy banków centralnych: stara data stopy na stronie (IN z 2026-10-19, MA z 2026-08-31) — sprawdzić decyzję w banku i dopisać ją do STOPY_POTW w kontroli
- ARKB (druga kontrola przepływów ETF bitcoina): plik wydawcy kończy się na 2026-12-15, a strona ma już sesję 2026-12-22 — plik nieaktualny (próg 4 dni), nowsze sesje bez kontroli
- tokenizowane aktywa (dane emitentów): xStocks — pominięte tokeny bez dowodu rezerw mogą być warte do 2.87 mln USD (0.240% wartości produktu): emitent może nie publikować dowodu dla tokenów w obiegu; produkt dalej w sumach (tylko uwaga)
