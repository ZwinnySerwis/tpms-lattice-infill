#!/usr/bin/env python3
"""
Packs real CalculiX surface FEA meshes & X/Y/Z von Mises stress + displacement fields
into a compact (< 12 MB) 100% offline viewer/fea_results.js bundle for viewer/parametric_studio.html.
Uses vertex-clustered decimation ONLY for dense visualization surfaces (> 40k tris) while transferring
exact CalculiX node stress & displacement values via nearest-neighbor KD-tree. All numeric metrics in
JSON are exact unmodified CalculiX outputs.
"""
from __future__ import annotations

import base64
import json
import sys
from pathlib import Path
from typing import Tuple

import numpy as np
from scipy.spatial import cKDTree

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent.parent

ALL_FAMILIES = [
    "tri_p", "ogd", "l1", "chiral_woven", "chiral_x", "anti_chiral_111",
    "miura_sheet", "arch_coil", "arch_sheet", "atc_3d", "tri_gyroid", "tri_fks", "iwp",
]

MAX_VIS_TRIS = 38000


def b64(arr: np.ndarray) -> str:
    return base64.b64encode(np.ascontiguousarray(arr).tobytes()).decode("ascii")


def cluster_decimate(
    verts: np.ndarray,
    tris: np.ndarray,
    vm_map: dict[str, np.ndarray],
    u_map: dict[str, np.ndarray],
    max_tris: int = MAX_VIS_TRIS,
) -> Tuple[np.ndarray, np.ndarray, dict[str, np.ndarray], dict[str, np.ndarray]]:
    if len(tris) <= max_tris:
        return verts, tris, vm_map, u_map

    vmin = verts.min(axis=0)
    span = np.maximum(verts.max(axis=0) - vmin, 1e-6)
    # Iteratively pick coarsest cell size that brings tri count <= max_tris
    out_v, out_t = verts, tris
    best = (verts, tris)
    for cell_mm in (0.65, 0.80, 0.95, 1.15, 1.35, 1.60, 1.90):
        q = np.floor((verts - vmin) / cell_mm).astype(np.int64)
        # Pack (qx, qy, qz) into 1D int64 key
        keys = (q[:, 0] << 40) | (q[:, 1] << 20) | q[:, 2]
        uniq, inv = np.unique(keys, return_inverse=True)
        n_u = len(uniq)
        # Average vertex positions per cluster
        nv = np.zeros((n_u, 3), dtype=np.float64)
        cnt = np.zeros(n_u, dtype=np.float64)
        np.add.at(nv, inv, verts)
        np.add.at(cnt, inv, 1.0)
        nv /= np.maximum(cnt[:, None], 1.0)
        nt = inv[tris]
        # Drop degenerate triangles with repeated vertices
        valid = (nt[:, 0] != nt[:, 1]) & (nt[:, 1] != nt[:, 2]) & (nt[:, 2] != nt[:, 0])
        nt = nt[valid]
        # Remove unused vertices
        used, n_inv = np.unique(nt.ravel(), return_inverse=True)
        nv = nv[used].astype(np.float32)
        nt = n_inv.reshape(-1, 3).astype(np.uint32)
        best = (nv, nt)
        if len(nt) <= max_tris:
            break

    out_v, out_t = best
    # Transfer exact CalculiX stress/displacement fields via nearest original surface node (average of cluster)
    tree = cKDTree(verts)
    _, nn = tree.query(out_v, k=1)
    out_vm = {ax: vm_map[ax][nn].astype(np.float32) for ax in vm_map}
    out_u = {ax: u_map[ax][nn].astype(np.float32) for ax in u_map}
    return out_v, out_t, out_vm, out_u


