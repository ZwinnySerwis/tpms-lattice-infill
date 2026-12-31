# Raport FEA — Jednoosiowe ściskanie X / Y / Z (Gmsh + CalculiX 2.24)

## Metodologia
- **Solvery:** konformalny mesher `Clipped-Kuhn SDF` (elementy objętościowe `C3D10` / `C3D4` bezpośrednio z dokładnego pola SDF `phi ≤ 0`, bez artefaktów STL) + `CalculiX 2.24` (deterministyczny jednowątkowy `ccx.exe`, solver `SPOOLES`, równolegle po osiach X/Y/Z). Kostka walidacyjna była dodatkowo zweryfikowana przez `Gmsh 4.15.2`.
- **Materiał bazowy:** **PETG** ($E_s = 2100\text{ MPa}$, $\nu = 0.38$, $\rho = 1270\text{ kg/m}^3$, $\sigma_y = 48\text{ MPa}$).
- **Obciążenie:** jednoosiowe ściskanie bez tarcia na przeciwległych ścianach zewnętrznych (statycznie wyznaczalne utwierdzenie minimalne — brak blokady efektu Poissona), wymuszenie $\varepsilon = 1.0\%$ kolejno w osiach **X, Y, Z**.
- **Wspólna bryła:** `40×40×40 mm` ($A_{\text{nom}} = 1600\text{ mm}^2$, $V_{\text{nom}} = 64000\text{ mm}^3$); parametry domyślne z `viewer/parametric_studio.html` (`v1.0.1`).
- **Metryki:**
  - $E^* = (F / A_{\text{nom}}) / \varepsilon$ — moduł efektywny dla pola `40×40` (niższy = miększe wejście).
  - $\sigma_{p99}$ — 99. percentyl naprężeń von Misesa (odporny na pojedyncze osobliwości narożników siatki).
  - $\sigma_{p99} / \sigma_{\text{mean}}$ — równomierność obciążenia (niżej = mniej spiętrzeń, lepiej dla kruchego PETG/SLM).
  - $\varepsilon_y = 1\% \cdot (48 / \sigma_{p99})$ — maksymalne odkształcenie sprężyste do osiągnięcia $\sigma_y$.
  - $U_{el} = \frac{1}{2} E^* \varepsilon_y^2$ — pojemność energii sprężystej objętościowej (`kJ/m³`).
  - $U_{el} / \rho^*$ — **energia sprężysta właściwa** (na jednostkę objętości stałego materiału).

## Walidacja analityczna (pełna kostka PETG 40×40×40 mm)
| Oś | E* [MPa] | Teoria [MPa] | F [N] | Teoria [N] | σ_vM mean [MPa] | σ_vM p99 [MPa] | Błąd równ. |
|---|---|---|---|---|---|---|---|
| X | 2100.00 | 2100.00 | 33600.0 | 33600.0 | 21.00 | 21.00 | 0.0e+00 |
| Y | 2100.00 | 2100.00 | 33600.0 | 33600.0 | 21.00 | 21.00 | 0.0e+00 |
| Z | 2100.00 | 2100.00 | 33600.0 | 33600.0 | 21.00 | 21.00 | 0.0e+00 |

