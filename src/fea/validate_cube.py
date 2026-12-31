#!/usr/bin/env python3
"""
MANDATORY analytical validation: 40x40x40 mm solid PETG cube under frictionless uniaxial compression
along X, Y, Z (1.0% strain). Verifies exact match to analytical solution:
  F = E * A * eps = 2100 * 1600 * 0.01 = 33600.0 N
  E_eff = 2100.0 MPa
  von Mises = 21.0 MPa (uniform everywhere under frictionless BCs!)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from mesh_gmsh import mesh_stl_to_inp
from run_calculix import PETG_E_MPA, run_xyz_fea


def main() -> int:
    repo_root = SCRIPT_DIR.parent.parent
    work_dir = repo_root / "output" / "fea" / "_cube_validation"
    work_dir.mkdir(parents=True, exist_ok=True)

    # 40x40x40 cube matching studio coordinates: X,Y in [-20, 20], Z in [0, 40]
    cube = trimesh.creation.box(extents=[40.0, 40.0, 40.0])
    cube.apply_translation([0.0, 0.0, 20.0])
    stl_path = work_dir / "cube_40mm.stl"
    cube.export(str(stl_path))

    print("=== [1/2] Meshing 40x40x40 solid PETG cube with Gmsh ===")
    mesh_meta = mesh_stl_to_inp(stl_path, work_dir, order_prefer=2, mesh_size_mm=10.0, timeout_s=60)
    print(f"Mesh OK: {mesh_meta['element_type']}, nodes={mesh_meta['node_count']}, elems={mesh_meta['elem_count']}, vol={mesh_meta['tet_volume_mm3']} mm3")

    print("=== [2/2] Running CalculiX uniaxial compression X, Y, Z ===")
    summary = run_xyz_fea(work_dir, "_cube_validation", axes=("x", "y", "z"), timeout_s=120)

    failures = []
    for ax in ("x", "y", "z"):
        r = summary["axes"][ax]
        if abs(r["E_eff_mpa"] - PETG_E_MPA) >= 2.0:
            failures.append(f"{ax}: E_eff={r['E_eff_mpa']} != 2100.0")
        if abs(r["vm_mean_mpa"] - 21.0) >= 0.2:
            failures.append(f"{ax}: vm_mean={r['vm_mean_mpa']} != 21.0")
        if abs(r["vm_p99_mpa"] - 21.0) >= 0.5:
            failures.append(f"{ax}: vm_p99={r['vm_p99_mpa']} != 21.0")
        if abs(r["F_n"] - 33600.0) >= 30.0:
            failures.append(f"{ax}: F_n={r['F_n']} != 33600.0")
        if r["eq_err"] >= 0.001:
            failures.append(f"{ax}: eq_err={r['eq_err']} >= 0.001")
        if max(abs(r["rf_fixed_n"][(( {"x":0,"y":1,"z":2}[ax] + 1 ) % 3)]), abs(r["rf_fixed_n"][(( {"x":0,"y":1,"z":2}[ax] + 2 ) % 3)])) >= 0.1:
            failures.append(f"{ax}: transverse RBM rf_fixed={r['rf_fixed_n']}")

    print("\n=== CUBE VALIDATION RESULT ===")
    print(json.dumps(summary["axes"], indent=2))
    if failures:
        print("\nFAILED:")
        for msg in failures:
            print("  -", msg)
        return 1
    print("\nALL CUBE VALIDATION CHECKS PASSED (E=2100 MPa, vm=21.0 MPa, F=33600 N)!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
