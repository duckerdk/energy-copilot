# Energy Co-Pilot

Integracja Home Assistant do ekonomicznego sterowania magazynem energii i falownikiem Deye przez istniejące encje i usługi HA. Planer optymalizuje koszt zakupu energii, przychody ze sprzedaży PV, zużycie baterii i ryzyko prognoz. Plan powstaje co 15 minut na podstawie **opublikowanych cen i dostępnych prognoz**, bez zgadywania brakujących danych.

**Aktualna wersja:** [manifest.json](custom_components/energy_copilot/manifest.json) · **Instalacja HACS:** [GitHub Releases](https://github.com/duckerdk/energy-copilot/releases) · **Wymagany Home Assistant:** 2026.10 lub nowszy (obsługa zmiany formatu prognozy PV w HA 2026.11).

**Zatwierdzony punkt przywracania:** [stabilne wydanie i zasady retencji](requirements/REQUIREMENTS.md#stabilne-wydanie-i-bezterminowa-retencja--decyzja-użytkownika-06112026).

## Instalacja

1. W HACS dodaj `https://github.com/duckerdk/energy-copilot` jako repozytorium typu **Integration**.
2. Zainstaluj najnowszy opublikowany Release, uruchom ponownie Home Assistant i dodaj Energy Co-Pilot w **Ustawienia → Urządzenia i usługi**.
3. W **Energy Co-Pilot → Konfiguruj** wybierz `dry_run` (symulacja) albo świadomie aktywuj `automatic` (sterowanie). **Automatic control ARM / STOP** pozwala zatrzymać zapisy.
4. Po aktualizacji sprawdź w pobranej diagnostyce `installed_version`, `installed_build.tag` i `installed_build.integrity`. Dla oficjalnej paczki oczekiwane jest `payload_matches_build_info`.

Do cofnięcia aktualizacji wybierz wcześniejszą dostępną wersję w HACS, uruchom ponownie HA i zweryfikuj tag. Ręczne kopiowanie folderu integracji nie zapewnia metadanych pochodzenia paczki.

## Jak działa i źródła danych

Zasady trybów, ekonomii, SOC, sterowania i bezpieczeństwa: [REQUIREMENTS](requirements/REQUIREMENTS.md), [OPTIMIZATION](requirements/OPTIMIZATION.md) i [EXECUTION](requirements/EXECUTION.md). Aktualna lista encji, jednostki oraz zasady normalizacji: [HA_CONTRACT](requirements/HA_CONTRACT.md).

## Mapa funkcjonalna kodu

| Obszar | Źródła |
| --- | --- |
| Integracja i encje HA | `custom_components/energy_copilot/__init__.py`, `config_flow.py`, `sensor.py`, `switch.py` (w tym samym katalogu) |
| Koordynacja, dane bieżące i wejścia planera | `coordinator.py`, `live_measurements.py`, `planning_inputs.py`, `planning_preview.py` |
| Planowanie i ekonomia | `planner.py`, `horizon_optimizer.py`, `continuous_optimizer.py`, `economic_policy.py`, `robust_strategy.py`, `pv_headroom.py` |
| Prognozy i jakość danych | `load_forecast.py`, `load_statistics.py`, `forecast_history.py`, `forecast_quality.py`, `forecast_accuracy.py`, `history.py`, `home_quality.py`, `recorder_reconstruction.py`, `solar.py`, `quality.py` |
| Sterowanie i TOU | `dynamic_controller.py`, `deye_commands.py`, `tou_projection.py` |
| Diagnostyka, replay i oszczędności | `diagnostics.py`, `replay.py`, `decision_journal.py`, `actual_saving.py`, `audit_economics.py` |
| Modele, walidacja i parametry | `models.py`, `validation.py`, `const.py`, `manifest.json`, `build_info.py` |
| Planner Lab | `tools/planner_lab/` |
| Testy i wydanie | `tests/`, `scripts/build_release.py`, `.github/workflows/` |

Pliki modułów bez pełnej ścieżki są w `custom_components/energy_copilot/`. Szczegółowy indeks symboli i importów: [CODE_MAP.json](CODE_MAP.json).

## Planner Lab i Replay HA

**[Otwórz Planner Lab](https://duckerdk.github.io/energy-copilot/planner-lab/)** — symulacja w przeglądarce przez GitHub Pages, bez instalacji Home Assistant lub Pythona. Można zmieniać ceny, PV, zużycie, SOC, ograniczenia i sprawności, importować JSON/CSV lub pliki TXT cen i Forecast.Solar oraz eksportować wyniki.

**Ważne:** zwykły scenariusz godzinowy wykorzystuje historyczną migawkę taryf N1 z 20.10.2026 i przykładowy profil domu z 19–20.10.2026. Taryfy **nie aktualizują się automatycznie**. W tym trybie importowane ceny z HA traktowane są jako spot.

### Odtworzenie dokładnych danych HA

1. Ustaw `dry_run` i sprawdź status `preview`. W HA wybierz **Energy Co-Pilot → Pobierz diagnostykę**.
2. W Planner Lab otwórz **Replay HA → Wczytaj diagnostykę HA (.json)**. Plik musi zawierać `data.planner_replay`.
3. **Porównaj HA i Lab** kontroluje zgodność oryginalnego wyniku; **Oblicz plan na danych HA** uruchamia optymalizację na zaimportowanych kwadransach.
4. Edytuj ceny zakupu/sprzedaży, prognozy, SOC i parametry baterii, ponownie oblicz plan albo przywróć oryginalne dane. Różnice można wyeksportować.

Replay korzysta z oryginalnych **15-minutowych wejść**, bez ponownego doliczania taryf lub generowania prognoz. Dane są przetwarzane lokalnie w przeglądarce. Diagnostyka może zawierać prywatne informacje o instalacji — nie udostępniaj jej publicznie. Lab nie wysyła poleceń do falownika i nie dowodzi fizycznej wykonalności projekcji na sześć TOU.

## Status, aktywność i diagnostyka

- **`sensor.energy_co_pilot_planning_status`:** `monitor` — brak planowania, `blocked` — brak wymaganych danych, `preview` — plan dostępny dla pełnego lub częściowego horyzontu.
- **Aktywność HA (Logbook):** chronologiczne decyzje, wykonane zapisy, blokady i odzyskiwanie sterowania; **Logi systemowe → Core:** ostrzeżenia i błędy oraz komunikaty INFO (zależnie od poziomu logowania).
- **Pobierz diagnostykę integracji (standard):** pełny aktualny Replay HA, ostatnie 200 zdarzeń audytu i do 500 wcześniejszych wpisów dotyczących błędów, blokad, odzyskania i zmian statusu; raport zawiera informację o ewentualnym ucięciu wcześniejszych incydentów. Jeśli pierwszy odczyt nie powiedzie się po inicjalizacji koordynatora, dostępny jest uproszczony raport z błędem i tym samym ograniczonym dziennikiem.
- **Pełny dziennik:** **Ustawienia → Urządzenia i usługi → Energy Co-Pilot → Urządzenia → Energy Co-Pilot → Pobierz diagnostykę urządzenia** (natywny eksport HA). Zawiera wszystkie zachowane zdarzenia; może być większy i zawiera prywatne informacje o instalacji. Jest odrębny od standardowego raportu używanego przez Replay HA.
- **Retencja od 2.0.6:** do 30 dni i maks. 30 000 zapisów; powtarzające się nieistotne rewizje tego samego działania w tym samym kwadransie są scalane z zachowaniem pierwszego czasu, pierwotnego planu, ostatniego stanu oraz licznika rewizji. Zmiany rodzaju działania, znaczące korekty energii/SOC/prądu, zapisy, blokady i błędy pozostają osobnymi zdarzeniami. Starszej historii utraconej przed aktualizacją nie można automatycznie odzyskać.
- **HA 2026.11:** `forecast_solar.get_forecast.wh_period` używa początku przedziału zamiast końca; parser dobiera format do Core. **Od 2.0.5 niezerowa energia w pierwszym przedziale po wschodzie słońca nie blokuje uzupełnienia brakujących godzin nocnych**, jeżeli pierwsze `watts` to 0 W i wschód jest potwierdzony geometrią PV. Starsze prognozy pozostają odczytywane z oryginalną semantyką dzięki migracji archiwum do formatu 3. Nie podmieniaj dawnych danych na dane przeliczone nowym formatem.
- **`sensor.energy_co_pilot_modeled_saving`:** oszczędność *modelowana* względem scenariusza bez cykli magazynu — **nie** potwierdzona oszczędność względem rzeczywistej pracy Deye.

## Dokumentacja projektu

| Dokument | Zakres |
| --- | --- |
| [REQUIREMENTS](requirements/REQUIREMENTS.md) | Wiążące decyzje użytkownika i polityka sterowania |
| [HA_CONTRACT](requirements/HA_CONTRACT.md) | Encje, ceny, jednostki i jakość danych |
| [OPTIMIZATION](requirements/OPTIMIZATION.md) | Model energii, ryzyka i kosztu |
| [EXECUTION](requirements/EXECUTION.md) | TOU, zapisy, recovery i bezpieczeństwo |
| [VALIDATION](requirements/VALIDATION.md) | Regresje i kryteria odbioru |
| [OPEN_ITEMS](requirements/OPEN_ITEMS.md) | Aktualne sprawy niepotwierdzone na realnym HA |
| [AGENTS](AGENTS.md) | Instrukcje pracy dla Codexa |

## Testy i publikacja

```sh
python3.14 -m venv .venv
.venv/bin/pip install -r requirements-test.txt
.venv/bin/ruff check custom_components tests scripts/build_release.py
.venv/bin/ruff format --check custom_components tests scripts/build_release.py
.venv/bin/pytest --cov=custom_components.energy_copilot --cov-report=term-missing
.venv/bin/python scripts/check_docs.py
```

Wydania HACS buduje [publish-version-on-main.yml](.github/workflows/publish-version-on-main.yml) z niezmiennego taga. **Merge i zielone CI nie oznaczają opublikowanego wydania.** Weryfikuj Release oraz aktywa `energy_copilot.zip`, `BUILD_INFO.json` i `SHA256SUMS`. Zmiany dokumentacji nie wymagają nowej wersji integracji.