## Ranking wszystkich 13 struktur (sortowane wg energii właściwej $U_{el}/\rho^*$)
| # | Struktura | Elem. | ρ* FEA [%] | ρ* 80³ [%] | E*_X [MPa] | E*_Y [MPa] | E*_Z [MPa] | E*_Z/E*_XY | σ_p99 śr. [MPa] | σ_p99/σ_mean | ε_y śr. [%] | U_el [kJ/m³] | U_el/ρ* [kJ/m³] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **Fischer-Koch S** (`tri_fks`) | C3D4 | 35.8% | 43.4% | 225.3 | 221.4 | 639.7 | 2.87 | 28.6 | 2.54 | 1.68% | 48.7 | **136.2** |
| 2 | **Schwarz-D** (`ogd`) | C3D4 | 28.3% | 31.6% | 252.1 | 252.1 | 376.7 | 1.49 | 30.2 | 2.39 | 1.59% | 37.7 | **132.9** |
| 3 | **Schwarz-P** (`tri_p`) | C3D4 | 22.0% | 26.4% | 102.8 | 102.8 | 175.7 | 1.71 | 22.3 | 2.30 | 2.17% | 28.9 | **131.1** |
| 4 | **Gyroid** (`tri_gyroid`) | C3D4 | 24.3% | 27.5% | 102.6 | 87.6 | 347.7 | 3.66 | 24.3 | 2.47 | 2.01% | 31.0 | **127.5** |
| 5 | **Voronoi D1/D2** (`l1`) | C3D4 | 18.8% | 18.5% | 27.9 | 27.9 | 150.9 | 5.41 | 17.8 | 2.32 | 2.94% | 20.0 | **106.7** |
| 6 | **Miura-Ori** (`miura_sheet`) | C3D4 | 17.9% | 23.3% | 36.7 | 17.0 | 63.3 | 2.35 | 18.0 | 3.55 | 2.81% | 12.9 | **72.2** |
| 7 | **Chiral X** (`chiral_x`) | C3D4 | 10.5% | 11.7% | 5.4 | 7.1 | 19.5 | 3.14 | 12.1 | 3.24 | 4.15% | 7.6 | **72.1** |
| 8 | **Schoen I-WP** (`iwp`) | C3D4 | 22.4% | 21.3% | 35.4 | 42.3 | 147.9 | 3.81 | 22.3 | 3.28 | 2.21% | 15.3 | **68.3** |
| 9 | **Anti-Chiral [111]** (`anti_chiral_111`) | C3D4 | 19.1% | 20.5% | 15.2 | 15.0 | 41.3 | 2.74 | 14.6 | 3.61 | 3.40% | 11.8 | **62.0** |
| 10 | **Archimedes Coil** (`arch_coil`) | C3D4 | 10.3% | 11.5% | 2.3 | 2.2 | 15.2 | 6.79 | 10.0 | 3.94 | 5.47% | 5.8 | **56.1** |
| 11 | **Archimedes Helicoid** (`arch_sheet`) | C3D4 | 19.1% | 28.1% | 20.5 | 17.5 | 32.2 | 1.69 | 17.8 | 5.58 | 3.01% | 10.0 | **52.3** |
| 12 | **Chiral Woven** (`chiral_woven`) | C3D4 | 11.1% | 12.8% | 0.6 | 0.5 | 4.7 | 8.82 | 5.6 | 4.66 | 11.07% | 5.3 | **48.1** |
| 13 | **3ATC** (`atc_3d`) | C3D4 | 14.4% | 16.6% | 5.0 | 4.0 | 12.4 | 2.75 | 12.8 | 5.64 | 3.90% | 4.6 | **31.9** |

