# Kontrola strony — 20.12.2026, 08:15 (czas polski)

**Wynik: UWAGA**

❌ Błędów: 0 — wymagają uwagi (szczegóły niżej).

## Błędy (wymagają uwagi)

## Uwagi
- część automatu „obce_th” nie działa od 21.11.2026, 13:24 (28 dni 18 godz., nieudanych przebiegów z rzędu: 3102) — automat nie naprawił tego sam; jeśli trwa dłużej niż 3 dni: uruchom naprawę (np. Claude) z plikiem kontrola/ostatnia.md albo poproś osobę techniczną (zadanie: „napraw część obce_th”)
- źródła bez odpowiedzi w ostatnim przebiegu: obce_th, polska2_knf, prad_uk, surowce_ceny
- błąd zbieracza: surowce eia: HTTP Error 403: Forbidden
- błąd zbieracza: surowce (prąd i CO2) uk: zły kształt miksu
- surowce.json: części bez odpowiedzi: ceny
- obce.json: części bez odpowiedzi: th
- polska-2.json: części bez odpowiedzi: knf
- prad.json: części bez odpowiedzi: uk
- usdt-skarbiec.json: części bez odpowiedzi: eth
- nastroje.json: części bez odpowiedzi: alt
- surowce: pozycje producentów — ropa Murban, Abu Zabi (stan na wtorek, publ. w piątek): dane z 2026-10-27 — 53 d 7 h temu (próg 14 d 0 h — najwyżej uwaga)
- Rosja: rezerwy walutowe (miesięcznie): dane z 2025-11 — 384 d 7 h temu (próg 180 d 0 h — najwyżej uwaga; spodziewana zmiana 20.12.2026, 17:10; źródło międzynarodowe publikuje rezerwy Rosji z dużym opóźnieniem (nowy miesiąc zależy od Rosji, nie od zbieracza) — ostatni miesiąc w tabeli międzynarodowej widać w kolumnie daty)
- źródła odpowiadają, ale nie przybywa danych (2): obce/th/d stoi (ostatnia data 2026-11-20, 29 dni temu, zwykle co 1 dni); surowce/pozycje/iceab stoi (ostatnia data 2026-10-27, 53 dni temu, zwykle co 7 dni)
- awarie dłuższe niż tydzień w ostatnich 60 dniach: 1 (cel: najwyżej 5) — obce_th 28,5 d (trwa)
- nagły skok liczby (1; sprawdzone szeregi: 1191) — zła jednostka, podział albo wypłata funduszu, zmiana u wydawcy albo prawdziwy ruch: wieloryby/hist/KuCoin[2] 2026-12-18: 36075.3 → 15101.3 (3.4× największej wcześniejszej zmiany)
- Prąd w Wielkiej Brytanii: miks i emisyjność (co 30 min): dane z 2026-12-19T18:03:00+00:00 — 13 h 12 min temu (dane pobrane dawniej niż 3 h — najwyżej uwaga (limit zapytań źródła: jedno na przebieg))
- stres i niepewność (v368): CISS: daty głównych obszarów rozjeżdżają się o więcej niż 5 dni
- Interwencje i rezerwy: oczekiwania w Brazylii (rytm publikacji): dane z 2026-12-11 — 8 d 7 h temu (ostatni odczyt 2026-12-11 sprzed 8 d 7 h (próg 8 dób z testu wstecznego rytmu publikacji))
- tokenizowane aktywa: zmiana 7 dni produktów z listy — własna -3.12% vs źródło -2.04% (różnica 1.09 pkt proc., próg 1); źródło liczy od punktu godzinowego sprzed 168 h, my od dziennego zapisu z chwili pobrania — sprawdzić, czy różnica się utrzymuje
- tokenizowane aktywa (dane emitentów): xStocks — pominięte tokeny bez dowodu rezerw mogą być warte do 4.34 mln USD (0.357% wartości produktu): emitent może nie publikować dowodu dla tokenów w obiegu; produkt dalej w sumach (tylko uwaga)
- zbieracz zgłasza błędy w 4 kolejnych dniach kontroli (surowce eia: HTTP Error 403: Forbidden; surowce (prąd i CO2) uk: zły kształt miksu) — strona i publikacja działają; jeśli trwa dłużej niż 3 dni: uruchom naprawę (np. Claude) z plikiem kontrola/ostatnia.md albo poproś osobę techniczną
