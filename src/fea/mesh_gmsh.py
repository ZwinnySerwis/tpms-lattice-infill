#!/usr/bin/env python3
"""
Clean STL -> Gmsh 3D tetrahedral mesh (.inp) with volume-only elements (C3D10 preferred, C3D4 fallback).
Invokes real gmsh.exe strictly as an isolated CLI subprocess.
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

import manifold3d as m3d
import numpy as np
import trimesh


DEFAULT_GMSH_CANDIDATES = [
    r"C:\Users\Kleszcz\AppData\Local\Programs\gmsh\gmsh-4.15.2-Windows64\gmsh.exe",
    "gmsh.exe",
    "gmsh",
]


def find_gmsh() -> str:
    for cand in DEFAULT_GMSH_CANDIDATES:
        if os.path.isabs(cand) and os.path.exists(cand):
            return cand
        found = shutil.which(cand)
        if found:
            return found
    raise FileNotFoundError("gmsh.exe not found. Install Gmsh and add it to PATH.")


def clean_and_heal_stl(in_stl: Path, out_stl: Path) -> Dict:
    mesh = trimesh.load(str(in_stl), force="mesh", process=False)
    if not isinstance(mesh, trimesh.Trimesh):
        raise ValueError(f"Loaded geometry is not a Trimesh: {type(mesh)}")

    mesh.merge_vertices(merge_tex=False, merge_norm=False, digits_vertex=4)
    mesh.update_faces(mesh.unique_faces())
    mesh.update_faces(mesh.nondegenerate_faces(height=1e-6))
    mesh.remove_unreferenced_vertices()

    # Keep largest connected component by face count
    comps = mesh.split(only_watertight=False)
    dropped_comps = max(0, len(comps) - 1)
    if len(comps) > 1:
        mesh = max(comps, key=lambda c: len(c.faces))

    healed_via_manifold = False
    if (not mesh.is_watertight) or (not mesh.is_winding_consistent) or (mesh.volume <= 0):
        trimesh.repair.fix_normals(mesh)
        trimesh.repair.fix_inversion(mesh)
        if not mesh.is_watertight:
            try:
                mp_in = m3d.Mesh(
                    vert_properties=np.asarray(mesh.vertices, dtype=np.float32),
                    tri_verts=np.asarray(mesh.faces, dtype=np.uint32),
                )
                man = m3d.Manifold(mp_in)
                mp_out = man.to_mesh()
                mesh = trimesh.Trimesh(
                    vertices=np.asarray(mp_out.vert_properties[:, :3], dtype=np.float64),
                    faces=np.asarray(mp_out.tri_verts, dtype=np.int64),
                    process=True,
                )
                healed_via_manifold = True
            except Exception as exc:
                print(f"[WARN] manifold3d heal failed: {exc}", file=sys.stderr)

    # Ensure positive outward volume
    if mesh.is_watertight and mesh.volume < 0:
        mesh.invert()

    out_stl.parent.mkdir(parents=True, exist_ok=True)
    mesh.export(str(out_stl))
    vol = float(mesh.volume) if mesh.is_watertight else 0.0
    bounds = mesh.bounds.tolist()
    return {
        "clean_stl": str(out_stl),
        "vertices": int(len(mesh.vertices)),
        "faces": int(len(mesh.faces)),
        "is_watertight": bool(mesh.is_watertight),
        "is_winding_consistent": bool(mesh.is_winding_consistent),
        "dropped_components": int(dropped_comps),
        "healed_via_manifold": bool(healed_via_manifold),
        "stl_volume_mm3": round(vol, 3),
        "stl_rho_rel": round(vol / 64000.0, 5),
        "bbox_min": [round(float(x), 4) for x in bounds[0]],
        "bbox_max": [round(float(x), 4) for x in bounds[1]],
    }


def parse_gmsh_inp_volume_only(inp_path: Path) -> Tuple[Dict[int, Tuple[float, float, float]], str, List[Tuple[int, List[int]]]]:
    nodes: Dict[int, Tuple[float, float, float]] = {}
    vol_elems: List[Tuple[int, List[int]]] = []
    elem_type = ""

    section = None
    cur_el_type = None
    pending_eid = None
    pending_conn: List[int] = []

    def flush_pending():
        nonlocal pending_eid, pending_conn
        if pending_eid is not None and pending_conn:
            vol_elems.append((pending_eid, pending_conn))
        pending_eid = None
        pending_conn = []

    with open(inp_path, "r", encoding="utf-8", errors="ignore") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("**"):
                continue
            if line.startswith("*"):
                flush_pending()
                upper = line.upper()
                if upper.startswith("*NODE") and not upper.startswith("*NODE ") :
                    section = "NODE"
                elif upper.startswith("*NODE,"):
                    section = "NODE"
                elif upper.startswith("*ELEMENT"):
                    section = "ELEMENT"
                    cur_el_type = ""
                    for part in upper.split(","):
                        if "TYPE=" in part:
                            cur_el_type = part.split("=", 1)[1].strip()
                    if cur_el_type in ("C3D10", "C3D4"):
                        elem_type = cur_el_type
                else:
                    section = None
                    cur_el_type = None
                continue

            if section == "NODE":
                parts = [p.strip() for p in line.split(",") if p.strip()]
                if len(parts) >= 4:
                    nid = int(parts[0])
                    nodes[nid] = (float(parts[1]), float(parts[2]), float(parts[3]))
            elif section == "ELEMENT" and cur_el_type in ("C3D10", "C3D4"):
                # Gmsh wraps 10-node C3D10 connectivity across 2 lines (trailing comma)
                parts = [p.strip() for p in line.split(",") if p.strip()]
                if not parts:
                    continue
                if pending_eid is None:
                    pending_eid = int(parts[0])
                    pending_conn = [int(p) for p in parts[1:]]
                else:
                    pending_conn.extend(int(p) for p in parts)
                needed = 10 if cur_el_type == "C3D10" else 4
                if len(pending_conn) >= needed:
                    pending_conn = pending_conn[:needed]
                    flush_pending()

    flush_pending()
    if not vol_elems:
        raise RuntimeError(f"No C3D10/C3D4 volume elements found in {inp_path}")
    return nodes, elem_type, vol_elems


def compute_tet_volumes(nodes: Dict[int, Tuple[float, float, float]], vol_elems: List[Tuple[int, List[int]]]) -> Tuple[float, int, float]:
    # Corner nodes are always first 4 nodes in both C3D4 and C3D10
    p0 = np.array([nodes[c[0]] for _, c in vol_elems], dtype=np.float64)
    p1 = np.array([nodes[c[1]] for _, c in vol_elems], dtype=np.float64)
    p2 = np.array([nodes[c[2]] for _, c in vol_elems], dtype=np.float64)
    p3 = np.array([nodes[c[3]] for _, c in vol_elems], dtype=np.float64)
    signed_vols = np.einsum("ij,ij->i", p1 - p0, np.cross(p2 - p0, p3 - p0)) / 6.0
    neg_count = int(np.sum(signed_vols <= 0.0))
    total_vol = float(np.sum(np.abs(signed_vols)))
    min_vol = float(np.min(signed_vols))
    return total_vol, neg_count, min_vol


def write_clean_vol_inp(
    out_inp: Path,
    nodes: Dict[int, Tuple[float, float, float]],
    elem_type: str,
    vol_elems: List[Tuple[int, List[int]]],
) -> Tuple[int, int, List[float], List[float], int]:
    used_nids = sorted({nid for _, conn in vol_elems for nid in conn})
    nid_remap = {old: i + 1 for i, old in enumerate(used_nids)}

    # Check if any tet has negative Jacobian (orientation) and flip nodes (2,3) if needed
    flipped = 0
    fixed_elems: List[Tuple[int, List[int]]] = []
    for idx, (_, conn) in enumerate(vol_elems, start=1):
        p0 = np.array(nodes[conn[0]])
        p1 = np.array(nodes[conn[1]])
        p2 = np.array(nodes[conn[2]])
        p3 = np.array(nodes[conn[3]])
        sv = float(np.dot(p1 - p0, np.cross(p2 - p0, p3 - p0))) / 6.0
        c = list(conn)
        if sv < 0.0:
            if elem_type == "C3D10":
                # Swap corner 1<->2 and corresponding midside nodes: (0,1)->(0,2) is idx 4<->6, (1,3)->(2,3) is idx 8<->9
                c[1], c[2] = c[2], c[1]
                c[4], c[6] = c[6], c[4]
                c[8], c[9] = c[9], c[8]
            else:
                c[1], c[2] = c[2], c[1]
            flipped += 1
        fixed_elems.append((idx, [nid_remap[n] for n in c]))

    coords = np.array([nodes[old] for old in used_nids], dtype=np.float64)
    bmin = coords.min(axis=0).tolist()
    bmax = coords.max(axis=0).tolist()

    with open(out_inp, "w", encoding="utf-8") as f:
        f.write("*NODE, NSET=NALL\n")
        for i, old in enumerate(used_nids, start=1):
            x, y, z = nodes[old]
            f.write(f"{i}, {x:.6f}, {y:.6f}, {z:.6f}\n")
        f.write(f"*ELEMENT, TYPE={elem_type}, ELSET=EALL\n")
        for eid, conn in fixed_elems:
            if elem_type == "C3D10":
                f.write(f"{eid}, {conn[0]}, {conn[1]}, {conn[2]}, {conn[3]}, {conn[4]}, {conn[5]}, {conn[6]}, {conn[7]},\n")
                f.write(f"{conn[8]}, {conn[9]}\n")
            else:
                f.write(f"{eid}, {conn[0]}, {conn[1]}, {conn[2]}, {conn[3]}\n")
    return len(used_nids), len(fixed_elems), bmin, bmax, flipped


def run_gmsh_once(
    gmsh_bin: str,
    clean_stl: Path,
    work_dir: Path,
    order: int,
    algo3d: int,
    mesh_size_mm: float = 0.0,
    timeout_s: int = 180,
) -> Tuple[bool, str, Path]:
    geo_path = work_dir / f"gmsh_o{order}_a{algo3d}.geo"
    raw_inp = work_dir / f"gmsh_raw_o{order}_a{algo3d}.inp"
    log_path = work_dir / f"gmsh_o{order}_a{algo3d}.log"

    stl_posix = str(clean_stl).replace("\\", "/")
    size_lines = ""
    if mesh_size_mm > 0:
        size_lines = (
            f"Mesh.CharacteristicLengthMin = {mesh_size_mm * 0.5:.4f};\n"
            f"Mesh.CharacteristicLengthMax = {mesh_size_mm:.4f};\n"
        )
    geo_text = (
        f'Merge "{stl_posix}";\n'
        "Surface Loop(1) = {1};\n"
        "Volume(1) = {1};\n"
        "Physical Volume(1) = {1};\n"
        f"Mesh.Algorithm3D = {algo3d};\n"
        "Mesh.Optimize = 1;\n"
        f"Mesh.ElementOrder = {order};\n"
        f"Mesh.HighOrderOptimize = {2 if order == 2 else 0};\n"
        "Mesh.SaveAll = 0;\n"
        "General.NumThreads = 12;\n"
        "General.Terminal = 1;\n"
        f"{size_lines}"
    )
    geo_path.write_text(geo_text, encoding="utf-8")
    if raw_inp.exists():
        raw_inp.unlink()

    cmd = [
        gmsh_bin,
        str(geo_path),
        "-3",
        "-order", str(order),
        "-format", "inp",
        "-o", str(raw_inp),
        "-log", str(log_path),
        "-nopopup",
    ]
    t0 = time.perf_counter()
    try:
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout_s, check=False)
        elapsed = time.perf_counter() - t0
    except subprocess.TimeoutExpired:
        return False, f"timeout after {timeout_s}s", raw_inp

    if proc.returncode != 0 or not raw_inp.exists() or raw_inp.stat().st_size < 100:
        tail = ""
        if log_path.exists():
            tail = log_path.read_text(encoding="utf-8", errors="ignore")[-400:]
        return False, f"rc={proc.returncode} elapsed={elapsed:.1f}s tail={tail}", raw_inp
    return True, f"ok elapsed={elapsed:.1f}s", raw_inp


def mesh_stl_to_inp(
    in_stl: Path,
    work_dir: Path,
    order_prefer: int = 2,
    mesh_size_mm: float = 0.0,
    timeout_s: int = 180,
) -> Dict:
    gmsh_bin = find_gmsh()
    work_dir.mkdir(parents=True, exist_ok=True)
    clean_stl = work_dir / "clean.stl"
    t_all = time.perf_counter()

    stl_info = clean_and_heal_stl(in_stl, clean_stl)
    attempts = []
    if order_prefer == 2:
        attempts = [(2, 10), (2, 1), (2, 4), (1, 10), (1, 1)]
    else:
        attempts = [(1, 10), (1, 1), (1, 4)]

    chosen = None
    last_msg = ""
    for order, algo in attempts:
        ok, msg, raw_inp = run_gmsh_once(gmsh_bin, clean_stl, work_dir, order, algo, mesh_size_mm, timeout_s)
        print(f"[GMSH] {in_stl.name} order={order} algo3D={algo}: {msg}")
        last_msg = msg
        if ok:
            try:
                nodes, elem_type, vol_elems = parse_gmsh_inp_volume_only(raw_inp)
                total_vol, neg_count, min_vol = compute_tet_volumes(nodes, vol_elems)
                if stl_info["stl_volume_mm3"] > 0:
                    ratio = total_vol / stl_info["stl_volume_mm3"]
                    if ratio < 0.85 or ratio > 1.15:
                        print(f"[WARN] volume mismatch ratio={ratio:.3f} (tet={total_vol:.1f} vs stl={stl_info['stl_volume_mm3']:.1f}), trying next")
                        continue
                chosen = (order, algo, nodes, elem_type, vol_elems, total_vol, neg_count, min_vol)
                break
            except Exception as exc:
                print(f"[WARN] failed parsing {raw_inp}: {exc}")
                last_msg = str(exc)

    if chosen is None:
        raise RuntimeError(f"Gmsh failed all attempts on {in_stl}: {last_msg}")

    order, algo, nodes, elem_type, vol_elems, total_vol, neg_count, min_vol = chosen
    vol_inp = work_dir / "mesh_vol.inp"
    n_nodes, n_elems, bmin, bmax, flipped = write_clean_vol_inp(vol_inp, nodes, elem_type, vol_elems)

    meta = {
        **stl_info,
        "gmsh_bin": gmsh_bin,
        "mesh_vol_inp": str(vol_inp),
        "order": int(order),
        "algo3d": int(algo),
        "element_type": elem_type,
        "node_count": int(n_nodes),
        "elem_count": int(n_elems),
        "tet_volume_mm3": round(total_vol, 3),
        "tet_rho_rel": round(total_vol / 64000.0, 5),
        "flipped_tets": int(flipped),
        "raw_neg_tets": int(neg_count),
        "min_abs_tet_vol_mm3": round(abs(min_vol), 9),
        "mesh_bbox_min": [round(float(x), 4) for x in bmin],
        "mesh_bbox_max": [round(float(x), 4) for x in bmax],
        "mesh_elapsed_s": round(time.perf_counter() - t_all, 2),
    }
    (work_dir / "mesh_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("stl", type=Path)
    ap.add_argument("work_dir", type=Path)
    ap.add_argument("--order", type=int, default=2, choices=[1, 2])
    ap.add_argument("--mesh-size", type=float, default=0.0)
    ap.add_argument("--timeout", type=int, default=180)
    args = ap.parse_args()
    meta = mesh_stl_to_inp(args.stl, args.work_dir, args.order, args.mesh_size, args.timeout)
    print(json.dumps(meta, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
