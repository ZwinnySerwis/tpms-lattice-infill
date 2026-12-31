#!/usr/bin/env python3
"""
Exact parser for CalculiX ASCII .frd (nodes, elements, DISP, STRESS) and .dat (TOTALS=ONLY reaction forces),
plus exterior boundary triangle extraction from tetrahedral volume meshes (C3D4 / C3D10 corner nodes).
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np


_FLOAT_RE_3 = re.compile(r"[+-]?\d+\.\d+[Ee][+-]\d{3}")
_FLOAT_RE_2 = re.compile(r"[+-]?\d+\.\d+[Ee][+-]\d{2}")


def _detect_exp_digits(line: str) -> int:
    # Windows MinGW ccx outputs 3-digit exponents (e.g. -2.00000E+0014.00000E+001)
    # where adjacent positive numbers have no separator.
    s = line[13:]
    m = re.search(r"[Ee][+-](\d+)", s)
    if m and len(m.group(1)) >= 3:
        # Check if an exponent is 3 digits (followed by end, -, +, or start of next float X.XXXXX)
        if re.search(r"[Ee][+-]\d{3}(?:$|[+-]|\d\.\d)", s):
            return 3
    return 2


def _parse_fixed_floats(line: str, exp_digits: int = 3, start: int = 13, max_count: int = 6) -> List[float]:
    pat = _FLOAT_RE_3 if exp_digits == 3 else _FLOAT_RE_2
    return [float(x) for x in pat.findall(line[start:])[:max_count]]


def parse_frd(frd_path: Path) -> Dict:
    """
    Parse CalculiX ASCII .frd file returning:
      - node_ids: dict[int, int] (1-based CalculiX nid -> 0-based index)
      - nodes: (N, 3) float64
      - disp: (N, 3) float64 (last DISP block)
      - stress: (N, 6) float64 [SXX, SYY, SZZ, SXY, SYZ, SZX] (last STRESS block)
      - vm: (N,) float64 von Mises stress in MPa
    """
    raw_nodes: List[Tuple[int, float, float, float]] = []
    disp_map: Dict[int, Tuple[float, float, float]] = {}
    stress_map: Dict[int, Tuple[float, float, float, float, float, float]] = {}

    exp_digits = 0
    mode = None  # "NODES" | "DISP" | "STRESS"
    with open(frd_path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            if line.startswith("    2C"):
                mode = "NODES"
                continue
            if line.startswith("    3C"):
                mode = None
                continue
            if line.startswith(" -4  DISP"):
                mode = "DISP"
                disp_map = {}
                continue
            if line.startswith(" -4  STRESS"):
                mode = "STRESS"
                stress_map = {}
                continue
            if line.startswith(" -4  "):
                mode = None
                continue
            if line.startswith(" -3"):
                mode = None
                continue
            if not line.startswith(" -1"):
                continue

            if exp_digits == 0:
                exp_digits = _detect_exp_digits(line)
            nid = int(line[3:13].strip())
            if mode == "NODES":
                vals = _parse_fixed_floats(line, exp_digits, 13, 3)
                if len(vals) == 3:
                    raw_nodes.append((nid, vals[0], vals[1], vals[2]))
            elif mode == "DISP":
                vals = _parse_fixed_floats(line, exp_digits, 13, 3)
                if len(vals) == 3:
                    disp_map[nid] = (vals[0], vals[1], vals[2])
            elif mode == "STRESS":
                vals = _parse_fixed_floats(line, exp_digits, 13, 6)
                if len(vals) == 6:
                    stress_map[nid] = tuple(vals)  # type: ignore

    if not raw_nodes:
        raise RuntimeError(f"No nodes parsed from {frd_path}")

    n_nodes = len(raw_nodes)
    nodes = np.empty((n_nodes, 3), dtype=np.float64)
    disp = np.zeros((n_nodes, 3), dtype=np.float64)
    stress = np.zeros((n_nodes, 6), dtype=np.float64)
    nid_to_idx: Dict[int, int] = {}

    for i, (nid, x, y, z) in enumerate(raw_nodes):
        nid_to_idx[nid] = i
        nodes[i] = (x, y, z)
        if nid in disp_map:
            disp[i] = disp_map[nid]
        if nid in stress_map:
            stress[i] = stress_map[nid]

    sxx, syy, szz = stress[:, 0], stress[:, 1], stress[:, 2]
    sxy, syz, szx = stress[:, 3], stress[:, 4], stress[:, 5]
    vm = np.sqrt(
        0.5 * ((sxx - syy) ** 2 + (syy - szz) ** 2 + (szz - sxx) ** 2)
        + 3.0 * (sxy ** 2 + syz ** 2 + szx ** 2)
    )
    return {
        "nid_to_idx": nid_to_idx,
        "nodes": nodes,
        "disp": disp,
        "stress": stress,
        "vm": vm,
    }


def parse_dat_total_forces(dat_path: Path) -> Dict[str, np.ndarray]:
    """
    Parse CalculiX .dat `total force (fx,fy,fz) for set <SETNAME>` blocks.
    Returns dict mapping uppercase set name -> np.array([fx, fy, fz]).
    """
    results: Dict[str, np.ndarray] = {}
    text = dat_path.read_text(encoding="utf-8", errors="ignore")
    pat = re.compile(
        r"total force \(fx,fy,fz\) for set\s+(\S+)\s+and time[^\n]*\n\s*([+-]?\d+\.\d+(?:[Ee][+-]?\d+)?)\s+([+-]?\d+\.\d+(?:[Ee][+-]?\d+)?)\s+([+-]?\d+\.\d+(?:[Ee][+-]?\d+)?)",
        re.IGNORECASE,
    )
    for m in pat.finditer(text):
        name = m.group(1).upper()
        results[name] = np.array([float(m.group(2)), float(m.group(3)), float(m.group(4))], dtype=np.float64)
    return results


def extract_exterior_surface_from_inp(vol_inp: Path, nid_to_idx: Dict[int, int]) -> Tuple[np.ndarray, np.ndarray]:
    """
    Reads C3D4 / C3D10 corner connectivity from clean mesh_vol.inp and extracts outward-oriented
    exterior boundary triangles (faces belonging to exactly 1 tetrahedron).
    Returns:
      - surf_node_indices: (M,) int32 indexing into parse_frd() arrays
      - surf_tris: (F, 3) int32 local triangle indices into surf_node_indices
    """
    tets: List[Tuple[int, int, int, int]] = []
    section = None
    cur_el = ""
    pending: List[int] = []
    pending_need = 0

    with open(vol_inp, "r", encoding="utf-8", errors="ignore") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("**"):
                continue
            if line.startswith("*"):
                upper = line.upper()
                if upper.startswith("*ELEMENT"):
                    section = "ELEMENT"
                    cur_el = ""
                    for part in upper.split(","):
                        if "TYPE=" in part:
                            cur_el = part.split("=", 1)[1].strip()
                    pending_need = 10 if cur_el == "C3D10" else (4 if cur_el == "C3D4" else 0)
                else:
                    section = None
                    pending_need = 0
                pending = []
                continue
            if section == "ELEMENT" and pending_need > 0:
                parts = [int(p.strip()) for p in line.split(",") if p.strip()]
                if not pending:
                    pending = parts[1:]
                else:
                    pending.extend(parts)
                if len(pending) >= pending_need:
                    tets.append((
                        nid_to_idx[pending[0]],
                        nid_to_idx[pending[1]],
                        nid_to_idx[pending[2]],
                        nid_to_idx[pending[3]],
                    ))
                    pending = []

    if not tets:
        raise RuntimeError(f"No tetrahedra read from {vol_inp}")

    # Standard outward faces for tet (0,1,2,3) assuming positive signed volume dot(p1-p0, cross(p2-p0, p3-p0)) > 0:
    # (0,2,1), (0,1,3), (1,2,3), (2,0,3)
    face_map: Dict[Tuple[int, int, int], Tuple[int, int, int] | None] = {}
    for a, b, c, d in tets:
        for tri in ((a, c, b), (a, b, d), (b, c, d), (c, a, d)):
            key = tuple(sorted(tri))
            if key in face_map:
                face_map[key] = None  # interior shared face
            else:
                face_map[key] = tri

    ext_tris = [tri for tri in face_map.values() if tri is not None]
    if not ext_tris:
        raise RuntimeError("No exterior faces found in tetrahedral mesh")

    ext_arr = np.array(ext_tris, dtype=np.int32)
    used_global, inv = np.unique(ext_arr.ravel(), return_inverse=True)
    local_tris = inv.reshape(-1, 3).astype(np.int32)
    return used_global.astype(np.int32), local_tris
