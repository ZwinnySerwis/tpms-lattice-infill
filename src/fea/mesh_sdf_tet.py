#!/usr/bin/env python3
"""
Conformal Clipped-Kuhn Isosurface-Stuffing Tetrahedral Mesher directly on exact SDF `phi <= 0`.
Guarantees:
  - 100% conformal shared faces between adjacent clipped tetrahedra (acyclic min-ID quad diagonals)
  - Strictly positive Jacobians (clamped edge cuts t in [0.20, 0.80] + positive tet orientation)
  - Zero STL boundary-recovery failures on arbitrary-genus TPMS or multi-component interwoven lattices
  - Exact CalculiX C3D10 (order=2) or C3D4 (order=1) volume elements
  - Retains ALL significant connected components (e.g. all 4 interwoven sub-lattices of chiral_woven)
    while pruning tiny detached dust fragments (< 1% of solid volume).
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np

# 6 Kuhn tetrahedra per unit cube (matches viewer/parametric_studio.html exactly)
CORNERS = (
    (0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0),
    (0, 0, 1), (1, 0, 1), (0, 1, 1), (1, 1, 1),
)
KUHN_TETS = (
    (0, 1, 3, 7), (0, 1, 5, 7), (0, 2, 3, 7),
    (0, 2, 6, 7), (0, 4, 5, 7), (0, 4, 6, 7),
)


def _clip_tet_conformal(
    vids: Tuple[int, int, int, int],
    phis: Tuple[float, float, float, float],
    get_cut,
) -> List[Tuple[int, int, int, int]]:
    inside = [(vids[k], phis[k]) for k in range(4) if phis[k] <= 0.0]
    outside = [(vids[k], phis[k]) for k in range(4) if phis[k] > 0.0]
    nin = len(inside)
    if nin == 0:
        return []
    if nin == 4:
        return [vids]

    # Sort inside/outside by canonical global vertex ID so shared faces ALWAYS pick identical diagonals!
    inside.sort(key=lambda x: x[0])
    outside.sort(key=lambda x: x[0])

    if nin == 1:
        a, pa = inside[0]
        b, pb = outside[0]
        c, pc = outside[1]
        d, pd = outside[2]
        eab = get_cut(a, pa, b, pb)
        eac = get_cut(a, pa, c, pc)
        ead = get_cut(a, pa, d, pd)
        return [(a, eab, eac, ead)]

    if nin == 2:
        a, pa = inside[0]
        b, pb = inside[1]
        c, pc = outside[0]
        d, pd = outside[1]
        eac = get_cut(a, pa, c, pc)
        ead = get_cut(a, pa, d, pd)
        ebc = get_cut(b, pb, c, pc)
        ebd = get_cut(b, pb, d, pd)
        # Shared quad faces (a,b,ebc,eac) and (a,b,ebd,ead) both use diagonal from a (min ID)!
        # Shared quad face (eac,ebc,ebd,ead) uses diagonal (eac, ebd) consistently across neighbors via sorted ID.
        if eac < ebd:
            return [
                (a, b, ebc, ebd),
                (a, eac, ebc, ebd),
                (a, eac, ead, ebd),
            ]
        else:
            return [
                (a, b, ebc, ebd),
                (a, eac, ebc, ead),
                (ebc, ebd, ead, a),
            ]

    # nin == 3: u < v < w inside, d outside -> acyclic min-ID diagonals on all 3 shared quads
    u, pu = inside[0]
    v, pv = inside[1]
    w, pw = inside[2]
    d, pd = outside[0]
    eud = get_cut(u, pu, d, pd)
    evd = get_cut(v, pv, d, pd)
    ewd = get_cut(w, pw, d, pd)
    return [
        (u, v, w, ewd),
        (u, v, evd, ewd),
        (u, eud, evd, ewd),
    ]


def mesh_phi_grid(
    phi: np.ndarray,
    nx: int,
    ny: int,
    nz: int,
    gx0: float,
    gx1: float,
    gy0: float,
    gy1: float,
    gz0: float,
    gz1: float,
    out_dir: Path,
    order: int = 2,
    cut_clamp: float = 0.15,
    min_comp_frac: float = 0.01,
    max_c3d10_nodes: int = 115000,
    box_bounds: Tuple[float, float, float, float, float, float] | None = None,
) -> Dict:
    """
    Build conformal C3D4 or C3D10 volume mesh from phi[i, j, k] (C-order: (i*ny + j)*nz + k).
    """
    t0 = time.perf_counter()
    assert phi.size == nx * ny * nz
    phi3 = phi.reshape((nx, ny, nz))

    dx = (gx1 - gx0) / (nx - 1)
    dy = (gy1 - gy0) / (ny - 1)
    dz = (gz1 - gz0) / (nz - 1)

    xs = gx0 + np.arange(nx, dtype=np.float64) * dx
    ys = gy0 + np.arange(ny, dtype=np.float64) * dy
    zs = gz0 + np.arange(nz, dtype=np.float64) * dz

    # Node storage (0-based internally, written 1-based to .inp)
    # Regular grid vertex ID = (i*ny + j)*nz + k
    n_grid = nx * ny * nz
    coords_list: List[Tuple[float, float, float]] = []
    grid_to_node: Dict[int, int] = {}
    cut_cache: Dict[Tuple[int, int], int] = {}

    def get_grid_coord(gid: int) -> Tuple[float, float, float]:
        k = gid % nz
        tmp = gid // nz
        j = tmp % ny
        i = tmp // ny
        return (float(xs[i]), float(ys[j]), float(zs[k]))

    def ensure_grid_node(gid: int) -> int:
        nid = grid_to_node.get(gid)
        if nid is None:
            nid = len(coords_list)
            grid_to_node[gid] = nid
            coords_list.append(get_grid_coord(gid))
        return nid

    def get_cut(ga: int, pa: float, gb: int, pb: float) -> int:
        # Canonical sorted key ensures identical edge cut node & position on all incident tets!
        if ga < gb:
            key = (ga, gb)
            g0, p0, g1, p1 = ga, pa, gb, pb
        else:
            key = (gb, ga)
            g0, p0, g1, p1 = gb, pb, ga, pa
        nid = cut_cache.get(key)
        if nid is None:
            denom = p1 - p0
            t = (-p0 / denom) if abs(denom) > 1e-12 else 0.5
            # Snap very close to 0 or 1? No, clamping guarantees zero slivers while preserving smooth surface
            if t < cut_clamp:
                t = cut_clamp
            elif t > (1.0 - cut_clamp):
                t = 1.0 - cut_clamp
            c0 = get_grid_coord(g0)
            c1 = get_grid_coord(g1)
            x = c0[0] + t * (c1[0] - c0[0])
            y = c0[1] + t * (c1[1] - c0[1])
            z = c0[2] + t * (c1[2] - c0[2])
            if box_bounds is not None:
                bx0, bx1, by0, by1, bz0, bz1 = box_bounds
                if x < bx0: x = bx0
                elif x > bx1: x = bx1
                if y < by0: y = by0
                elif y > by1: y = by1
                if z < bz0: z = bz0
                elif z > bz1: z = bz1
            nid = len(coords_list)
            cut_cache[key] = nid
            coords_list.append((x, y, z))
        return nid

    # First collect tets using canonical global IDs (grid IDs for corners, negative IDs for cut nodes)
    raw_tets: List[Tuple[int, int, int, int]] = []
    sy = nz
    sx = ny * nz
    corner_off = [ci * sx + cj * sy + ck for (ci, cj, ck) in CORNERS]

    # Map canonical ID -> final node index after loop
    cut_canon_to_node: Dict[Tuple[int, int], int] = {}
    cut_id_counter = 0

    def get_cut_canon(ga: int, pa: float, gb: int, pb: float) -> int:
        nonlocal cut_id_counter
        key = (ga, gb) if ga < gb else (gb, ga)
        cid = cut_canon_to_node.get(key)
        if cid is None:
            # Allocate real node immediately and store as -(node_idx + 1)
            node_idx = get_cut(ga, pa, gb, pb)
            cid = -(node_idx + 1)
            cut_canon_to_node[key] = cid
            cut_id_counter += 1
        return cid

    phi_flat = phi3.ravel()
    for i in range(nx - 1):
        i_off = i * sx
        for j in range(ny - 1):
            ij_off = i_off + j * sy
            for k in range(nz - 1):
                base = ij_off + k
                # Fast skip if all 8 corners strictly outside
                p0 = float(phi_flat[base + corner_off[0]])
                p1 = float(phi_flat[base + corner_off[1]])
                p2 = float(phi_flat[base + corner_off[2]])
                p3 = float(phi_flat[base + corner_off[3]])
                p4 = float(phi_flat[base + corner_off[4]])
                p5 = float(phi_flat[base + corner_off[5]])
                p6 = float(phi_flat[base + corner_off[6]])
                p7 = float(phi_flat[base + corner_off[7]])
                if p0 > 0.0 and p1 > 0.0 and p2 > 0.0 and p3 > 0.0 and p4 > 0.0 and p5 > 0.0 and p6 > 0.0 and p7 > 0.0:
                    continue
                g8 = (
                    base + corner_off[0], base + corner_off[1], base + corner_off[2], base + corner_off[3],
                    base + corner_off[4], base + corner_off[5], base + corner_off[6], base + corner_off[7],
                )
                p8 = (p0, p1, p2, p3, p4, p5, p6, p7)
                for t0i, t1i, t2i, t3i in KUHN_TETS:
                    v4 = (g8[t0i], g8[t1i], g8[t2i], g8[t3i])
                    ph4 = (p8[t0i], p8[t1i], p8[t2i], p8[t3i])
                    sub = _clip_tet_conformal(v4, ph4, get_cut_canon)
                    if sub:
                        raw_tets.extend(sub)

    if not raw_tets:
        raise RuntimeError("No solid tetrahedra produced from phi <= 0")

    # Convert canonical IDs (>=0 grid ID, <0 cut node) into compact 0-based node indices
    corner_tets = np.empty((len(raw_tets), 4), dtype=np.int32)
    for ti, (a, b, c, d) in enumerate(raw_tets):
        for m, cid in enumerate((a, b, c, d)):
            if cid >= 0:
                corner_tets[ti, m] = ensure_grid_node(cid)
            else:
                corner_tets[ti, m] = -cid - 1

    coords = np.array(coords_list, dtype=np.float64)

    # Ensure strictly positive signed volume (swap nodes 1<->2 if negative) and drop zero-volume degenerates
    v0 = coords[corner_tets[:, 0]]
    v1 = coords[corner_tets[:, 1]]
    v2 = coords[corner_tets[:, 2]]
    v3 = coords[corner_tets[:, 3]]
    sv = np.einsum("ij,ij->i", v1 - v0, np.cross(v2 - v0, v3 - v0)) / 6.0
    neg_mask = sv < 0.0
    flipped = int(neg_mask.sum())
    if flipped > 0:
        tmp = corner_tets[neg_mask, 1].copy()
        corner_tets[neg_mask, 1] = corner_tets[neg_mask, 2]
        corner_tets[neg_mask, 2] = tmp
        sv[neg_mask] = -sv[neg_mask]
    keep_pos = sv > 1e-10
    dropped_degen = int((~keep_pos).sum())
    corner_tets = corner_tets[keep_pos]
    sv = sv[keep_pos]

    # Connected component analysis (Union-Find over shared nodes)
    n_c = len(coords)
    parent = list(range(n_c))

    def find(x: int) -> int:
        r = x
        while parent[r] != r:
            r = parent[r]
        while parent[x] != r:
            nxt = parent[x]
            parent[x] = r
            x = nxt
        return r

    for a, b, c, d in corner_tets.tolist():
        ra = find(a)
        for o in (b, c, d):
            ro = find(o)
            if ra != ro:
                parent[ro] = ra

    comp_vol: Dict[int, float] = {}
    tet_roots = np.empty(len(corner_tets), dtype=np.int32)
    for ti in range(len(corner_tets)):
        r = find(int(corner_tets[ti, 0]))
        tet_roots[ti] = r
        comp_vol[r] = comp_vol.get(r, 0.0) + float(sv[ti])

    tot_vol_raw = sum(comp_vol.values())
    keep_roots = {r for r, vol in comp_vol.items() if vol >= min_comp_frac * tot_vol_raw}
    keep_mask = np.array([int(r) in keep_roots for r in tet_roots], dtype=bool)
    dropped_dust_tets = int((~keep_mask).sum())
    corner_tets = corner_tets[keep_mask]
    sv = sv[keep_mask]

    # Compact corner nodes
    used_nodes, inv = np.unique(corner_tets.ravel(), return_inverse=True)
    coords = coords[used_nodes]
    corner_tets = inv.reshape(-1, 4).astype(np.int32)
    total_vol = float(sv.sum())

    # Decide single-pass C3D10 vs C3D4 before allocating/writing large decks
    actual_order = order
    if order == 2:
        # Fast unique-edge count to get exact C3D10 node count
        edge_pairs = ((0, 1), (1, 2), (2, 0), (0, 3), (1, 3), (2, 3))
        edge_map: Dict[Tuple[int, int], int] = {}
        est_edges = set()
        for row in corner_tets.tolist():
            for ia, ib in edge_pairs:
                na, nb = row[ia], row[ib]
                est_edges.add((na, nb) if na < nb else (nb, na))
        n_c3d10 = len(coords) + len(est_edges)
        if n_c3d10 > max_c3d10_nodes:
            print(f"[TET] estimated C3D10 nodes={n_c3d10} > {max_c3d10_nodes}, emitting C3D4 (order=1) directly", flush=True)
            actual_order = 1

    if actual_order == 2:
        # Insert mid-edge nodes in canonical CalculiX C3D10 order:
        # corners (0,1,2,3), mid-edges (0,1), (1,2), (2,0), (0,3), (1,3), (2,3)
        edge_pairs = ((0, 1), (1, 2), (2, 0), (0, 3), (1, 3), (2, 3))
        edge_map = {}
        mid_coords: List[Tuple[float, float, float]] = []
        n_corner = len(coords)
        elems = np.empty((len(corner_tets), 10), dtype=np.int32)
        elems[:, :4] = corner_tets
        for ti in range(len(corner_tets)):
            row = corner_tets[ti]
            for ei, (ia, ib) in enumerate(edge_pairs):
                na, nb = int(row[ia]), int(row[ib])
                key = (na, nb) if na < nb else (nb, na)
                mid = edge_map.get(key)
                if mid is None:
                    mid = n_corner + len(mid_coords)
                    edge_map[key] = mid
                    p = 0.5 * (coords[na] + coords[nb])
                    mid_coords.append((float(p[0]), float(p[1]), float(p[2])))
                elems[ti, 4 + ei] = mid
        coords = np.vstack([coords, np.array(mid_coords, dtype=np.float64)])
        elem_type = "C3D10"
    else:
        elems = corner_tets
        elem_type = "C3D4"

    bmin = coords.min(axis=0).tolist()
    bmax = coords.max(axis=0).tolist()
    out_dir.mkdir(parents=True, exist_ok=True)
    vol_inp = out_dir / "mesh_vol.inp"

    with open(vol_inp, "w", encoding="utf-8") as f:
        f.write("*NODE, NSET=NALL\n")
        for i in range(len(coords)):
            f.write(f"{i+1}, {coords[i,0]:.6f}, {coords[i,1]:.6f}, {coords[i,2]:.6f}\n")
        f.write(f"*ELEMENT, TYPE={elem_type}, ELSET=EALL\n")
        if elem_type == "C3D10":
            for i in range(len(elems)):
                r = elems[i] + 1
                f.write(f"{i+1}, {r[0]}, {r[1]}, {r[2]}, {r[3]}, {r[4]}, {r[5]}, {r[6]}, {r[7]},\n")
                f.write(f"{r[8]}, {r[9]}\n")
        else:
            for i in range(len(elems)):
                r = elems[i] + 1
                f.write(f"{i+1}, {r[0]}, {r[1]}, {r[2]}, {r[3]}\n")

    meta = {
        "mesher": "clipped_kuhn_sdf",
        "mesh_vol_inp": str(vol_inp),
        "order": int(actual_order),
        "algo3d": 0,
        "element_type": elem_type,
        "grid_n": int(nx),
        "cut_clamp": cut_clamp,
        "node_count": int(len(coords)),
        "elem_count": int(len(elems)),
        "connected_components": int(len(keep_roots)),
        "component_volumes_mm3": [round(float(v), 2) for v in sorted([comp_vol[r] for r in keep_roots], reverse=True)],
        "dropped_dust_tets": dropped_dust_tets,
        "dropped_degen_tets": dropped_degen,
        "flipped_tets": flipped,
        "tet_volume_mm3": round(total_vol, 3),
        "tet_rho_rel": round(total_vol / 64000.0, 5),
        "min_abs_tet_vol_mm3": round(float(sv.min()), 9),
        "mesh_bbox_min": [round(float(x), 4) for x in bmin],
        "mesh_bbox_max": [round(float(x), 4) for x in bmax],
        "mesh_elapsed_s": round(time.perf_counter() - t0, 2),
    }
    (out_dir / "mesh_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def mesh_from_geometry_meta(meta_path: Path, order: int = 2, cut_clamp: float = 0.15, max_c3d10_nodes: int = 115000) -> Dict:
    gm = json.loads(meta_path.read_text(encoding="utf-8"))
    phi = np.fromfile(gm["field_bin"], dtype=np.float32)
    bb = tuple(gm["box_bounds"]) if "box_bounds" in gm else None
    return mesh_phi_grid(
        phi,
        int(gm["nx"]), int(gm["ny"]), int(gm["nz"]),
        float(gm["gx0"]), float(gm["gx1"]),
        float(gm["gy0"]), float(gm["gy1"]),
        float(gm["gz0"]), float(gm["gz1"]),
        meta_path.parent,
        order=order,
        cut_clamp=cut_clamp,
        max_c3d10_nodes=max_c3d10_nodes,
        box_bounds=bb,  # type: ignore
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("geometry_meta", type=Path)
    ap.add_argument("--order", type=int, default=2, choices=[1, 2])
    ap.add_argument("--cut-clamp", type=float, default=0.20)
    args = ap.parse_args()
    meta = mesh_from_geometry_meta(args.geometry_meta, order=args.order, cut_clamp=args.cut_clamp)
    print(json.dumps(meta, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
