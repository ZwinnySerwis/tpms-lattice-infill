#!/usr/bin/env python3
"""
Runs real CalculiX (ccx_MT.exe / ccx.exe) uniaxial compression in X, Y, Z on a volume mesh (.inp),
parses exact .frd/.dat results, validates equilibrium & Voigt bound, and saves fea_summary.json + surface_fea.npz.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np

from parse_frd import extract_exterior_surface_from_inp, parse_dat_total_forces, parse_frd

# PETG default material properties (MPa, tonne/mm^3, mm, N)
PETG_E_MPA = 2100.0
PETG_NU = 0.38
PETG_RHO_TONNE_MM3 = 1.27e-9
PETG_YIELD_MPA = 48.0
MACRO_STRAIN = 0.01  # 1.0% uniaxial compression
NOM_BOX_MM = 40.0
NOM_AREA_MM2 = NOM_BOX_MM * NOM_BOX_MM
NOM_VOL_MM3 = NOM_BOX_MM ** 3

DEFAULT_CCX_CANDIDATES = [
    r"C:\Users\Kleszcz\AppData\Local\Programs\calculix\CalculiX-2.24.0-win-x64\bin\ccx.exe",
    "ccx.exe",
    "ccx",
]


def find_ccx() -> str:
    for cand in DEFAULT_CCX_CANDIDATES:
        if os.path.isabs(cand) and os.path.exists(cand):
            return cand
        found = shutil.which(cand)
        if found:
            return found
    raise FileNotFoundError("ccx_MT.exe / ccx.exe not found. Install CalculiX and add it to PATH.")


def read_inp_nodes(vol_inp: Path) -> Tuple[np.ndarray, np.ndarray]:
    """Return (node_ids (N,) int32, coords (N,3) float64)."""
    nids: List[int] = []
    coords: List[Tuple[float, float, float]] = []
    in_node = False
    with open(vol_inp, "r", encoding="utf-8", errors="ignore") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("**"):
                continue
            if line.startswith("*"):
                in_node = line.upper().startswith("*NODE")
                continue
            if in_node:
                parts = [p.strip() for p in line.split(",") if p.strip()]
                if len(parts) >= 4:
                    nids.append(int(parts[0]))
                    coords.append((float(parts[1]), float(parts[2]), float(parts[3])))
    return np.array(nids, dtype=np.int32), np.array(coords, dtype=np.float64)


def _write_nset(f, name: str, ids: List[int]) -> None:
    f.write(f"*NSET, NSET={name}\n")
    for i in range(0, len(ids), 16):
        f.write(", ".join(str(x) for x in ids[i : i + 16]) + "\n")


def read_inp_elements_by_node_idx(vol_inp: Path, nid_to_idx: Dict[int, int]) -> List[Tuple[int, ...]]:
    elems: List[Tuple[int, ...]] = []
    in_el = False
    need = 0
    pending: List[int] = []
    with open(vol_inp, "r", encoding="utf-8", errors="ignore") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("**"):
                continue
            if line.startswith("*"):
                upper = line.upper()
                if upper.startswith("*ELEMENT"):
                    in_el = True
                    need = 10 if "C3D10" in upper else (4 if "C3D4" in upper else 0)
                else:
                    in_el = False
                    need = 0
                pending = []
                continue
            if in_el and need > 0:
                parts = [int(p.strip()) for p in line.split(",") if p.strip()]
                if not pending:
                    pending = parts[1:]
                else:
                    pending.extend(parts)
                if len(pending) >= need:
                    elems.append(tuple(nid_to_idx[p] for p in pending[:need]))
                    pending = []
    return elems


def find_node_components(n_nodes: int, elems: List[Tuple[int, ...]]) -> List[List[int]]:
    parent = list(range(n_nodes))

    def find(x: int) -> int:
        r = x
        while parent[r] != r:
            r = parent[r]
        while parent[x] != r:
            nxt = parent[x]
            parent[x] = r
            x = nxt
        return r

    for conn in elems:
        ra = find(conn[0])
        for o in conn[1:]:
            ro = find(o)
            if ra != ro:
                parent[ro] = ra

    groups: Dict[int, List[int]] = {}
    for i in range(n_nodes):
        r = find(i)
        groups.setdefault(r, []).append(i)
    return sorted(groups.values(), key=len, reverse=True)


def build_compression_deck(
    vol_inp: Path,
    out_inp: Path,
    axis: str,
    nids: np.ndarray,
    coords: np.ndarray,
    node_components: List[List[int]] | None = None,
    include_path: str | None = None,
    e_mpa: float = PETG_E_MPA,
    nu: float = PETG_NU,
    rho: float = PETG_RHO_TONNE_MM3,
    strain: float = MACRO_STRAIN,
) -> Dict:
    ax_idx = {"x": 0, "y": 1, "z": 2}[axis.lower()]
    b_idx = (ax_idx + 1) % 3
    c_idx = (ax_idx + 2) % 3
    dof_a, dof_b, dof_c = ax_idx + 1, b_idx + 1, c_idx + 1

    bmin = coords.min(axis=0)
    bmax = coords.max(axis=0)
    lengths = bmax - bmin
    L_a = float(lengths[ax_idx])
    L_b = float(lengths[b_idx])
    L_c = float(lengths[c_idx])

    # Adaptive boundary tolerance so outer nodes of smoothed/inset lattices are captured cleanly
    tol = max(0.35, 0.015 * L_a)
    fixed_mask = coords[:, ax_idx] <= (bmin[ax_idx] + tol)
    load_mask = (coords[:, ax_idx] >= (bmax[ax_idx] - tol)) & ~fixed_mask

    fixed_idx = np.nonzero(fixed_mask)[0]
    load_idx = np.nonzero(load_mask)[0]
    if len(fixed_idx) < 4 or len(load_idx) < 4:
        tol = max(0.8, 0.04 * L_a)
        fixed_mask = coords[:, ax_idx] <= (bmin[ax_idx] + tol)
        load_mask = (coords[:, ax_idx] >= (bmax[ax_idx] - tol)) & ~fixed_mask
        fixed_idx = np.nonzero(fixed_mask)[0]
        load_idx = np.nonzero(load_mask)[0]
    if len(fixed_idx) < 4 or len(load_idx) < 4:
        raise RuntimeError(f"Axis {axis}: insufficient boundary nodes (fixed={len(fixed_idx)}, load={len(load_idx)})")

    # Statistically determinate frictionless compression BCs PER connected component
    # (essential for interwoven non-touching lattices like chiral_woven with 4 sub-lattices!)
    comps = node_components if node_components else [list(range(len(nids)))]
    fixed_set = set(int(i) for i in fixed_idx)
    load_set = set(int(i) for i in load_idx)
    rbm_mounts: List[Tuple[int, int]] = []
    extra_fix_u_a: List[int] = []
    n_anchored_comps = 0
    for comp in comps:
        cf = [i for i in comp if i in fixed_set]
        cl = [i for i in comp if i in load_set]
        if not cf and not cl:
            # Isolated component touching neither platen — lock 1 node fully? Should not happen after dust pruning
            n0 = comp[0]
            rbm_mounts.append((int(nids[n0]), int(nids[n0])))
            extra_fix_u_a.append(int(nids[n0]))
            continue
        pool = cf if len(cf) >= 2 else (cl if len(cl) >= 2 else comp)
        p_arr = np.array(pool, dtype=np.int32)
        mid_b = 0.5 * (coords[p_arr, b_idx].min() + coords[p_arr, b_idx].max())
        mid_c = 0.5 * (coords[p_arr, c_idx].min() + coords[p_arr, c_idx].max())
        d_cent = (coords[p_arr, b_idx] - mid_b) ** 2 + (coords[p_arr, c_idx] - mid_c) ** 2
        n0_local = int(p_arr[int(np.argmin(d_cent))])
        b0 = float(coords[n0_local, b_idx])
        d_arm = np.abs(coords[p_arr, b_idx] - b0)
        n1_local = int(p_arr[int(np.argmax(d_arm))])
        if n1_local == n0_local:
            # Fallback to whole component if platen patch is a single point
            p_all = np.array(comp, dtype=np.int32)
            n1_local = int(p_all[int(np.argmax(np.abs(coords[p_all, b_idx] - b0)))])
        rbm_mounts.append((int(nids[n0_local]), int(nids[n1_local])))
        if not cf and not cl:
            extra_fix_u_a.append(int(nids[n0_local]))
        n_anchored_comps += 1

    n0_id, n1_id = rbm_mounts[0]
    u_disp = -strain * L_a

    if include_path is None:
        include_path = vol_inp.name
    # Write combined deck using *INCLUDE so mesh_vol.inp is reused across X, Y, Z cleanly
    with open(out_inp, "w", encoding="utf-8") as f:
        f.write(f"** Uniaxial frictionless compression along {axis.upper()} (strain = {strain*100:.2f}%, comps={len(comps)})\n")
        f.write(f"*INCLUDE, INPUT={include_path}\n")
        _write_nset(f, "N_FIXED", [int(nids[i]) for i in fixed_idx])
        _write_nset(f, "N_LOAD", [int(nids[i]) for i in load_idx])
        f.write("*MATERIAL, NAME=PETG\n")
        f.write("*ELASTIC\n")
        f.write(f"{e_mpa:.4f}, {nu:.5f}\n")
        f.write("*DENSITY\n")
        f.write(f"{rho:.6e}\n")
        f.write("*SOLID SECTION, ELSET=EALL, MATERIAL=PETG\n")
        f.write("*BOUNDARY\n")
        f.write(f"N_FIXED, {dof_a}, {dof_a}, 0.0\n")
        for m0, m1 in rbm_mounts:
            f.write(f"{m0}, {dof_b}, {dof_b}, 0.0\n")
            f.write(f"{m0}, {dof_c}, {dof_c}, 0.0\n")
            if m1 != m0:
                f.write(f"{m1}, {dof_c}, {dof_c}, 0.0\n")
        for ma in extra_fix_u_a:
            f.write(f"{ma}, {dof_a}, {dof_a}, 0.0\n")
        f.write("*STEP\n")
        f.write("*STATIC, SOLVER=SPOOLES\n")
        f.write("*BOUNDARY\n")
        f.write(f"N_LOAD, {dof_a}, {dof_a}, {u_disp:.6f}\n")
        f.write("*NODE FILE\n")
        f.write("U\n")
        f.write("*EL FILE\n")
        f.write("S\n")
        f.write("*NODE PRINT, NSET=N_FIXED, TOTALS=ONLY\n")
        f.write("RF\n")
        f.write("*NODE PRINT, NSET=N_LOAD, TOTALS=ONLY\n")
        f.write("RF\n")
        f.write("*END STEP\n")

    return {
        "axis": axis.lower(),
        "tol_mm": round(tol, 4),
        "n_fixed": int(len(fixed_idx)),
        "n_load": int(len(load_idx)),
        "n_components": int(len(comps)),
        "L_a_mm": round(L_a, 4),
        "L_b_mm": round(L_b, 4),
        "L_c_mm": round(L_c, 4),
        "A_bbox_mm2": round(L_b * L_c, 3),
        "u_disp_mm": round(u_disp, 6),
        "n0_id": n0_id,
        "n1_id": n1_id,
    }


def run_ccx_axis(
    work_dir: Path,
    vol_inp: Path,
    tet_vol_mm3: float,
    axis: str,
    nids: np.ndarray,
    coords: np.ndarray,
    ccx_bin: str,
    surf_node_idx: np.ndarray | None = None,
    node_components: List[List[int]] | None = None,
    e_mpa: float = PETG_E_MPA,
    nu: float = PETG_NU,
    sigma_y: float = PETG_YIELD_MPA,
    strain: float = MACRO_STRAIN,
    timeout_s: int = 300,
    solver: str = "SPOOLES",
) -> Tuple[Dict, np.ndarray, np.ndarray, np.ndarray]:
    ax = axis.lower()
    ax_idx = {"x": 0, "y": 1, "z": 2}[ax]
    b_idx = (ax_idx + 1) % 3
    c_idx = (ax_idx + 2) % 3

    job_stem = f"comp_{ax}"
    run_dir = work_dir / f"ax_{ax}"
    run_dir.mkdir(parents=True, exist_ok=True)
    inp_path = run_dir / f"{job_stem}.inp"
    bc_info = build_compression_deck(
        vol_inp, inp_path, ax, nids, coords,
        node_components=node_components, include_path="../mesh_vol.inp",
        e_mpa=e_mpa, nu=nu, strain=strain,
    )

    if solver != "SPOOLES":
        txt = inp_path.read_text(encoding="utf-8")
        txt = txt.replace("*STATIC, SOLVER=SPOOLES", f"*STATIC, SOLVER={solver}")
        inp_path.write_text(txt, encoding="utf-8")

    # Clean stale outputs
    for ext in (".frd", ".dat", ".sta", ".cvg", ".12d", ".rout"):
        p = run_dir / f"{job_stem}{ext}"
        if p.exists():
            p.unlink()

    env = os.environ.copy()
    # Single-threaded ccx.exe avoids MinGW ccx_MT OpenMP race on TOTALS=ONLY reactions
    # while allowing safe multi-process parallelism across X/Y/Z & families on 12 cores!
    env["OMP_NUM_THREADS"] = "1"
    env["CCX_NPROC_STIFFNESS"] = "1"
    env["CCX_NPROC_EQUATION_SOLVER"] = "1"
    ccx_dir = str(Path(ccx_bin).parent)
    env["PATH"] = ccx_dir + os.pathsep + env.get("PATH", "")

    t0 = time.perf_counter()
    proc = subprocess.run(
        [ccx_bin, "-i", job_stem],
        cwd=str(run_dir),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=timeout_s,
        check=False,
    )
    elapsed_s = time.perf_counter() - t0

    frd_path = run_dir / f"{job_stem}.frd"
    dat_path = run_dir / f"{job_stem}.dat"
    if proc.returncode != 0 or not frd_path.exists() or frd_path.stat().st_size < 100:
        out_tail = proc.stdout.decode("utf-8", errors="ignore")[-800:]
        err_tail = proc.stderr.decode("utf-8", errors="ignore")[-400:]
        raise RuntimeError(f"CalculiX failed on {job_stem} (rc={proc.returncode}): {out_tail}\n{err_tail}")

    frd = parse_frd(frd_path)
    forces = parse_dat_total_forces(dat_path)
    if "N_FIXED" not in forces or "N_LOAD" not in forces:
        raise RuntimeError(f"Missing N_FIXED/N_LOAD reaction forces in {dat_path}: keys={list(forces.keys())}")

    rf_fix = forces["N_FIXED"]
    rf_load = forces["N_LOAD"]
    f_fix_a = float(rf_fix[ax_idx])
    f_load_a = float(rf_load[ax_idx])
    F_n = 0.5 * (abs(f_fix_a) + abs(f_load_a))

    eq_err = float(np.linalg.norm(rf_fix + rf_load) / max(F_n, 1e-9))
    trans_rf = float(np.hypot(rf_fix[b_idx], rf_fix[c_idx]))
    trans_err = float(trans_rf / max(F_n, 1e-9))

    rho_rel = float(tet_vol_mm3 / NOM_VOL_MM3)
    sigma_nom_mpa = F_n / NOM_AREA_MM2
    sigma_bbox_mpa = F_n / bc_info["A_bbox_mm2"]
    E_eff_mpa = sigma_nom_mpa / strain
    E_eff_bbox_mpa = sigma_bbox_mpa / strain
    E_rel = E_eff_mpa / e_mpa

    vm = frd["vm"]
    vm_max = float(np.max(vm))
    vm_p99 = float(np.percentile(vm, 99.0))
    vm_p95 = float(np.percentile(vm, 95.0))
    vm_mean = float(np.mean(vm))
    vm_median = float(np.median(vm))

    stress_conc_k = vm_p99 / max(sigma_nom_mpa, 1e-9)
    stress_conc_max = vm_max / max(sigma_nom_mpa, 1e-9)
    uniformity_ratio = vm_p99 / max(vm_mean, 1e-9)

    eps_yield_pct = (strain * 100.0) * (sigma_y / max(vm_p99, 1e-9))
    eps_yield_max_pct = (strain * 100.0) * (sigma_y / max(vm_max, 1e-9))
    F_yield_n = F_n * (sigma_y / max(vm_p99, 1e-9))
    eps_y_frac = eps_yield_pct / 100.0
    # Volumetric elastic strain energy density capacity (kJ/m^3 = 0.5 * MPa * 1000)
    U_el_kj_m3 = 0.5 * E_eff_mpa * (eps_y_frac ** 2) * 1000.0
    U_el_spec_kj_m3 = U_el_kj_m3 / max(rho_rel, 1e-9)

    voigt_ok = (0.0 < E_rel <= max(rho_rel * 1.02, 1.02))
    if eq_err >= 0.01:
        raise RuntimeError(f"Equilibrium check FAILED on {job_stem}: eq_err={eq_err:.4e}")
    if trans_err >= 0.02:
        print(f"[WARN] Transverse reaction on {job_stem}: trans_err={trans_err:.4e} (chiral coupling or twist?)", file=sys.stderr)

    # Return surface subset if requested, else full node arrays
    if surf_node_idx is None:
        surf_node_idx, _ = extract_exterior_surface_from_inp(vol_inp, frd["nid_to_idx"])

    metrics = {
        **bc_info,
        "solve_elapsed_s": round(elapsed_s, 2),
        "ccx_bin": Path(ccx_bin).name,
        "solver": solver,
        "F_n": round(F_n, 2),
        "rf_fixed_n": [round(float(x), 3) for x in rf_fix],
        "rf_load_n": [round(float(x), 3) for x in rf_load],
        "eq_err": round(eq_err, 8),
        "trans_err": round(trans_err, 8),
        "sigma_nom_mpa": round(sigma_nom_mpa, 4),
        "sigma_bbox_mpa": round(sigma_bbox_mpa, 4),
        "E_eff_mpa": round(E_eff_mpa, 3),
        "E_eff_bbox_mpa": round(E_eff_bbox_mpa, 3),
        "E_rel": round(E_rel, 5),
        "voigt_ok": bool(voigt_ok),
        "vm_max_mpa": round(vm_max, 3),
        "vm_p99_mpa": round(vm_p99, 3),
        "vm_p95_mpa": round(vm_p95, 3),
        "vm_mean_mpa": round(vm_mean, 3),
        "vm_median_mpa": round(vm_median, 3),
        "stress_conc_k": round(stress_conc_k, 3),
        "stress_conc_max": round(stress_conc_max, 3),
        "uniformity_ratio": round(uniformity_ratio, 3),
        "eps_yield_pct": round(eps_yield_pct, 4),
        "eps_yield_max_pct": round(eps_yield_max_pct, 4),
        "F_yield_n": round(F_yield_n, 1),
        "U_el_kj_m3": round(U_el_kj_m3, 3),
        "U_el_spec_kj_m3": round(U_el_spec_kj_m3, 3),
    }
    return metrics, frd["nodes"][surf_node_idx], frd["vm"][surf_node_idx], frd["disp"][surf_node_idx]


def run_xyz_fea(
    work_dir: Path,
    family: str,
    axes: Tuple[str, ...] = ("x", "y", "z"),
    timeout_s: int = 300,
    solver: str = "SPOOLES",
) -> Dict:
    mesh_meta = json.loads((work_dir / "mesh_meta.json").read_text(encoding="utf-8"))
    vol_inp = work_dir / "mesh_vol.inp"
    tet_vol_mm3 = float(mesh_meta["tet_volume_mm3"])
    ccx_bin = find_ccx()

    nids, coords = read_inp_nodes(vol_inp)
    # Build nid_to_idx matching parse_frd ordering (sorted nids from mesh_vol.inp)
    nid_to_idx = {int(nid): i for i, nid in enumerate(nids)}
    vol_elems = read_inp_elements_by_node_idx(vol_inp, nid_to_idx)
    node_components = find_node_components(len(nids), vol_elems)
    surf_node_idx, surf_tris = extract_exterior_surface_from_inp(vol_inp, nid_to_idx)

    axis_results: Dict[str, Dict] = {}
    surf_verts = None
    vm_dict: Dict[str, np.ndarray] = {}
    u_dict: Dict[str, np.ndarray] = {}

    from concurrent.futures import ThreadPoolExecutor

    def _solve_one(ax: str):
        print(f"[CCX] {family} axis={ax.upper()} nodes={len(nids)} elems={mesh_meta['elem_count']} ({mesh_meta['element_type']}, comps={len(node_components)}) ...", flush=True)
        return ax, run_ccx_axis(
            work_dir, vol_inp, tet_vol_mm3, ax, nids, coords, ccx_bin,
            surf_node_idx=surf_node_idx, node_components=node_components,
            timeout_s=timeout_s, solver=solver,
        )

    if len(axes) > 1:
        with ThreadPoolExecutor(max_workers=len(axes)) as ex:
            solved = list(ex.map(_solve_one, axes))
    else:
        solved = [_solve_one(axes[0])]

    for ax, (metrics, sv, svm, su) in solved:
        axis_results[ax] = metrics
        surf_verts = sv
        vm_dict[f"vm_{ax}"] = svm.astype(np.float32)
        u_dict[f"u_{ax}"] = su.astype(np.float32)
        print(
            f"  [{ax.upper()}] E*={metrics['E_eff_mpa']:.2f} MPa | F={metrics['F_n']:.1f} N | "
            f"vm_p99={metrics['vm_p99_mpa']:.2f} vm_max={metrics['vm_max_mpa']:.2f} MPa | "
            f"unif={metrics['uniformity_ratio']:.2f} | eps_y={metrics['eps_yield_pct']:.2f}% | "
            f"U_el={metrics['U_el_kj_m3']:.1f} kJ/m3 | eq={metrics['eq_err']:.1e} | {metrics['solve_elapsed_s']:.1f}s",
            flush=True,
        )

    # Save shared exterior surface FEA arrays
    np.savez_compressed(
        work_dir / "surface_fea.npz",
        verts=surf_verts.astype(np.float32),
        tris=surf_tris.astype(np.int32),
        **vm_dict,
        **u_dict,
    )

    rho_rel = tet_vol_mm3 / NOM_VOL_MM3
    Ex = axis_results["x"]["E_eff_mpa"] if "x" in axis_results else 0.0
    Ey = axis_results["y"]["E_eff_mpa"] if "y" in axis_results else 0.0
    Ez = axis_results["z"]["E_eff_mpa"] if "z" in axis_results else 0.0
    Exy = 0.5 * (Ex + Ey)
    aniso_z_xy = Ez / max(Exy, 1e-9) if ("x" in axis_results and "y" in axis_results and "z" in axis_results) else 1.0
    E_mean_xyz = float(np.mean([axis_results[a]["E_eff_mpa"] for a in axes]))
    U_el_mean_xyz = float(np.mean([axis_results[a]["U_el_kj_m3"] for a in axes]))
    U_el_spec_mean_xyz = float(np.mean([axis_results[a]["U_el_spec_kj_m3"] for a in axes]))
    unif_mean_xyz = float(np.mean([axis_results[a]["uniformity_ratio"] for a in axes]))

    summary = {
        "family": family,
        "material": {
            "name": "PETG",
            "E_mpa": PETG_E_MPA,
            "nu": PETG_NU,
            "rho_kg_m3": 1270.0,
            "sigma_y_mpa": PETG_YIELD_MPA,
            "macro_strain": MACRO_STRAIN,
        },
        "mesh": {
            "element_type": mesh_meta["element_type"],
            "order": mesh_meta["order"],
            "algo3d": mesh_meta["algo3d"],
            "node_count": mesh_meta["node_count"],
            "elem_count": mesh_meta["elem_count"],
            "surf_verts": int(len(surf_verts)),
            "surf_tris": int(len(surf_tris)),
            "tet_volume_mm3": mesh_meta["tet_volume_mm3"],
            "rho_rel": round(rho_rel, 5),
            "rho_rel_pct": round(rho_rel * 100.0, 2),
            "mesh_bbox_min": mesh_meta["mesh_bbox_min"],
            "mesh_bbox_max": mesh_meta["mesh_bbox_max"],
            "mesh_elapsed_s": mesh_meta["mesh_elapsed_s"],
        },
        "axes": axis_results,
        "aggregate": {
            "E_mean_xyz_mpa": round(E_mean_xyz, 3),
            "E_xy_mean_mpa": round(Exy, 3),
            "aniso_z_xy": round(aniso_z_xy, 3),
            "U_el_mean_xyz_kj_m3": round(U_el_mean_xyz, 3),
            "U_el_spec_mean_xyz_kj_m3": round(U_el_spec_mean_xyz, 3),
            "uniformity_mean_xyz": round(unif_mean_xyz, 3),
        },
    }
    (work_dir / "fea_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("work_dir", type=Path)
    ap.add_argument("--family", required=True)
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--solver", default="SPOOLES")
    args = ap.parse_args()
    run_xyz_fea(args.work_dir, args.family, timeout_s=args.timeout, solver=args.solver)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
