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

---

## 2026-12-29 16:53

### For the next agent
Read this file first — **only the latest dated section** is current. Older sections are history. Then skim the files in **Read next**. Do not re-litigate closed decisions. Continue from **Next**.

### Goal
Dokończenie fazy doboru i parametryzacji w 100% samonośnych, wysoce sprężystych i udaroodpornych struktur wypełnienia 3D dla **PETG (FDM)** i **metalu SLM** (bez mostków `<45°`, minimalizacja pionu `90°`, płaski początek krzywej $\sigma(\varepsilon)$) oraz przejście do generowania produkcyjnych próbek STL/STEP i weryfikacji FEA.

### Closed decisions
- **Zatwierdzone parametry 4 obecnych rodzin (Michał uznał je za wystarczająco dopracowane na tym etapie):**
  1. **OGD v2 (`Sheet` i `Skeletal`):** 2-członowy przekątny Schwarz-D $C_k(x-y)S_k(z)+S_k(x+y)C_k(z)$, **`2×2`, `α_z = 1.50×`, `k = 1.00`, `gothic = 0.00`, `thick = 2.7 mm`** (2 niezależne otwarte labirynty `50/50`). *(Uwaga: w `parametric_studio.html` zapisać te zaktualizowane defaults z ostatniego zrzutu — obecnie w pliku są jeszcze `α_z=1.75, gothic=0.55, thick=3.0`.)*
  2. **Voronoi D1/D2 — WYŁĄCZNIE `Skeletal`** (`Sheet` odrzucony przez Michała!): baza **`Pręty D1/D2`**, metryka **`L2 (gładka)`**, **`wz = 0.80`, `α_z = 1.75×`, `thick = 3.0 mm`**. *(Zaktualizować defaults w `parametric_studio.html`, gdzie jeszcze jest `Sheet` + `Stożek`.)*
  3. **Chiral X:** `Romb ◇`, `2×2` przeciwbieżne, **`α_z = 1.50×`, `swirl = 4.2 mm`, `w = 2.5 mm`, `h = 2.8 mm`, `smin = 1.6 mm`**.
  4. **Chiral Woven (Faworyt #1 Michała — „woven całkowicie wymiata”):** prawdziwa topologia z naprawionego `input/tpms_Woven.step` (`142 KB`, 36 czystych łuków toroidalnych — 4 łuki na komórkę omijające środek **bez węzła centralnego**, 2× dłuższa swobodna droga ugięcia). Zapisane parametry: `Romb ◇`, `2×2` przeciwbieżne, **`α_z = 1.50×`, `bow = 10.0 mm`, `w = 2.5 mm`, `h = 2.8 mm`**.
- **Odkryty nowy kandydat TPMS (#1 w benchmarku 12 rodzin): Oktaedryczny / Ostry Schwarz-P (`Tri-Schwarz-P`: $T(x)+T(y)+T(z)=0$, orientacja `[001]`)** — bez rozciągania (`α_z = 1.00`) 100% faset ma `54.7°`, a przy lekkim `α_z = 1.20` osiąga **`91.8%` (`Sheet`) / `95.9%` (`Skeletal`) w `45–75°`**, tylko **`0.8–1.4%` pionu `85–90°`**, **`0.9–3.5%` zwisów `<45°`** (`p5 = 50.0°`) i **2 niezależne labirynty `50/50`**!
- **Odrzucone kierunki TPMS (przetestowane numerycznie, nie wracać):** obrócony `[111]` `Tri-P` (`16.2%` poziomych sufitów `0°`), `Tri-I-WP`, `Tri-Split-P`, `Tri-FRD`, `Tri-Lidinoid`, `Tri-Neovius [111]`, `Twisted Tri-P`.

### Done
- Zaktualizowano `viewer/lattice_viewer.html` o przełącznik **Perspektywa / Ortogonalny** oraz interaktywny **ViewCube** (`3×3` strefy na ścianach/krawędziach/narożnikach) i dodano 5. model (`viewer_data.js`, `10.38 MB`).
- Zbudowano 100% offline **Parametryczne Studio 3D** (`viewer/parametric_studio.html`) z przeliczaniem Marching Tetrahedra na żywo w JS, suwakami parametrów, `ViewCube`, rzutem ortogonalnym, mapą kątów, suwakiem cięcia Z oraz przyciskiem **`⬇ Pobierz aktualny STL`**.
- Naprawiono `Chiral X` (`04`) i zbudowano czysty 1-bryłowy SDF (`src/generate_chiral_lattices.py`, `watertight = True`, `components = 1`).
- Zbadano naprawiony `input/tpms_Woven.step` (`142 KB`, 36 czystych łuków `TORUS` `R=56 mm, r=3.75 mm`, otwór centralny `Ø 16.5 mm`, zero węzła centralnego) i odwzorowano dokładnie tę topologię w `Chiral Woven` w `parametric_studio.html`.
- Przebudowano `OGD` na 2-członowy przekątny Schwarz-D (spadek zwisów `<45°` z `9.7%` → `4.5%`, `p5 = 46.5°`) i `Voronoi` na `Pręty D1/D2` (usunięcie poziomych czerwonych poprzeczek; `d<45° = 3.9%`, `p5 = 47.7°`).
- Przeprowadzono benchmark numeryczny 12 nowych rodzin TPMS — wyłoniono **faworyta `Tri-Schwarz-P`** (plus opcjonalnie `Tri-Gyroid` i `Tri-Fischer-Koch S`).

### Next
- Potwierdzić z Michałem dodanie **`Tri-Schwarz-P`** (oraz opcjonalnie **`Tri-Gyroid`**) jako nowych zakładek z suwakami do `viewer/parametric_studio.html`.
- Zaktualizować w `viewer/parametric_studio.html` zapisane domyślne presety z ostatnich zrzutów Michała:
  - `OGD`: `az = 1.50`, `k = 1.00`, `gothic = 0.00`, `thick = 2.7`
  - `Voronoi D1/D2`: `base = "struts"`, `metric = "l2"`, `mode = "skel"`, `wz = 0.80`, `az = 1.75`, `thick = 3.0` (usunąć lub ukryć nielubiany `Sheet` jeśli Michał potwierdzi)
- Przejść do generowania produkcyjnych próbek testowych wysokiej rozdzielczości (`.STL`/`.STEP`) dla faworytów (**`Chiral Woven`**, **`Tri-Schwarz-P`**, **`OGD v2`**, **`Voronoi Skeletal`**) wyskalowanych pod realne PETG (dysza `0.4 mm`) i metal SLM, oraz uruchomić porównawcze testy ugięcia/naprężeń w FEA (CalculiX).

### Read next
- `viewer/parametric_studio.html` — interaktywne studio 3D z suwakami (główne narzędzie pracy).
- `input/tpms_Woven.step` — naprawiony referencyjny model Michała (36 łuków toroidalnych bez węzła centralnego).
- `src/generate_sheet_prototypes.py` i `src/generate_chiral_lattices.py` — generatory wysokiej rozdzielczości (Python + NumPy + Marching Tetrahedra).
- `output/prototypes/03_ogd_v2_diamond_preview.png`, `06_strut_voronoi_diamond_preview.png`, `05_preview.png` — podglądy kontrolne.

### Git
- Branch: `master`
- Last commit: `1a4a7ad Add parametric 3D studio, OGD v2, Strut-Voronoi, clean Chiral X/Woven, and fixed tpms_Woven` (kolejny commit dopisuje ten wpis w `HANDOFF.md`)
- Remote: pushed `https://github.com/ZwinnySerwis/tpms-lattice-infill`

### Paste prompt
> Przeczytaj @HANDOFF.md — tylko najnowszy wpis (ostatni, z datą 2026-12-29 16:53) jest aktualny; starsze to historia. Potem otwórz pliki z sekcji Read next i krótko potwierdź, że rozumiesz stan. Nie powtarzaj zamkniętych decyzji. Zaczynamy od: dodania Tri-Schwarz-P (i opcjonalnie Tri-Gyroid) do viewer/parametric_studio.html, zapisania zaktualizowanych presetów OGD i Voronoi Skeletal oraz przejścia do próbek pod PETG i SLM.

---

## 2026-12-30

### For the next agent
Read this file first — **only the latest dated section** is current. Older sections are history. Then skim the files in **Read next**. Do not re-litigate closed decisions. Continue from **Next**.

### Goal
Dokończenie dostrajania w 100% samonośnych, sprężystych i udaroodpornych struktur wypełnienia 3D (`40×40×40 mm` + opcjonalny `baseplate 4 mm` → `40×40×44 mm`) dla **PETG (FDM)** i **metalu SLM**, wyeksportowanie produkcyjnych próbek STL i przeprowadzenie porównawczych testów druku / FEA (płaski początek $\sigma(\varepsilon)$, minimalna koncentracja naprężeń, brak dużych czerwonych pól mostków `<45°`).

### Closed decisions
- **7 rodzin parametrycznych w `viewer/parametric_studio.html`**, wszystkie kafelkowane w stałej bryle testowej **`40×40×40 mm`** (`1×1 / 2×2 / 3×3`, `X,Y ∈ [-20, 20]`, `Z ∈ [0, 40]`):
  1. **Ostry Schwarz-P (`tri_p`)**
  2. **Ostry Diament (`ogd`)** *(przemianowany z `OGD · Diament TPMS` dla spójności nazw)*
  3. **Ostry Gyroid (`tri_gyroid`)** — z tłumieniem członów Z (`γ_z`, dom. `0.55`) i ostrzeniem kalenic (`1 − 0.85·gothic`, dom. `gothic = 0.85`, `k = 0.00`)
  4. **Ostry Fischer-Koch S (`tri_fks`)** — z tłumieniem członu `C_k(2k_z z)` (`γ_z`, dom. `0.35`) i ostrzeniem kalenic (`1 − 0.85·gothic`, dom. `gothic = 0.80`, `k = 0.00`)
  5. **Voronoi D1/D2 (`l1`)** — okresowo prekomputowany (`D1` + przesunięcie `(½,½,½)`), domyślnie `Skeletal`, `Pręty D1/D2`, `L2`, `wz = 0.80`, `α_z = 1.75`, `t = 3.0 mm`
  6. **Chiral X (`chiral_x`)** — przekrój romb `◇` / koło, `swirl` w `%` rozstawu komórki (`10.5%`), przeciwbieżne XY
  7. **Chiral Woven (`chiral_woven`)** — czysta translacja w XY (zgodnie z `input/tpms_Woven.step`, zero zderzeń sąsiednich komórek w `3×3`), odbicie lustrzane co warstwę Z (`(-1)^iz`), `bow` w `%` rozstawu (`25%`), skalowany `kBlend = min(0.35·w, 0.05·pitch)`
- **Kluczowe kryterium drukowalności (doprecyzowane przez Michała):** nie wystarczy sam łączny `%` zwisu `<45°` — krytyczne jest **pole powierzchni pojedynczego ciągłego czerwonego mostka** (np. `8%` zwisu skupione w dużych płatach w `F-KS` uniemożliwiało druk).
- **Standard eksportu próbek:** bryła `40×40×40 mm` bez podstawki lub **`40×40×44 mm`** z opcjonalnym **baseplate `4 mm`** (domyślnie WYŁ, po włączeniu eksportowany jako jedna szczelna bryła STL `*_40x40x44_bp4mm.stl`, nie zafałszowuje metryk siatki).
- **Ustalenia UI `viewer/parametric_studio.html`:**
  - Domyślna szerokość panelu bocznego `480px` z płynną regulacją uchwytem (`340–760 px`, dwuklik = `480px`, `localStorage`) i skalowaniem pionowym na `100vh`.
  - Domyślny rzut: **Ortogonalny**; pan pod **MMB** (bez Shift); blok `Kamera (Reset / Auto-obrót)` usunięty.
  - Rozdzielczości: **Szybka (`48³`, domyślna)** i **Wysoka (`80³`)**.
  - **Pomiary na żywo** nad **Parametrami geometrii**, dolny wiersz w kolejności paska procentowego (`Zwis dół <45°` · `Pasmo 45–75°` · `Pion 85–90° / ≥75°`), górny (`Gęstość wzgl.` · `Wymiary [mm]` · `Czas generacji`).
  - **Domyślne (dla wzoru):** `Zapisz domyślne` nadpisuje punkt powrotu dla przycisku `Przywróć` (`localStorage`); `Shift+klik` na `Przywróć` resetuje do ustawień pierwotnych.
  - **Opisy techniczne (bez ciekawostek):** domyślnie zwinięte (tylko pełna nazwa + opis słowny geometrii); po rozwinięciu widać wzór matematyczny i objaśnienie każdego parametru.

### Done
- Przebudowano kompletnie `viewer/parametric_studio.html` (100% offline, brak zewnętrznych zasobów):
  - Dodano 3 nowe rodziny TPMS (`Ostry Schwarz-P`, `Ostry Gyroid`, `Ostry Fischer-Koch S`) + kafelkowanie wszystkich 7 rodzin do stałego `40×40×40 mm` + opcjonalny `Baseplate 4 mm` (`40×40×44 mm`).
  - Naprawiono dziurawe ściany w `Ostry Schwarz-P` (i cienkich powłokach TPMS) przez dokładny ekstraktor `extractSheetIsosurface` z rozcinaniem czworościanów w `sd = 0` — zweryfikowane `open = 0` nawet przy ściance `0.6 mm` na `48³`.
  - Zredukowano duże czerwone mostki w `Ostry Gyroid` (`d<45: 9.3% → 4.6%`, maks. płat `19 → 4.9 mm²`) i `Ostry Fischer-Koch S` (`d<45: 10.8% → 5.2%`, maks. płat `90 → 8.6 mm²`).
  - Naprawiono `Chiral Woven` (odbicie lustrzane w Z + brak kolizji w XY w `3×3`, `dens 3×3: 48.4% → 19.2–30.6%`, `vert: 4.1–4.7%`, symetria `meanZ = 19.997 mm`).
  - Przyspieszono `Voronoi D1/D2` (periodyczna komórka `D1` + trilinear) i `Chiral X/Woven` (siatka koszykowa `8×8×8`) pod płynną pracę na `48³` i `80³`.
  - Przeprojektowano UI (panel `480px` z resizerem, 4 podpisane karty, zwijane opisy techniczne, domyślny rzut ortogonalny, MMB pan, zapisywanie domyślnych per wzór).
- Zweryfikowano wszystkie zmiany w Node (`node --check`, komplet ID DOM, testy szczelności `open = 0`, dokładne bbox `40×40×40` i `40×40×44`, symetria `Chiral Woven`).

### Next
- Przetestować w przeglądarce po ostatnich poprawkach `Ostry Gyroid`, `Ostry Fischer-Koch S`, `Chiral Woven (3×3)` oraz `Ostry Schwarz-P` (z `Baseplate 4 mm` i przy `Wysoka 80³`) i zebrać finalne dopracowania / zapisane przez Michała presety.
- Wyeksportować finalny zestaw próbek STL `40×40×40` / `40×40×44 mm` (w `80³` z `parametric_studio.html` lub w jeszcze wyższej rozdzielczości ze skryptów Python) pod druk testowy PETG (FDM) i metal SLM.
- Opcjonalnie: dodać metrykę największego pojedynczego czerwonego mostka (jeśli będzie potrzebna na żywo) oraz uruchomić porównawczą symulację FEA (CalculiX) wybranych 3–4 faworytów pod kątem płaskiego początku krzywej $\sigma(\varepsilon)$ i udarności.

### Read next
- `viewer/parametric_studio.html` — główne interaktywne studio 3D (wszystkie 7 rodzin, ekstraktor `extractSheetIsosurface`, `baseplate 4 mm`, UI).
- `input/tpms_Woven.step` — naprawiony referencyjny model Michała (36 łuków toroidalnych bez węzła centralnego, translacja XY).
- `src/generate_sheet_prototypes.py` i `src/generate_chiral_lattices.py` — starsze generatory Python/NumPy (do ew. synchronizacji z finalnymi wzorami ze studia przy eksporcie ultra-high-res lub FEA).

### Git
- Branch: `master`
- Last commit: `4275ee8 Upgrade parametric studio to 7 tiled 40mm families, pinhole-free sheets, baseplate, and resizable UI` (kolejny commit dopisuje ten wpis w `HANDOFF.md`)
- Remote: pushed `https://github.com/ZwinnySerwis/tpms-lattice-infill`

### Paste prompt
> Przeczytaj @HANDOFF.md — tylko najnowszy wpis (ostatni, z datą 2026-12-30) jest aktualny; starsze to historia. Potem otwórz pliki z sekcji Read next i krótko potwierdź, że rozumiesz stan. Nie powtarzaj zamkniętych decyzji. Zaczynamy od: przeglądu poprawionych wzorów w viewer/parametric_studio.html (Gyroid, F-KS, Chiral Woven 3×3, Ostry Schwarz-P, baseplate 4 mm) i przygotowania finalnych próbek STL pod druk testowy PETG/SLM oraz ewentualne porównanie FEA.


---

## 2026-12-30 18:11

### For the next agent
Read this file first — **only the latest dated section** is current. Older sections are history. Then skim the files in **Read next**. Do not re-litigate closed decisions. Continue from **Next**.

### Goal
Walidacja i porównanie w 100% samonośnych, wysoce sprężystych i udaroodpornych struktur wypełnienia 3D (`40×40×40 mm`, opcjonalnie `+4 mm` baseplate → `40×40×44 mm`) dla **PETG (FDM)** i **metalu SLM** — przejście z etapu projektowania geometrii w `viewer/parametric_studio.html` do prawdziwych symulacji FEA (jednoosiowe ściskanie: moduł efektywny $E^*$, koncentracja naprężeń von Misesa $\sigma_{\max}/\sigma_{\text{nom}}$, energia sprężysta $U_{el}$) i produkcyjnych próbek testowych.

### Closed decisions
- **13 rodzin parametrycznych w `viewer/parametric_studio.html`** w ujednoliconej, profesjonalnej nomenklaturze (klucze wewnętrzne i zapisane `localStorage` defaults zachowane):
  - *Główne struktury (9):* `tri_p` (*Schwarz-P Faceted (Tri-P)*), `ogd` (*Schwarz-D Faceted (Diagonal)*), `l1` (*Diamond Voronoi (D1/D2)*), `chiral_woven` (*Chiral Woven Lattice*), `chiral_x` (*Chiral X-Lattice*), `anti_chiral_111` (*3D Anti-Chiral [111]*), `miura_sheet` (*Miura-Ori Cellular Sheet*), `arch_coil` (*Biconical Archimedean Coil*), `arch_sheet` (*Tiled Archimedean Helicoid*).
  - *Pozostałe / eksperymentalne (4):* `atc_3d` (*3D Anti-Tetrachiral (3ATC)*), `tri_gyroid` (*Schoen Gyroid Anisotropic*), `tri_fks` (*Fischer-Koch S Anisotropic*), `iwp` (*Schoen I-WP [111]/[001]* — tymczasowo pod klienta, oznaczony `TEMP-CLIENT` w kodzie do późniejszego wykomentowania).
- **Wypalone domyślne presety (nie cofać):** m.in. `tri_p` (`az=1.25, k=0.4, thick=1.6, cells=3`), `ogd` (`az=1.35, k=1, gothic=0, thick=1.8, cells=2`), `l1` (`struts, l2, skel, cells=2, wz=0.8, az=1.7, thick=2.8`), `chiral_woven` (`az=1.5, bow=24, w=1.6, h=1.6, diamond, cells=2`), `chiral_x` (`az=1.5, swirl=10.5, w=1.6, h=1.6, smin=1, diamond, cells=2`), `anti_chiral_111` (`diamond, cells=3, az=1.5, bow=23, w=2, h=2, smin=0.3`), `atc_3d` (`111, self, cells=3, az=1.35, ePct=17, w=2, fillet=0, shiftZ=45`), `iwp` (`111, skel_wp, cells=3, az=1.85, k=0, gothic=0, thick=1.6`).
- **UI i eksport:** domyślna szerokość panelu `510px`, rozdzielczość podglądu domyślnie **Wysoka (`80³`)**, rozwijana lista `<select id="fam-select">`, wzór matematyczny w opisie podstawia bieżące wartości parametrów na żywo, 100% offline (zero CDN/fetch), favicon SVG, GitHub Pages live pod `https://zwinnyserwis.github.io/tpms-lattice-infill/` (`index.html` → `viewer/parametric_studio.html`).
- **Pop-up eksportu (`#export-modal`):** (1) `Czysty STL` (`128³`), (2) `Wygładzony STL` (`128³` + 3-pass Taubin bez kurczenia z pinowaniem granic), (3) `STEP (B-Rep)` generujący samodzielny skrypt `build123d` dla 5 rodzin kratownicowych (`BREP_FAMS`: `chiral_woven`, `chiral_x`, `anti_chiral_111`, `atc_3d`, `arch_coil`). Podgląd pozostaje na `48³`/`80³`.
- **Automatyczny pruner wysp (Union-Find na siatce trójkątów):** `float = 0(0)` dla wszystkich 13 rodzin, trybów i rozdzielczości.
- **Zasada symulacji (`STRICT_REAL_SOLVE = True`):** żadnych udawanych/przybliżonych solverów w Pythonie — wyłącznie prawdziwe FEA (`CalculiX + Gmsh` albo komercyjny solver). Stan audytu maszyny: `build123d 0.12.0`, `cadquery-ocp 7.9.3.1.1`, `trimesh 5.1.1`, `manifold3d 3.5.4`, `scipy`, `numpy` działają w `C:\Users\Kleszcz\.gemini\antigravity\plugin_data\cad\venv\Scripts\python.exe`; **`Gmsh` i `CalculiX (ccx)` NIE są jeszcze zainstalowane**; brak aktywnego komercyjnego mostka FEA (`pywin32` brak dla SolidWorks COM, brak lokalnych gotowych solverów w `cae_bim_id`).

### Done
- Opublikowano na GitHub Pages (`index.html` + favicon + `viewer/parametric_studio.html`) wraz z: `3ATC` (analityczne O(1), przełącznik `Samonośne / Pełne węzły`, `shiftZ`), `3D Anti-Chiral [111]`, tymczasowym `Schoen I-WP`, naprawą przeciętych węzłów brzegowych w `Chiral X/Woven` (bufor Z + margines XY), prunerem floating bodies, rozwiniętymi żywymi wzorami i modalem eksportu `128³` / Taubin / `STEP (B-Rep)`.
- Przeskanowano klasyczne TPMS (`Lidinoid`, `Split-P`, obrócone `[111]`/`[110]` `Gyroid`, `F-KS`, `Diamond`) — wszystkie słabsze pod kątem maks. pola czerwonych mostków i wysp od `Tri-P`/`Schwarz-D`.
- Zaimplementowano 3 nowe wysokosprężyste rodziny w `viewer/parametric_studio.html`:
  - `miura_sheet` (*Miura-Ori Cellular Sheet*): `80³` → `23.4%` dens, `1.4%` zwis `<45°`, `85.7%` w `45–75°`, `3.9%` pion, `comps=1, float=0`; na ustawieniu Michała (`3×3, γ=1.0, k=1.0`) `2.9%` zwis, `87.6%` zielone, `0.9%` pion.
  - `arch_coil` (*Biconical Archimedean Coil*): łukowa parametryzacja stałego kąta `51.4°`, ramię `44.9 mm` w komórce `17.6 mm`; `80³` → `11.5%` dens, `3.1%` zwis, `88.3%` zielone, `2.7%` pion, `comps=1, float=0`; zweryfikowany skrypt B-Rep w `build123d` (`50` brył, `15.99 MB`, dokładny bbox `40×40×40`).
  - `arch_sheet` (*Tiled Archimedean Helicoid*): przeciwbieżna mozaika stożkowa z ciągłością fazy; `80³` dom. → `28.1%` dens, `6.9%` zwis, `86.8%` zielone, `1.0%` pion (przy `turnsR=2.0, β=9.0` ze screenu Michała zwis rośnie do `15.1%`).
- Ujednolicono wszystkie 13 nazw struktur w `<select id="fam-select">` i `FAMILIES.*.desc.title` oraz zweryfikowano czystość pliku (`node --check`, `13/13` kluczy, zero zewnętrznych URL/fetch).
- Przeprowadzono audyt gotowości solverów FEA (`gemcad_status`, `os_cad_capabilities_audit`) i przedstawiono Michałowi dwie realne ścieżki symulacji (A: instalacja `Gmsh + CalculiX ccx`, B: lokalny komercyjny solver FEA).

### Next
- Uzyskać decyzję Michała w sprawie ścieżki symulacji FEA:
  - **Opcja A:** zainstalować `Gmsh + CalculiX (ccx)` i uruchomić zautomatyzowany benchmark jednoosiowego ściskania (`calculix_gmsh_run_fea` + podgląd 3D von Mises w `CAD Viewport`) dla **PETG** ($E=2100\text{ MPa}, \nu=0.38, \sigma_y=48\text{ MPa}$) i/lub metalu **SLM**.
  - **Opcja B:** podpiąć lokalny komercyjny pakiet FEA (np. SolidWorks Simulation / ANSYS / COMSOL) lub wyeksportować spójny pakiet próbek `STEP`/`STL` pod identyczne warunki brzegowe.
- Porównać na twardych wynikach FEA (wyrównana gęstość względna) faworytów: `Biconical Archimedean Coil`, `Tiled Archimedean Helicoid`, `Miura-Ori Cellular Sheet`, `Chiral Woven Lattice`, `Schwarz-P Faceted`, `Schwarz-D Faceted` i `3ATC` (oraz `3D Anti-Chiral [111]`) — wyznaczyć $E^*$, $\sigma_{\max}/\sigma_{\text{nom}}$ i pojemność energii sprężystej $U_{el}$.
- Na podstawie wyników FEA wybrać 2–3 finalne geometrie do druku testowego (PETG FDM i metal SLM) oraz wykomentować `iwp` (`TEMP-CLIENT`), gdy testy dla klienta się skończą.

### Read next
- `viewer/parametric_studio.html` — kompletne studio parametryczne offline (13 rodzin, eksport `128³`/Taubin/`build123d STEP`, pruner wysp, wypalone defaults).
- `index.html` — przekierowanie dla GitHub Pages (`https://zwinnyserwis.github.io/tpms-lattice-infill/`).

### Git
- Branch: `master`
- Last commit: `a045076 Add Miura-Ori, Biconical Archimedean Coil, Tiled Archimedean Helicoid, and unify 13 structure names` (kolejny commit dopisuje ten wpis w `HANDOFF.md`)
- Remote: pushed `https://github.com/ZwinnySerwis/tpms-lattice-infill`

### Paste prompt
> Przeczytaj @HANDOFF.md — tylko najnowszy wpis (ostatni, z datą 2026-12-30 18:11) jest aktualny; starsze to historia. Potem otwórz pliki z sekcji Read next i krótko potwierdź, że rozumiesz stan. Nie powtarzaj zamkniętych decyzji. Zaczynamy od: wyboru ścieżki symulacji FEA (A: instalacja Gmsh + CalculiX ccx vs B: lokalny solver komercyjny) i przeprowadzenia porównawczego testu jednoosiowego ściskania struktur Archimedesa, Miura-Ori, Chiral Woven, Schwarz-P/D i 3ATC pod kątem sprężystości i koncentracji naprężeń.


---

## 2026-12-31

### For the next agent
Read this file first — **only the latest dated section** is current. Older sections are history. Then skim the files in **Read next**. Do not re-litigate closed decisions. Continue from **Next**.

### Goal
Wykorzystanie gotowego, zwalidowanego modułu FEA (`Gmsh 4.15.2` + `CalculiX 2.24`) oraz pełnych wyników ściskania X/Y/Z dla wszystkich 13 struktur (`v1.1.0 · FEA`) do wyboru i dostrojenia 2–3 finalnych struktur (osobno pod **PETG FDM** i **metal SLM**), weryfikacji na wyrównanej gęstości względnej (lub `C3D10` dla faworytów giętnych) oraz wyeksportowania próbek testowych do druku.

### Closed decisions
- **Branch FEA:** cała praca nad FEA żyje na nowym branchu **`fea-calculix`** (nie zmergowany jeszcze do `master`; na `master` jest `v1.0.0`, na `fea-calculix` jest `v1.1.0 · FEA` wraz z poprawionym `miura_sheet gam = 0.98` z `v1.0.1`).
- **Zainstalowane lokalne solvery (dodane do `PATH` użytkownika):**
  - `Gmsh 4.15.2`: `C:\Users\Kleszcz\AppData\Local\Programs\gmsh\gmsh-4.15.2-Windows64\gmsh.exe`
  - `CalculiX 2.24.0`: `C:\Users\Kleszcz\AppData\Local\Programs\calculix\CalculiX-2.24.0-win-x64\bin\ccx.exe`
- **Twarde wnioski z integracji CalculiX na Windows (nie powtarzać pułapek!):**
  - **Używaj wyłącznie jednowątkowego `ccx.exe` (równolegle po osiach X/Y/Z w osobnych katalogach `ax_x/ax_y/ax_z`)** — wielowątkowy `ccx_MT.exe` (MinGW OpenMP) ma wyścig wątków przy `NODE PRINT, TOTALS=ONLY` (`tri_p comp_z` rozjeżdżał się o `6.15%`, a `ccx.exe` daje `eq_err = 0.0` na wszystkich 39/39 symulacjach).
  - **Windows MinGW `ccx` zapisuje w `.frd` 3-cyfrowe wykładniki bez separatora** (`-2.00000E+0014.00000E+001`) — używaj naszego zweryfikowanego parsera `src/fea/parse_frd.py` (wbudowany parser GemCAD błędnie czytał to jako `2.1e+19`).
  - **Meshing wszystkich 13 struktur SDF:** konformalny mesher `src/fea/mesh_sdf_tet.py` (Clipped-Kuhn bezpośrednio z dokładnego pola `phi ≤ 0` z `viewer/parametric_studio.html`, zero błędów recovery STL, `0` ścianek niekonformalnych, `0` ujemnych Jakobianów). Dla B-Rep/prostych brył zostaje też `src/fea/mesh_gmsh.py`.
- **Walidacja analityczna (pełna kostka PETG 40×40×40 mm, X/Y/Z @ 1%):** zaliczona 100% w `Gmsh (C3D10)` oraz `mesh_sdf_tet (C3D4 i C3D10)`: `E* = 2100.00 MPa`, `F = 33600.0 N`, `σ_vM = 21.00 MPa`, `eq_err = 0.0`.
- **Nazewnictwo:** `Schwarz-D Faceted (Diamond)` (zmienione z `Diagonal`), wersjonowanie w nagłówku (`v1.1.0 · FEA`), `miura_sheet` domyślne `gam = 0.98`.

### Done
- Zbudowano kompletny moduł FEA `src/fea/`: `export_studio_field.mjs`, `export_studio_stl.mjs`, `mesh_sdf_tet.py`, `mesh_gmsh.py`, `parse_frd.py`, `run_calculix.py`, `validate_cube.py`, `run_all_fea.py`, `pack_viewer_fea.py`.
- Uruchomiono **39/39 realnych symulacji CalculiX 2.24** (wszystkie 13 struktur × ściskanie X, Y, Z, PETG $E_s=2100\text{ MPa}, \nu=0.38, \sigma_y=48\text{ MPa}$, 1% odkształcenia, `eq_err = 0.0` wszędzie):
  - **Top energia właściwa $U_{el}/\rho^*$ i równomierność:** `Fischer-Koch S` (`136.2 kJ/m³`, `2.54×`), `Schwarz-D` (`132.9`, `2.39×`), `Schwarz-P` (`131.1`, **`2.30×`**), `Gyroid` (`127.5`, `2.47×`), `Voronoi D1/D2` (`106.7`, `2.32×`).
  - **Top miękkość i skok sprężysty $\varepsilon_y$ (kratownice giętne):** `Chiral Woven` (`E* = 0.6/0.5/4.7 MPa`, **`ε_y = 13.3/15.2/4.8%`**), `Biconical Archimedean Coil` (`E* = 2.3/2.2/15.2 MPa`, **`ε_y = 6.3/7.0/3.1%`**, w osi Z lepsza równomierność `3.09×` vs `4.05×` i wyższe `U_el/ρ*` `56.1` vs `48.1` niż `Chiral Woven`, i wyraźnie lepszy od `3ATC` `31.9 kJ/m³`).
  - **Weryfikacja nowych powłok:** `Miura-Ori Cellular Sheet` bardzo solidny (`72.2 kJ/m³`, `2.9%` zwisów); `Tiled Archimedean Helicoid` ma fatalne spiętrzenia w Z (`σ_p99/σ_mean = 9.17×`, `σ_max = 84.8 MPa`, `U_el(Z) = 5.0 kJ/m³`).
- Wygenerowano raport i wykresy: `docs/fea-benchmark-report.md`, `output/fea/benchmark_report.json`, `output/fea/fea_benchmark_charts.png`.
- Spakowano wyniki 3D do `viewer/fea_results.js` (`7.45 MB`, 100% offline, 13×3 pola von Misesa + przemieszczenia) i zintegrowano w `viewer/parametric_studio.html` (`v1.1.0 · FEA`): tryb **`FEA`** (paleta Turbo, osie X/Y/Z, suwak deformacji `0×–15×`, cięcie warstwowe Z) oraz modal **`Ranking FEA`** z sortowaniem i kliknięciem wiersza przełączającym podgląd 3D.

### Next
- Przejrzeć z Michałem mapy 3D von Misesa i **Ranking FEA** w `viewer/parametric_studio.html` (`v1.1.0 · FEA`) oraz zdecydować:
  1. Czy wypchnąć / zmergować `fea-calculix` do `master` (żeby `v1.1.0 · FEA` była też na GitHub Pages).
  2. Które 2–4 struktury bierzemy do **głębszego porównania przy wyrównanej gęstości względnej** (np. `ρ* = 15%` lub `20%`) i z siatką kwadratową **`C3D10`** (wyeliminuje sztywnienie giętne `C3D4` na cienkich prętach typu `Chiral Woven` i `Archimedes Coil`).
  3. Wygenerować finalne próbki `128³` STL / `B-Rep STEP` (z `Baseplate 4 mm` jeśli potrzeba) pod fizyczne testy zgniotu PETG (FDM) i metal SLM, oraz wykomentować tymczasowy `iwp` (`TEMP-CLIENT`) po zakończeniu testów klienta.

### Read next
- `docs/fea-benchmark-report.md` — pełny raport i tabele X/Y/Z wszystkich 13 struktur.
- `output/fea/fea_benchmark_charts.png` — 3-panelowy wykres porównawczy FEA.
- `viewer/parametric_studio.html` — studio 3D `v1.1.0 · FEA` (panel FEA von Mises + Ranking FEA).
- `src/fea/run_all_fea.py` i `src/fea/run_calculix.py` — orkiestrator i solver FEA (łatwo odpalić ponowne przeliczenie dla nowych parametrów / wyrównanej gęstości / `C3D10`).

### Git
- Branch: `fea-calculix`
- Last commit: `fb20c52 Add CalculiX/SDF FEA module, 13xXYZ benchmark results, and 3D von Mises viewer panel (v1.1.0)` (kolejny commit dopisuje ten wpis w `HANDOFF.md` i `.gitignore`)
- Remote: pushed `https://github.com/ZwinnySerwis/tpms-lattice-infill` (branch `fea-calculix`; `master` bez zmian na `7a999d0`)

### Paste prompt
> Przeczytaj @HANDOFF.md — tylko najnowszy wpis (ostatni, z datą 2026-12-31) jest aktualny; starsze to historia. Potem otwórz pliki z sekcji Read next i krótko potwierdź, że rozumiesz stan. Nie powtarzaj zamkniętych decyzji. Zaczynamy od: przeglądu wyników FEA (X/Y/Z) i decyzji co do mergowania brancha fea-calculix na master, porównania wybranych faworytów przy wyrównanej gęstości (w C3D10) oraz przygotowania próbek do fizycznych testów druku PETG/SLM.
