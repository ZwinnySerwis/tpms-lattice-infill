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
- Last commit: `a335599 Add initial handoff briefing for next agent` (kolejny commit dopisuje URL zdalnego repo)
- Remote: pushed `https://github.com/ZwinnySerwis/tpms-lattice-infill`

### Paste prompt
> Przeczytaj @HANDOFF.md — tylko najnowszy wpis (ostatni, z datą) jest aktualny; starsze to historia. Potem otwórz pliki z sekcji Read next i krótko potwierdź, że rozumiesz stan. Nie powtarzaj zamkniętych decyzji. Zaczynamy od: doprecyzowania kryterium ścian wertykalnych i celu mechanicznego, wyboru stosu CAD/Python oraz analizy tpms_Woven.step i tpms_X.step.

---

## 2026-12-29

### For the next agent
Read this file first — **only the latest dated section** is current. Older sections are history. Then skim the files in **Read next**. Do not re-litigate closed decisions. Continue from **Next**.

### Goal
Zaprojektowanie i zoptymalizowanie w 100% samonośnego metamateriału wypełnienia 3D (FDM: `sheet`, metal SLM / SLA / SLS: `lattice`) pod **maksymalizację sprężystości i udarności** w materiałach kruchych przy udarze (**PETG** oraz **metal SLM**) — bez mostków wewnętrznych, bez zwisów `<45°` (`∧` zamiast `∩`), z eliminacją/minimalizacją ścian pionowych `90°`.

### Closed decisions
- Cel mechaniczny: **sprężystość i wysoka udarność (odporność na mikrowady)**, nie sztywność. Materiały docelowe: **PETG (FDM)** i **metal SLM** (stąd rygorystyczne kryteria `<45°` bez podpór wewnętrznych).
- **Korekta mechaniki pękania (twarda reguła):** nie wystarczy duże pole pod wykresem $\int\sigma\,\mathrm{d}\varepsilon$ — dla kruchych druków PETG/SLM z mikroporami kluczowy jest **łagodny, płaski początek krzywej $\sigma(\varepsilon)$** (niski $E^*$, „miękkie wejście”), długie rozpiętości między węzłami i brak ostrych karbów (zaokrąglenia wewnętrzne).
- Zaakceptowane kierunki geometryczne dla kratownic: **rozciągnięcie w osi Z** (`α ≈ 1.5–1.7`, bo przekątna sześcianu to tylko `35.26°`), **przekrój rombowy/łzowy `◇`/`∧`** z łagodnym promieniem (usuwa brzuch `<45°` i pionowe boki `90°`) oraz **pary komórek prawo/lewoskrętnych** (znoszą moment globalny, pozwalają na *chiral twist buckling*, Fang et al. *Nature* 2025 `10.1038/s41586-025-08658-z`).
- Zainstalowano lokalny stos open-source w `${GEMCAD_DATA_DIR}/venv` (`C:\Users\Kleszcz\.gemini\antigravity\plugin_data\cad\venv`): `build123d 0.12.0`, `cadquery-ocp 7.9.3.1.1`, `trimesh 5.1.1`, `manifold3d 3.5.4`, `numpy`, `scipy`, `matplotlib`, `ezdxf`.
- Duże binarne eksporty `output/**/*.stl`, `output/**/*.step`, `output/**/*.3mf` są ignorowane w `.gitignore` (odtwarzalne ze skryptów w `src/`), bo `04_lattice_chiral_x_diamond.stl` miał `104 MB` (> limit 100 MB GitHub).