## Szczegóły per oś (Z — główny kierunek pracy / X i Y — poprzeczne)
| Struktura | Oś | Węzły | Elem. | F [N] | E* [MPa] | σ_p99 [MPa] | σ_max [MPa] | σ_p99/σ_mean | ε_y [%] | U_el [kJ/m³] | Czas [s] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Fischer-Koch S | X | 87074 | 273572 | 3604 | 225.3 | 28.1 | 62.5 | 3.11 | 1.71% | 33.0 | 141.1 |
| Fischer-Koch S | Y | 87074 | 273572 | 3542 | 221.4 | 27.1 | 86.1 | 2.89 | 1.77% | 34.6 | 147.6 |
| Fischer-Koch S | Z | 87074 | 273572 | 10236 | 639.7 | 30.6 | 51.1 | 1.60 | 1.57% | 78.6 | 133.1 |
| Schwarz-D | X | 63885 | 199450 | 4033 | 252.1 | 31.0 | 71.3 | 2.66 | 1.55% | 30.3 | 73.9 |
| Schwarz-D | Y | 63885 | 199450 | 4033 | 252.1 | 31.0 | 71.3 | 2.66 | 1.55% | 30.3 | 69.5 |
| Schwarz-D | Z | 63885 | 199450 | 6027 | 376.7 | 28.8 | 75.3 | 1.84 | 1.67% | 52.4 | 72.2 |
| Schwarz-P | X | 69090 | 212300 | 1644 | 102.8 | 20.7 | 44.1 | 2.37 | 2.31% | 27.5 | 106.2 |
| Schwarz-P | Y | 69090 | 212300 | 1644 | 102.8 | 20.7 | 44.1 | 2.37 | 2.31% | 27.5 | 97.0 |
| Schwarz-P | Z | 69090 | 212300 | 2812 | 175.7 | 25.4 | 44.9 | 2.15 | 1.89% | 31.5 | 103.1 |
| Gyroid | X | 54249 | 170240 | 1641 | 102.6 | 22.1 | 40.3 | 2.70 | 2.17% | 24.2 | 49.9 |
| Gyroid | Y | 54249 | 170240 | 1402 | 87.6 | 21.7 | 50.5 | 2.94 | 2.21% | 21.4 | 53.4 |
| Gyroid | Z | 54249 | 170240 | 5563 | 347.7 | 29.1 | 55.6 | 1.77 | 1.65% | 47.2 | 51.9 |
| Voronoi D1/D2 | X | 29342 | 93906 | 446 | 27.9 | 13.8 | 19.1 | 2.47 | 3.47% | 16.8 | 15.9 |
| Voronoi D1/D2 | Y | 29342 | 93906 | 446 | 27.9 | 13.8 | 19.1 | 2.47 | 3.47% | 16.8 | 15.9 |
| Voronoi D1/D2 | Z | 29342 | 93906 | 2414 | 150.9 | 25.6 | 47.5 | 2.02 | 1.87% | 26.5 | 16.0 |
| Miura-Ori | X | 50924 | 153290 | 588 | 36.7 | 19.2 | 61.9 | 3.72 | 2.50% | 11.5 | 33.5 |
| Miura-Ori | Y | 50924 | 153290 | 272 | 17.0 | 12.9 | 35.7 | 3.92 | 3.73% | 11.8 | 34.2 |
| Miura-Ori | Z | 50924 | 153290 | 1012 | 63.3 | 21.8 | 62.3 | 3.00 | 2.20% | 15.3 | 34.0 |
| Chiral X | X | 23202 | 69540 | 86 | 5.4 | 10.1 | 81.6 | 3.67 | 4.75% | 6.1 | 11.9 |
| Chiral X | Y | 23202 | 69540 | 113 | 7.1 | 10.2 | 31.9 | 3.23 | 4.71% | 7.9 | 11.9 |
| Chiral X | Z | 23202 | 69540 | 313 | 19.5 | 16.0 | 37.2 | 2.81 | 2.99% | 8.7 | 11.9 |
| Schoen I-WP | X | 45124 | 142101 | 566 | 35.4 | 19.2 | 41.0 | 3.58 | 2.50% | 11.1 | 41.4 |
| Schoen I-WP | Y | 45124 | 142101 | 676 | 42.3 | 20.4 | 45.2 | 3.77 | 2.36% | 11.7 | 39.8 |
| Schoen I-WP | Z | 45124 | 142101 | 2367 | 147.9 | 27.2 | 50.5 | 2.50 | 1.76% | 23.0 | 39.8 |
| Anti-Chiral [111] | X | 43421 | 134450 | 242 | 15.2 | 12.5 | 26.8 | 3.81 | 3.84% | 11.2 | 30.7 |
| Anti-Chiral [111] | Y | 43421 | 134450 | 240 | 15.0 | 12.6 | 25.2 | 3.74 | 3.80% | 10.9 | 30.6 |
| Anti-Chiral [111] | Z | 43421 | 134450 | 661 | 41.3 | 18.8 | 47.2 | 3.29 | 2.55% | 13.4 | 30.6 |
| Archimedes Coil | X | 27830 | 83354 | 37 | 2.3 | 7.6 | 29.8 | 4.51 | 6.32% | 4.7 | 15.0 |
| Archimedes Coil | Y | 27830 | 83354 | 34 | 2.2 | 6.9 | 26.1 | 4.23 | 6.96% | 5.2 | 15.0 |
| Archimedes Coil | Z | 27830 | 83354 | 244 | 15.2 | 15.4 | 34.9 | 3.09 | 3.13% | 7.4 | 15.0 |
| Archimedes Helicoid | X | 79298 | 233969 | 327 | 20.5 | 13.5 | 44.6 | 3.66 | 3.55% | 12.9 | 49.7 |
| Archimedes Helicoid | Y | 79298 | 233969 | 280 | 17.5 | 12.9 | 53.5 | 3.92 | 3.72% | 12.1 | 49.6 |
| Archimedes Helicoid | Z | 79298 | 233969 | 515 | 32.2 | 27.1 | 84.8 | 9.17 | 1.77% | 5.0 | 49.9 |
| Chiral Woven | X | 27540 | 80016 | 9 | 0.6 | 3.6 | 23.1 | 5.08 | 13.26% | 4.9 | 14.3 |
| Chiral Woven | Y | 27540 | 80016 | 8 | 0.5 | 3.2 | 11.2 | 4.84 | 15.17% | 5.8 | 14.3 |
| Chiral Woven | Z | 27540 | 80016 | 75 | 4.7 | 10.1 | 53.3 | 4.05 | 4.77% | 5.3 | 14.2 |
| 3ATC | X | 38043 | 113624 | 80 | 5.0 | 11.2 | 28.3 | 5.96 | 4.27% | 4.5 | 19.5 |
| 3ATC | Y | 38043 | 113624 | 65 | 4.0 | 10.5 | 24.9 | 5.88 | 4.57% | 4.2 | 19.7 |
| 3ATC | Z | 38043 | 113624 | 198 | 12.4 | 16.8 | 39.4 | 5.07 | 2.86% | 5.1 | 19.7 |

![Benchmark FEA](../output/fea/fea_benchmark_charts.png)
