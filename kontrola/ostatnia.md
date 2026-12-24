# Kontrola strony — 24.12.2026, 08:14 (czas polski)

**Wynik: UWAGA**

❌ Błędów: 0 — wymagają uwagi (szczegóły niżej).

## Błędy (wymagają uwagi)

## Uwagi
- źródła bez odpowiedzi w ostatnim przebiegu: polska2_knf
- błąd zbieracza: Polska dług (struktura posiadaczy): <urlopen error [Errno 101] Network is unreachable>
- błąd zbieracza: Polska dług (obligacje detaliczne): <urlopen error [Errno 101] Network is unreachable>
- rosja.json: części bez odpowiedzi: bis
- polska-dlug.json: części bez odpowiedzi: det, pos
- bis2.json: części bez odpowiedzi: ids, lbs
- surowce: pozycje producentów — ropa Murban, Abu Zabi (stan na wtorek, publ. w piątek): dane z 2026-10-27 — 57 d 7 h temu (próg 14 d 0 h — najwyżej uwaga)
- pojedyncze kraje albo pozycje w tyle za resztą pliku (11) — sprawdzić u wydawcy: inflacja/c/AE (2026-06-30, reszta zwykle 2026-11-30); surowce/banki/kr/KG (2026-06-30, reszta zwykle 2026-10-31); ue/rows/HR (2026-06-30, reszta zwykle 2026-10-31); bis2/cbta/rows/ID (2026-07-31, reszta zwykle 2026-10-31); inflacja/c/KW (2026-07-31, reszta zwykle 2026-11-30); surowce/banki/kr/AT (2026-07-31, reszta zwykle 2026-10-31); surowce/banki/kr/GH (2026-07-31, reszta zwykle 2026-10-31); surowce/banki/kr/UZ (2026-07-31, reszta zwykle 2026-10-31); bis2/cbta/rows/KR (2026-08-31, reszta zwykle 2026-10-31); surowce/banki/kr/IQ (2026-08-31, reszta zwykle 2026-10-31); inflacja/c/NZ (2026-09-30, reszta zwykle 2026-11-30)
- źródła odpowiadają, ale nie przybywa danych (1): interwencje/ca/s stoi (ostatnia data 2026-11-15, 39 dni temu, zwykle co 8 dni)
- TARGET: salda krajów strefy euro (EBC, miesięcznie): dane z 2026-10 — 53 d 7 h temu (miesiąc danych starszy niż 50 dni od końca — źródło spóźnia się z publikacją (zwykle ok. 31 dni); najwyżej uwaga)
- Prąd w Europie: miks produkcji Niemiec, Polski i Francji (co 2 h na kraj): dane z 2026-12-23T15:45:00+00:00 — 15 h 29 min temu (dane pobrane dawniej niż 8 h: DE, FR, PL — najwyżej uwaga (limit zapytań źródła: jedno na przebieg))
- Prąd w Polsce: przepływy z sąsiadami (co godzinę): dane z 2026-12-23T19:45:00+00:00 — 11 h 29 min temu (dane pobrane dawniej niż 4 h — najwyżej uwaga (limit zapytań źródła: jedno na przebieg))
- Sektory krypto (krypto-top10.json): brak logo: litecoin
- ARKB (druga kontrola przepływów ETF bitcoina): plik wydawcy kończy się na 2026-12-15, a strona ma już sesję 2026-12-23 — plik nieaktualny (próg 4 dni), nowsze sesje bez kontroli
- tokenizowane aktywa (dane emitentów): xStocks — pominięte tokeny bez dowodu rezerw mogą być warte do 1.30 mln USD (0.106% wartości produktu): emitent może nie publikować dowodu dla tokenów w obiegu; produkt dalej w sumach (tylko uwaga)