### Done
- Skopiowano i zbadano bazowe modele Michała z SolidCraft: `input/tpms_Woven.step` i `input/tpms_X.step` (oba to chiralne `lattice` z ramionami S-kształtnymi; w `tpms_Woven.step` wykryto pozostały sześcian `Solid_46` `64 000 mm³`; oba miały ~`34%` zwisów w dół w paśmie `30–45°`, `p5 ≈ 33°` przez kąt przekątnej sześcianu `35.26°`).
- Wygenerowano 4 prototypy 3D (`src/generate_sheet_prototypes.py`, `src/generate_chiral_x_diamond.py`) + raporty kątów (`output/prototypes/sheet_stats.json`, `chiral_x_stats.json`) + podglądy PNG (`01..04_preview.png`):
  - `01_sheet_tiled_helicoid`: gęstość `29.6%`, `45–75° = 87.4%`, `85–90° = 1.7%`, zwis dół `<45° = 7.1%` (`p5 = 40.1°`)
  - `02_sheet_miura_accordion`: gęstość `19.9%`, `45–75° = 84.3%`, `85–90° = 2.4%`, zwis dół `<45° = 11.5%` (`p5 = 29.8°`, watertight)
  - `03_sheet_gothic_tpms`: gęstość `16.8%`, `45–75° = 52.9%`, `85–90° = 13.6%`, zwis dół `<45° = 8.1%` (watertight)
  - `04_lattice_chiral_x_diamond`: gęstość `4.6%`, `45–75° = 89.9%`, `85–90° = 2.2%`, zwis dół `<45° = 4.1%` (`p5 = 47.1°`!)
- Zbudowano działającą 100% offline przeglądarkę 3D WebGL (`viewer/lattice_viewer.html` + `viewer/viewer_data.js`, `9.09 MB`, zero CDN) z mapą kątów (`<45°` czerwony, `45–75°` zielony, `75–90°` niebieski) i suwakiem cięcia warstwowego Z.

### Next
- Zebrać feedback Michała po obejrzeniu 4 prototypów w `viewer/lattice_viewer.html` — wybrać 1–2 faworytów (osobno pod FDM `sheet` i SLM `lattice`).
- Dopracować wybrane geometrie pod realne parametry PETG (dysza `0.4 mm`, ściana `0.8–1.2 mm`) i SLM metal:
  - w `04_lattice_chiral_x_diamond`: zastąpić kuliste węzły (`Sphere`) węzłami stożkowo-rombowymi `◇` (zbije zwis `<45°` z `4.1%` do ~`0%`) i naprawić czystą unię siatki (obecny STL po `manifold3d` ma mikroszczeliny siatki; zrobić czystą 1-bryłową siatkę watertight).
  - w `01_sheet_tiled_helicoid`: rozrzedzić gęstość (`~12–18%`, większy skok `lam`) i domknąć 1 mikroszczelinę na szwie `r=0`.
  - w `02_sheet_miura_accordion`: zaostrzyć lekko grzbiety fałd lub wydłużyć `Lz`, aby zbić zwis `<45°` poniżej `3%`.
- Wygenerować testowe kostki gotowe do druku (PETG / SLM) i opcjonalnie uruchomić porównawczą symulację FEA (ugięcie, początkowy moduł $E^*$, koncentracja naprężeń von Misesa).

### Read next
- `viewer/lattice_viewer.html` — interaktywny podgląd 3D wszystkich 4 prototypów (offline).
- `output/prototypes/sheet_stats.json` i `output/prototypes/chiral_x_stats.json` — pełne metryki kątowe i gęstości.
- `src/generate_sheet_prototypes.py` — generator 3 powłok `sheet` (Marching Tetrahedra w NumPy).
- `src/generate_chiral_x_diamond.py` — generator kratownicy `04 Chiral X-Lattice v2` w Build123d.

### Git
- Branch: `master`
- Last commit: `e857d4d Add STEP analysis, 4 elastic lattice/sheet prototypes, and offline 3D viewer` (kolejny commit dodaje wpis w `HANDOFF.md`)
- Remote: pushed `https://github.com/ZwinnySerwis/tpms-lattice-infill`

### Paste prompt
> Przeczytaj @HANDOFF.md — tylko najnowszy wpis (ostatni, z datą 2026-12-29) jest aktualny; starsze to historia. Potem otwórz pliki z sekcji Read next i krótko potwierdź, że rozumiesz stan. Nie powtarzaj zamkniętych decyzji. Zaczynamy od: omówienia mojego wyboru 1–2 faworytów po obejrzeniu viewer/lattice_viewer.html i dopracowania ich parametrów pod PETG (FDM) oraz metal SLM.
