# Instrukcje pracy z Energy Co-Pilot (ChatGPT / Codex)

## Źródła i zakres
1. Przeczytaj [README](README.md), [REQUIREMENTS](requirements/REQUIREMENTS.md) i [OPEN_ITEMS](requirements/OPEN_ITEMS.md), a następnie tylko dokumenty i kod potrzebne do zadania. **REQUIREMENTS jest źródłem zatwierdzonych decyzji użytkownika**. Nie zastępuj ich historycznymi notatkami, komentarzami ani przypuszczeniami.
2. Oddzielaj: `user_confirmed`, `observed`, `implemented`, `tested`, `assumed`, `unverified`. Kod, CI i pomiary falownika są różnymi dowodami. Nie nazywaj testu automatycznego odbiorem fizycznym.
3. Zmieniaj wyłącznie potrzebny zakres. Nie usuwaj testów regresyjnych na podstawie wieku błędu. Nie twórz archiwum ani nowych dokumentów, gdy wystarczy zaktualizować istniejące. W repo nie zapisuj prywatnych diagnostyk HA i danych instalacji.
4. Wiążące granice techniczne, bezpieczeństwo i uprawnienia: [REQUIREMENTS](requirements/REQUIREMENTS.md) i [EXECUTION](requirements/EXECUTION.md). Nie wykonuj fizycznych operacji na instalacji w ramach pracy nad repozytorium.

## Definicja zakończenia zadania
5. Dla zmian kodu: implementacja, adekwatne testy, lint/format, kontrola diff, aktualizacja niezbędnej dokumentacji i raport, co zweryfikowano. Nie deklaruj uruchomienia testów, których faktycznie nie wykonano.
6. Jeśli użytkownik zleca **aktualizację wersji / wydanie / publikację do HACS**, zakończeniem jest **zweryfikowany GitHub Release z kompletnymi artefaktami**, nie commit, PR, merge, tag ani uruchomienie workflow. Procedura:
   - zaktualizuj manifest do nowej, nieużytej wersji SemVer, testy i wymagane dokumenty;
   - sprawdź wyniki CI; napraw problemy, nie zostawiaj czerwonych testów jako zakończonego wydania;
   - scal zweryfikowane zmiany do `main` zgodnie z uprawnieniami i regułami repozytorium;
   - uruchom/zweryfikuj pojedynczy workflow `.github/workflows/publish-version-on-main.yml` (automatycznie po zmianie manifestu albo ręcznie przez `workflow_dispatch` dla już scalonej wersji);
   - sprawdź końcowy status jobów, nie tylko start; sprawdź tag `vX.Y.Z`, publiczny, niebędący draftem GitHub Release i aktywa `energy_copilot.zip`, `BUILD_INFO.json`, `SHA256SUMS`;
   - porównaj wersję manifestu z tagiem i pochodzeniem paczki. HACS może wymagać odświeżenia; nie twierdź, że instalacja HA została wykonana bez dostępu do HA.
7. Prowadź nadzór nad GitHub Actions **w ramach bieżącego zadania** do sukcesu lub konkretnej, wykazanej blokady. Gdy run się nie powiedzie, odczytaj logi, popraw przyczynę, ponów weryfikację. Nie przerzucaj rutynowego monitorowania na użytkownika i nie deklaruj sukcesu po samym wyzwoleniu runa. Nie obiecuj pracy w tle, jeśli środowisko jej nie obsługuje.
8. Nigdy nie przenoś istniejącego taga wersji ani nie nadpisuj opublikowanego wydania. Nie wydawaj nowej paczki pod tym samym numerem. Gdy tag istnieje bez wydania, sprawdź **oryginalny commit taga** i wznów proces bez fałszowania historii.
9. Dokumentacyjne oraz zmiany narzędzi deweloperskich poza pakietem integracji nie wymagają podnoszenia wersji ani instalacji HACS. Nie publikuj przypadkowego wydania tylko dlatego, że zmieniła się instrukcja.
   Przed usuwaniem starych wydań zweryfikuj pięć punktów rollbacku. **Przed każdą operacją na wydaniach sprawdź regułę chronionego punktu przywracania.** Polityka retencji i bezterminowa ochrona stabilnego wydania: [REQUIREMENTS — stabilne wydanie](requirements/REQUIREMENTS.md#stabilne-wydanie-i-bezterminowa-retencja--decyzja-użytkownika-06112026).

## Raport końcowy
10. Podaj commit/PR, zakres zmian, dokładnie wykonane testy i ich wyniki oraz ewentualne ograniczenia. Przy wydaniu podaj **link do GitHub Release** i listę zweryfikowanych aktywów. Jeśli publikacja się nie udała, napisz wprost **NIEGOTOWE**, wskaż wynik workflow i jednoznaczny błąd — bez sugerowania, że merge oznacza gotową wersję.

## Nawigacja po kodzie i utrzymanie indeksu

- Zacznij od mapy funkcjonalnej w README.md; wyszukuj w [CODE_MAP.json](CODE_MAP.json) tylko pasujące pliki, symbole i statyczne zależności lokalne. Lokalnie: `python3 scripts/update_code_map.py --find <fragment>`. Potwierdź dopasowania i istotne odwołania w bieżącym kodzie; rozszerzaj zakres tylko w razie potrzeby. Indeks nie jest pełnym grafem wywołań; dopasowania JS/HTML/SQL są heurystyczne.
- Po zmianie źródeł dodaj do indeksu Git nowe/przeniesione pliki, uruchom `python3 scripts/update_code_map.py` i `python3 scripts/update_code_map.py --check`, dołącz wygenerowany indeks do tego samego commita. Oddzielny workflow Code map freshness wykrywa nieaktualność, nie wdraża i nie zapisuje zmian. Nie edytuj indeksu ręcznie ani nie dołączaj do artefaktów produkcyjnych.
- Mapa odpowiedzialności i odsyłacze pozostają w README.md. Aktualizuj kanoniczny dokument tematyczny zamiast kopiować wymagania.
