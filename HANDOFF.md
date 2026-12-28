# Handoff

## 2026-12-28

### For the next agent
Read this file first — **only the latest dated section** is current. Older sections are history. Then skim the files in **Read next**. Do not re-litigate closed decisions. Continue from **Next**.

### Goal
Zaprojektowanie i wygenerowanie w 100% samonośnej, łatwej w druku 3D struktury wypełnienia bryły (FDM: `sheet`, SLA/SLS: `lattice`) bez mostków wewnętrznych, bez kątów `<45°` względem podłoża i bez ścian wertykalnych.

### Closed decisions
- Przestrzeń robocza: `C:\Users\Kleszcz\.gemini\antigravity\scratch\tpms-lattice-infill` (lokalne repo Git, gałąź `master`).
- Podział technologiczny: FDM → `sheet`, SLA/SLS → `lattice`.
- Kryteria drukowalności: 100% samonośne, brak mostków wewnętrznych, brak kątów `<45°` względem podłoża, ściany wertykalne nieakceptowalne (wymaga doprecyzowania, czy chodzi dosłownie o zakaz pionu `90°`, czy o ściany poziome `0°`).
- Zainstalowano wtyczkę **CAD and Simulation** (`v0.6.20`); kernele open-source (Build123d/OCCT) i sidecar viewer nie są jeszcze zainstalowane.
- 3 koncepcje startowe Michała: `tpms_Woven.step`, `tpms_X.step` (oba na Pulpicie, eksport z SolidCraft, ~12.5 MB, ok. 40×40×40 mm) oraz spirala Archimedesa startująca od wartości ujemnej przy pierwszym przecięciu z dodatnią, wyciągnięta z obrotem pod kątem 45° (stałe 45° na skrzydłach, uwaga na mały poziomy grzbiet i pionowy skręcony rdzeń na osi Z).

### Done
- Utworzono strukturę katalogów i repozytorium Git (`README.md`, `.gitignore`, `docs/`, `src/`, `input/`, `output/`, `tests/`).
- Sprawdzono gotowość wtyczki CAD (`gemcad_status`) i zlokalizowano `C:\Users\Kleszcz\Desktop\tpms_Woven.step` oraz `C:\Users\Kleszcz\Desktop\tpms_X.step`.
- Przeprowadzono wstępną burzę mózgów: zdiagnozowano czemu klasyczne TPMS łamią regułę 45° oraz zaproponowano kierunki dla SLA/SLS (rozciągnięty w Z Diamond / BCC / Rhombic Dodecahedron / Cubic `[111]` pod 45°–50°, podwójna helisa) i FDM (kafelkowana przeciwbieżna helikoida stożkowa, powłoki `{111}` / Miura-ori / 3D Chevron pod 54.7°, gotycki TPMS).

### Next
- Doprecyzować kryterium „ścian wertykalnych” (zakaz pionu `90°` vs poziom `0°`) oraz cel mechaniczny wypełnienia (sztywność/masa, elastyczność/TPU, przepływ/ciepło, szybkość druku).
- Wybrać stos narzędziowy (open-source Build123d/OCCT + Python/trimesh przez `gemcad_setup` vs lokalny CAD komercyjny / SolidCraft).
- Przenieść/skopiować `tpms_Woven.step` i `tpms_X.step` do `input/` i policzyć analizę kątów ścianek (histogram zwisów).
- Zbudować pierwszy parametryczny prototyp generatora w `src/` z weryfikacją geometrii w `tests/`.

### Read next
- `README.md` — struktura katalogów projektu.
- `C:\Users\Kleszcz\Desktop\tpms_Woven.step` — pierwszy referencyjny model lattice Michała (SolidCraft, ~12.5 MB).
- `C:\Users\Kleszcz\Desktop\tpms_X.step` — drugi referencyjny model lattice Michała (SolidCraft, ~12.5 MB).

### Git
- Branch: `master`
- Last commit: `cc2f218 Initialize TPMS lattice infill workspace layout` (`HANDOFF.md` zacommitowany bezpośrednio po nim)
- Remote: brak GitHuba (zapytano użytkownika, oczekiwanie na decyzję)

### Paste prompt
> Przeczytaj @HANDOFF.md — tylko najnowszy wpis (ostatni, z datą) jest aktualny; starsze to historia. Potem otwórz pliki z sekcji Read next i krótko potwierdź, że rozumiesz stan. Nie powtarzaj zamkniętych decyzji. Zaczynamy od: doprecyzowania kryterium ścian wertykalnych i celu mechanicznego, wyboru stosu CAD/Python oraz analizy tpms_Woven.step i tpms_X.step.
