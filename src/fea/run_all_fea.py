#!/usr/bin/env python3
"""
Batch orchestrator for ALL 13 structures x 3 compression axes (X, Y, Z) using real Gmsh + CalculiX (ccx_MT.exe).
Generates:
  - output/fea/benchmark_report.json
  - output/fea/fea_benchmark_charts.png
  - docs/fea-benchmark-report.md
Supports --fam (comma-separated subset or 'all'), --grid, --resume, and per-family grid overrides.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent.parent
sys.path.insert(0, str(SCRIPT_DIR))

from mesh_sdf_tet import mesh_from_geometry_meta
from run_calculix import run_xyz_fea

ALL_FAMILIES = [
    "tri_p",
    "ogd",
    "l1",
    "chiral_woven",
    "chiral_x",
    "anti_chiral_111",
    "miura_sheet",
    "arch_coil",
    "arch_sheet",
    "atc_3d",
    "tri_gyroid",
    "tri_fks",
    "iwp",
]

# Short readable labels for charts
SHORT_LABELS = {
    "tri_p": "Schwarz-P",
    "ogd": "Schwarz-D",
    "l1": "Voronoi D1/D2",
    "chiral_woven": "Chiral Woven",
    "chiral_x": "Chiral X",
    "anti_chiral_111": "Anti-Chiral [111]",
    "miura_sheet": "Miura-Ori",
    "arch_coil": "Archimedes Coil",
    "arch_sheet": "Archimedes Helicoid",
    "atc_3d": "3ATC",
    "tri_gyroid": "Gyroid",
    "tri_fks": "Fischer-Koch S",
    "iwp": "Schoen I-WP",
}

# Tuned default voxel grid per family for conformal Clipped-Kuhn SDF FEA (dx < wall thickness)
DEFAULT_GRIDS: Dict[str, int] = {
    "tri_p": 36,
    "ogd": 34,
    "l1": 34,
    "chiral_woven": 34,
    "chiral_x": 34,
    "anti_chiral_111": 36,
    "miura_sheet": 34,
    "arch_coil": 36,
    "arch_sheet": 36,
    "atc_3d": 36,
    "tri_gyroid": 34,
    "tri_fks": 34,
    "iwp": 36,
}


def export_field(fam: str, grid_n: int, out_root: Path) -> Dict:
    cmd = [
        "node",
        str(SCRIPT_DIR / "export_studio_field.mjs"),
        "--fam", fam,
        "--grid", str(grid_n),
        "--ref-grid", "80",
        "--out", str(out_root),
    ]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"Field export failed for {fam}: {proc.stderr}\n{proc.stdout}")
    print(proc.stdout.strip())
    return json.loads((out_root / fam / "geometry_meta.json").read_text(encoding="utf-8"))


def generate_charts(report: Dict, out_png: Path) -> None:
    rows = report["families"]
    if not rows:
        return
    # Sort by specific elastic strain energy capacity U_el / rho_rel descending
    rows_sorted = sorted(rows, key=lambda r: r["aggregate"]["U_el_spec_mean_xyz_kj_m3"], reverse=True)
    labels = [SHORT_LABELS.get(r["family"], r["family"]) for r in rows_sorted]
    y = np.arange(len(labels))

    fig, axes = plt.subplots(1, 3, figsize=(19, 7.5), dpi=140)
    fig.patch.set_facecolor("#0d1117")
    for ax in axes:
        ax.set_facecolor("#161b22")
        ax.tick_params(colors="#e6edf3", labelsize=9)
        ax.xaxis.label.set_color("#e6edf3")
        ax.yaxis.label.set_color("#e6edf3")
        ax.title.set_color("#e6edf3")
        for sp in ax.spines.values():
            sp.set_color("#30363d")
        ax.grid(axis="x", color="#30363d", linestyle="--", linewidth=0.6, alpha=0.7)

    # Panel 1: Effective Modulus E* (X, Y, Z)
    ax1 = axes[0]
    h = 0.26
    ex = [r["axes"]["x"]["E_eff_mpa"] for r in rows_sorted]
    ey = [r["axes"]["y"]["E_eff_mpa"] for r in rows_sorted]
    ez = [r["axes"]["z"]["E_eff_mpa"] for r in rows_sorted]
    ax1.barh(y - h, ex, height=h, color="#58a6ff", label="E*_X")
    ax1.barh(y,     ey, height=h, color="#3fb950", label="E*_Y")
    ax1.barh(y + h, ez, height=h, color="#f78166", label="E*_Z")
    ax1.set_yticks(y)
    ax1.set_yticklabels(labels)
    ax1.invert_yaxis()
    ax1.set_xlabel("Moduł efektywny E* [MPa] (PETG, E_s = 2100 MPa)")
    ax1.set_title("Sztywność ściskana X / Y / Z")
    ax1.legend(facecolor="#0d1117", edgecolor="#30363d", labelcolor="#e6edf3", fontsize=8.5)

    # Panel 2: Elastic Strain Energy Capacity U_el (total & specific)
    ax2 = axes[1]
    u_tot = [r["aggregate"]["U_el_mean_xyz_kj_m3"] for r in rows_sorted]
    u_spec = [r["aggregate"]["U_el_spec_mean_xyz_kj_m3"] for r in rows_sorted]
    ax2.barh(y - 0.19, u_spec, height=0.38, color="#3fb950", label="U_el / ρ* (na masę materiału)")
    ax2.barh(y + 0.19, u_tot, height=0.38, color="#d29922", label="U_el (objętościowa 40³)")
    ax2.set_yticks(y)
    ax2.set_yticklabels(["" for _ in labels])
    ax2.invert_yaxis()
    ax2.set_xlabel("Energia sprężysta do σ_y=48 MPa [kJ/m³] (p99)")
    ax2.set_title("Pojemność energii sprężystej (śr. XYZ)")
    ax2.legend(facecolor="#0d1117", edgecolor="#30363d", labelcolor="#e6edf3", fontsize=8.5)

    # Panel 3: Stress Uniformity vs Relative Density scatter
    ax3 = axes[2]
    ax3.grid(True, color="#30363d", linestyle="--", linewidth=0.6, alpha=0.7)
    rhos = [r["mesh"]["rho_rel_pct"] for r in rows_sorted]
    unifs = [r["aggregate"]["uniformity_mean_xyz"] for r in rows_sorted]
    uspecs = np.array(u_spec)
    sc = ax3.scatter(unifs, rhos, s=110 + uspecs * 0.45, c=uspecs, cmap="turbo", edgecolors="#e6edf3", linewidths=0.8, zorder=3)
    ax3.set_xlim(min(unifs) - 0.35, max(unifs) + 0.55)
    offsets = {
        "anti_chiral_111": (-7, 7, "right"),
        "miura_sheet": (7, -9, "left"),
        "arch_sheet": (-7, 7, "right"),
        "arch_coil": (0, -13, "center"),
        "chiral_woven": (-6, 8, "right"),
        "chiral_x": (7, 5, "left"),
        "atc_3d": (-7, 5, "right"),
        "l1": (0, -13, "center"),
        "tri_p": (7, -4, "left"),
        "tri_gyroid": (7, 4, "left"),
        "ogd": (7, 4, "left"),
        "tri_fks": (7, 4, "left"),
        "iwp": (7, 4, "left"),
    }
    for r, ux, ry in zip(rows_sorted, unifs, rhos):
        dx_p, dy_p, ha_p = offsets.get(r["family"], (7, 4, "left"))
        ax3.annotate(
            SHORT_LABELS.get(r["family"], r["family"]),
            (ux, ry),
            xytext=(dx_p, dy_p),
            ha=ha_p,
            textcoords="offset points",
            fontsize=8,
            color="#e6edf3",
        )
    ax3.set_xlabel("Wskaźnik spiętrzeń σ_p99 / σ_mean (niżej = równomierniej)")
    ax3.set_ylabel("Gęstość względna FEA ρ* [%]")
    ax3.set_title("Równomierność naprężeń vs ρ* (rozmiar = U_el/ρ*)")
    cbar = fig.colorbar(sc, ax=ax3, pad=0.02)
    cbar.set_label("U_el / ρ* [kJ/m³]", color="#e6edf3")
    cbar.ax.yaxis.set_tick_params(color="#e6edf3", labelcolor="#e6edf3")

    fig.suptitle(
        "Benchmark FEA (Gmsh + CalculiX 2.24, C3D10/C3D4, PETG E=2100 MPa, ν=0.38, σ_y=48 MPa, ściskanie X/Y/Z 1%)",
        color="#e6edf3",
        fontsize=12.5,
        fontweight="bold",
        y=0.98,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, facecolor=fig.get_facecolor())
    plt.close(fig)


def write_markdown_report(report: Dict, out_md: Path) -> None:
    cube = report.get("cube_validation")
    rows = sorted(report["families"], key=lambda r: r["aggregate"]["U_el_spec_mean_xyz_kj_m3"], reverse=True)
    lines = [
        "# Raport FEA — Jednoosiowe ściskanie X / Y / Z (Gmsh + CalculiX 2.24)",
        "",
        "## Metodologia",
        "- **Solvery:** konformalny mesher `Clipped-Kuhn SDF` (elementy objętościowe `C3D10` / `C3D4` bezpośrednio z dokładnego pola SDF `phi ≤ 0`, bez artefaktów STL) + `CalculiX 2.24` (deterministyczny jednowątkowy `ccx.exe`, solver `SPOOLES`, równolegle po osiach X/Y/Z). Kostka walidacyjna była dodatkowo zweryfikowana przez `Gmsh 4.15.2`.",
        "- **Materiał bazowy:** **PETG** ($E_s = 2100\\text{ MPa}$, $\\nu = 0.38$, $\\rho = 1270\\text{ kg/m}^3$, $\\sigma_y = 48\\text{ MPa}$).",
        "- **Obciążenie:** jednoosiowe ściskanie bez tarcia na przeciwległych ścianach zewnętrznych (statycznie wyznaczalne utwierdzenie minimalne — brak blokady efektu Poissona), wymuszenie $\\varepsilon = 1.0\\%$ kolejno w osiach **X, Y, Z**.",
        "- **Wspólna bryła:** `40×40×40 mm` ($A_{\\text{nom}} = 1600\\text{ mm}^2$, $V_{\\text{nom}} = 64000\\text{ mm}^3$); parametry domyślne z `viewer/parametric_studio.html` (`v1.0.1`).",
        "- **Metryki:**",
        "  - $E^* = (F / A_{\\text{nom}}) / \\varepsilon$ — moduł efektywny dla pola `40×40` (niższy = miększe wejście).",
        "  - $\\sigma_{p99}$ — 99. percentyl naprężeń von Misesa (odporny na pojedyncze osobliwości narożników siatki).",
        "  - $\\sigma_{p99} / \\sigma_{\\text{mean}}$ — równomierność obciążenia (niżej = mniej spiętrzeń, lepiej dla kruchego PETG/SLM).",
        "  - $\\varepsilon_y = 1\\% \\cdot (48 / \\sigma_{p99})$ — maksymalne odkształcenie sprężyste do osiągnięcia $\\sigma_y$.",
        "  - $U_{el} = \\frac{1}{2} E^* \\varepsilon_y^2$ — pojemność energii sprężystej objętościowej (`kJ/m³`).",
        "  - $U_{el} / \\rho^*$ — **energia sprężysta właściwa** (na jednostkę objętości stałego materiału).",
        "",
    ]
    if cube:
        lines += [
            "## Walidacja analityczna (pełna kostka PETG 40×40×40 mm)",
            "| Oś | E* [MPa] | Teoria [MPa] | F [N] | Teoria [N] | σ_vM mean [MPa] | σ_vM p99 [MPa] | Błąd równ. |",
            "|---|---|---|---|---|---|---|---|",
        ]
        for ax in ("x", "y", "z"):
            r = cube["axes"][ax]
            lines.append(
                f"| {ax.upper()} | {r['E_eff_mpa']:.2f} | 2100.00 | {r['F_n']:.1f} | 33600.0 | "
                f"{r['vm_mean_mpa']:.2f} | {r['vm_p99_mpa']:.2f} | {r['eq_err']:.1e} |"
            )
        lines.append("")

    lines += [
        "## Ranking wszystkich 13 struktur (sortowane wg energii właściwej $U_{el}/\\rho^*$)",
        "| # | Struktura | Elem. | ρ* FEA [%] | ρ* 80³ [%] | E*_X [MPa] | E*_Y [MPa] | E*_Z [MPa] | E*_Z/E*_XY | σ_p99 śr. [MPa] | σ_p99/σ_mean | ε_y śr. [%] | U_el [kJ/m³] | U_el/ρ* [kJ/m³] |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for idx, r in enumerate(rows, start=1):
        ax = r["axes"]
        ag = r["aggregate"]
        vm_p99_avg = (ax["x"]["vm_p99_mpa"] + ax["y"]["vm_p99_mpa"] + ax["z"]["vm_p99_mpa"]) / 3.0
        eps_y_avg = (ax["x"]["eps_yield_pct"] + ax["y"]["eps_yield_pct"] + ax["z"]["eps_yield_pct"]) / 3.0
        g_meta = r.get("geometry_meta", {})
        rho80 = g_meta.get("rel_dens_studio_80_pct", r["mesh"]["rho_rel_pct"])
        lines.append(
            f"| {idx} | **{SHORT_LABELS.get(r['family'], r['family'])}** (`{r['family']}`) | {r['mesh']['element_type']} | "
            f"{r['mesh']['rho_rel_pct']:.1f}% | {rho80:.1f}% | "
            f"{ax['x']['E_eff_mpa']:.1f} | {ax['y']['E_eff_mpa']:.1f} | {ax['z']['E_eff_mpa']:.1f} | "
            f"{ag['aniso_z_xy']:.2f} | {vm_p99_avg:.1f} | {ag['uniformity_mean_xyz']:.2f} | "
            f"{eps_y_avg:.2f}% | {ag['U_el_mean_xyz_kj_m3']:.1f} | **{ag['U_el_spec_mean_xyz_kj_m3']:.1f}** |"
        )

    lines += [
        "",
        "## Szczegóły per oś (Z — główny kierunek pracy / X i Y — poprzeczne)",
        "| Struktura | Oś | Węzły | Elem. | F [N] | E* [MPa] | σ_p99 [MPa] | σ_max [MPa] | σ_p99/σ_mean | ε_y [%] | U_el [kJ/m³] | Czas [s] |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        for a in ("x", "y", "z"):
            m = r["axes"][a]
            lines.append(
                f"| {SHORT_LABELS.get(r['family'], r['family'])} | {a.upper()} | "
                f"{r['mesh']['node_count']} | {r['mesh']['elem_count']} | {m['F_n']:.0f} | "
                f"{m['E_eff_mpa']:.1f} | {m['vm_p99_mpa']:.1f} | {m['vm_max_mpa']:.1f} | "
                f"{m['uniformity_ratio']:.2f} | {m['eps_yield_pct']:.2f}% | {m['U_el_kj_m3']:.1f} | {m['solve_elapsed_s']:.1f} |"
            )

    lines += [
        "",
        "![Benchmark FEA](../output/fea/fea_benchmark_charts.png)",
        "",
    ]
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fam", default="all", help="Comma-separated keys or 'all'")
    ap.add_argument("--grid", type=int, default=0, help="Override grid N for all selected families")
    ap.add_argument("--smooth", type=int, default=2)
    ap.add_argument("--order", type=int, default=2, choices=[1, 2])
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--timeout", type=int, default=360)
    args = ap.parse_args()

    out_root = REPO_ROOT / "output" / "fea"
    out_root.mkdir(parents=True, exist_ok=True)

    targets = ALL_FAMILIES if args.fam == "all" else [s.strip() for s in args.fam.split(",") if s.strip()]
    for fam in targets:
        if fam not in ALL_FAMILIES:
            raise SystemExit(f"Unknown family: {fam}")

    results: List[Dict] = []
    t_start = time.perf_counter()
    for i, fam in enumerate(targets, start=1):
        fam_dir = out_root / fam
        sum_path = fam_dir / "fea_summary.json"
        g_meta_path = fam_dir / "geometry_meta.json"
        if args.resume and sum_path.exists() and (fam_dir / "surface_fea.npz").exists():
            print(f"\n=== [{i}/{len(targets)}] {fam} (RESUMED from cache) ===")
            rec = json.loads(sum_path.read_text(encoding="utf-8"))
            if g_meta_path.exists():
                rec["geometry_meta"] = json.loads(g_meta_path.read_text(encoding="utf-8"))
            results.append(rec)
            continue

        grid_n = args.grid if args.grid > 0 else DEFAULT_GRIDS.get(fam, 34)
        print(f"\n=== [{i}/{len(targets)}] {fam} (grid={grid_n}, order={args.order}) ===", flush=True)
        g_meta = export_field(fam, grid_n, out_root)
        mm = mesh_from_geometry_meta(fam_dir / "geometry_meta.json", order=args.order, cut_clamp=0.15, max_c3d10_nodes=115000)
        print(f"[TET] {fam}: {mm['element_type']} nodes={mm['node_count']} elems={mm['elem_count']} comps={mm['connected_components']} rho={mm['tet_rho_rel']*100:.2f}% (drop_dust={mm['dropped_dust_tets']}) {mm['mesh_elapsed_s']:.1f}s", flush=True)
        rec = run_xyz_fea(fam_dir, fam, axes=("x", "y", "z"), timeout_s=args.timeout)
        rec["geometry_meta"] = g_meta
        results.append(rec)

    # Always build aggregate report from ALL available completed families in output/fea
    all_recs: List[Dict] = []
    for fam in ALL_FAMILIES:
        fam_dir = out_root / fam
        sum_path = fam_dir / "fea_summary.json"
        if sum_path.exists():
            rec = json.loads(sum_path.read_text(encoding="utf-8"))
            g_meta_path = fam_dir / "geometry_meta.json"
            if g_meta_path.exists():
                rec["geometry_meta"] = json.loads(g_meta_path.read_text(encoding="utf-8"))
            all_recs.append(rec)

    cube_path = out_root / "_cube_validation" / "fea_summary.json"
    cube_rec = json.loads(cube_path.read_text(encoding="utf-8")) if cube_path.exists() else None

    report = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "family_count": len(all_recs),
        "total_solves": len(all_recs) * 3,
        "cube_validation": cube_rec,
        "families": all_recs,
    }
    report_path = out_root / "benchmark_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    generate_charts(report, out_root / "fea_benchmark_charts.png")
    write_markdown_report(report, REPO_ROOT / "docs" / "fea-benchmark-report.md")

    elapsed = time.perf_counter() - t_start
    print(f"\n=== DONE: {len(all_recs)}/13 families ({len(all_recs)*3} solves) in {elapsed:.1f}s ===")
    print(f"Report: {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
