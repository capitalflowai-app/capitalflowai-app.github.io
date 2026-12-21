# Kontrola strony — 21.12.2026, 08:12 (czas polski)

**Wynik: UWAGA**

❌ Błędów: 0 — wymagają uwagi (szczegóły niżej).

## Błędy (wymagają uwagi)

## Uwagi
- część automatu „obce_th” nie działa od 21.11.2026, 13:24 (29 dni 18 godz., nieudanych przebiegów z rzędu: 3197) — automat nie naprawił tego sam; jeśli trwa dłużej niż 3 dni: uruchom naprawę (np. Claude) z plikiem kontrola/ostatnia.md albo poproś osobę techniczną (zadanie: „napraw część obce_th”)
- źródła bez odpowiedzi w ostatnim przebiegu: obce_th, polska2_knf
- obce.json: części bez odpowiedzi: th
- polska-2.json: części bez odpowiedzi: knf
- surowce: pozycje producentów — ropa Murban, Abu Zabi (stan na wtorek, publ. w piątek): dane z 2026-10-27 — 54 d 7 h temu (próg 14 d 0 h — najwyżej uwaga)
- Rosja: rezerwy walutowe (miesięcznie): dane z 2025-11 — 385 d 7 h temu (próg 180 d 0 h — najwyżej uwaga; spodziewana zmiana 21.12.2026, 17:20; źródło międzynarodowe publikuje rezerwy Rosji z dużym opóźnieniem (nowy miesiąc zależy od Rosji, nie od zbieracza) — ostatni miesiąc w tabeli międzynarodowej widać w kolumnie daty)
- źródła odpowiadają, ale nie przybywa danych (2): obce/th/d stoi (ostatnia data 2026-11-20, 31 dni temu, zwykle co 1 dni); surowce/pozycje/iceab stoi (ostatnia data 2026-10-27, 55 dni temu, zwykle co 7 dni)
- awarie dłuższe niż tydzień w ostatnich 60 dniach: 1 (cel: najwyżej 5) — obce_th 29,5 d (trwa)
- liczba wygląda na błąd zapisu u wydawcy (3; zero zamiast braku albo jeden odczyt, po którym liczba wraca) — zbieracz powinien ją odrzucać: oecd/share/CHL[1] 2026-09: 299.515 → 0; surowce/banki/kr/IQ/d[1] 2026-07: 175.641 → 206.745; surowce-hist/b/IQ[1] 2026-07: 5.647e+06 → 6.647e+06
- TARGET: salda krajów strefy euro (EBC, miesięcznie): dane z 2026-10 — 50 d 7 h temu (miesiąc danych starszy niż 50 dni od końca — źródło spóźnia się z publikacją (zwykle ok. 31 dni); najwyżej uwaga)
- Prąd w Polsce 2026-12-21: RCE 192.5 €/MWh a strefa Polska 178.0 €/MWh — różnica 8.2% (próg 5%; różne miary RDN, średnie arytmetyczne doby; kurs orientacyjny z ceny CO2 z 2026-12-20; rozbieżność do sprawdzenia, sama nie dowodzi błędu danych)
- Stres i niepewność: ryzyko geopolityczne (GPR): dane z 2026-12-14 — 4 d 7 h temu (próg 4 d 0 h roboczych — źródło spóźnia się albo część przestała się odświeżać; najwyżej uwaga)
- stres i niepewność (v368): CISS: daty głównych obszarów rozjeżdżają się o więcej niż 5 dni
- Interwencje i rezerwy: oczekiwania w Brazylii (rytm publikacji): dane z 2026-12-11 — 9 d 7 h temu (ostatni odczyt 2026-12-11 sprzed 9 d 7 h (próg 8 dób z testu wstecznego rytmu publikacji))
- zgodność kapitalizacji: brak odczytu (HTTP Error 429: Too Many Requests)
- zgodność cen BTC/ETH: brak odczytu (HTTP Error 429: Too Many Requests)
- tokenizowane aktywa: zmiana 7 dni produktów z listy — własna -1.64% vs źródło -3.12% (różnica 1.48 pkt proc., próg 1); źródło liczy od punktu godzinowego sprzed 168 h, my od dziennego zapisu z chwili pobrania — sprawdzić, czy różnica się utrzymuje
- tokenizowane aktywa (dane emitentów): xStocks — pominięte tokeny bez dowodu rezerw mogą być warte do 6.07 mln USD (0.498% wartości produktu): emitent może nie publikować dowodu dla tokenów w obiegu; produkt dalej w sumach (tylko uwaga)