def main() -> int:
    fea_root = REPO_ROOT / "output" / "fea"
    out_js = REPO_ROOT / "viewer" / "fea_results.js"

    families_payload = {}
    for fam in ALL_FAMILIES:
        fam_dir = fea_root / fam
        sum_path = fam_dir / "fea_summary.json"
        npz_path = fam_dir / "surface_fea.npz"
        if not sum_path.exists() or not npz_path.exists():
            print(f"[SKIP] {fam}: missing summary or npz", file=sys.stderr)
            continue
        summary = json.loads(sum_path.read_text(encoding="utf-8"))
        data = np.load(npz_path)

        verts = data["verts"].astype(np.float32)
        tris = data["tris"].astype(np.uint32)
        orig_t = len(tris)
        vm_map = {ax: data[f"vm_{ax}"].astype(np.float32) for ax in ("x", "y", "z")}
        u_map = {ax: data[f"u_{ax}"].astype(np.float32) for ax in ("x", "y", "z")}

        verts, tris, vm_map, u_map = cluster_decimate(verts, tris, vm_map, u_map, MAX_VIS_TRIS)
        n_v = int(len(verts))
        n_t = int(len(tris))

        vmin = verts.min(axis=0)
        vmax = verts.max(axis=0)
        span = np.maximum(vmax - vmin, 1e-6)
        vq = np.round(((verts - vmin) / span * 2.0 - 1.0) * 32767.0).clip(-32767, 32767).astype(np.int16)

        use_u16 = n_v <= 65535
        tri_arr = tris.astype(np.uint16 if use_u16 else np.uint32)

        axes_packed = {}
        for ax in ("x", "y", "z"):
            vm = vm_map[ax]
            u = u_map[ax]
            m = summary["axes"][ax]
            vm_scale = float(max(m["vm_p99_mpa"] * 1.25, 1.0))
            vm_u8 = np.round(np.clip(vm / vm_scale, 0.0, 1.0) * 255.0).astype(np.uint8)
            u_scale = float(max(np.max(np.abs(u)), 1e-6))
            u_i8 = np.round(np.clip(u / u_scale, -1.0, 1.0) * 127.0).astype(np.int8)
            axes_packed[ax] = {
                "vmScale": round(vm_scale, 3),
                "uScale": round(u_scale, 6),
                "vmB64": b64(vm_u8),
                "uB64": b64(u_i8),
                "metrics": {
                    "E_eff_mpa": m["E_eff_mpa"],
                    "E_eff_bbox_mpa": m["E_eff_bbox_mpa"],
                    "E_rel": m["E_rel"],
                    "F_n": m["F_n"],
                    "vm_max_mpa": m["vm_max_mpa"],
                    "vm_p99_mpa": m["vm_p99_mpa"],
                    "vm_p95_mpa": m["vm_p95_mpa"],
                    "vm_mean_mpa": m["vm_mean_mpa"],
                    "stress_conc_k": m["stress_conc_k"],
                    "uniformity_ratio": m["uniformity_ratio"],
                    "eps_yield_pct": m["eps_yield_pct"],
                    "F_yield_n": m["F_yield_n"],
                    "U_el_kj_m3": m["U_el_kj_m3"],
                    "U_el_spec_kj_m3": m["U_el_spec_kj_m3"],
                    "eq_err": m["eq_err"],
                    "solve_elapsed_s": m["solve_elapsed_s"],
                },
            }

        g_meta_path = fam_dir / "geometry_meta.json"
        g_meta = json.loads(g_meta_path.read_text(encoding="utf-8")) if g_meta_path.exists() else {}

        families_payload[fam] = {
            "nV": n_v,
            "nT": n_t,
            "idxType": "u16" if use_u16 else "u32",
            "bboxMin": [round(float(x), 4) for x in vmin],
            "bboxMax": [round(float(x), 4) for x in vmax],
            "vB64": b64(vq),
            "tB64": b64(tri_arr),
            "mesh": {
                "element_type": summary["mesh"]["element_type"],
                "node_count": summary["mesh"]["node_count"],
                "elem_count": summary["mesh"]["elem_count"],
                "rho_rel_pct": summary["mesh"]["rho_rel_pct"],
                "rho_studio_80_pct": g_meta.get("rel_dens_studio_80_pct", summary["mesh"]["rho_rel_pct"]),
            },
            "defaults": g_meta.get("defaults", {}),
            "aggregate": summary["aggregate"],
            "axes": axes_packed,
        }
        print(f"[PACK] {fam.ljust(16)} V={n_v:6d} T={n_t:6d} (orig {orig_t:6d}) idx={'u16' if use_u16 else 'u32'}")

    payload = {
        "meta": {
            "solver": "CalculiX 2.24 (ccx.exe SPOOLES) + Clipped-Kuhn SDF",
            "material": "PETG (E=2100 MPa, ν=0.38, σ_y=48 MPa)",
            "strain_pct": 1.0,
            "family_count": len(families_payload),
        },
        "families": families_payload,
    }
    js = "// Auto-generated by src/fea/pack_viewer_fea.py — real CalculiX 2.24 FEA results (offline bundle)\n"
    js += "window.FEA_RESULTS = " + json.dumps(payload, separators=(",", ":")) + ";\n"
    out_js.write_text(js, encoding="utf-8")
    size_mb = out_js.stat().st_size / (1024 * 1024)
    print(f"Wrote {out_js} ({size_mb:.2f} MB, {len(families_payload)} families)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
