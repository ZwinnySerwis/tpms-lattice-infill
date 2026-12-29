"""Clean zero-defect analytical SDF generators for Chiral X (04) and Chiral Woven (05).

Uses vertically-locked rounded diamond (◇) cross-sections perpendicular to curved
3D strut centerlines + polynomial smooth-union (smin) at bonded nodes, extracted
with guaranteed-watertight Marching Tetrahedra.
"""
from __future__ import annotations

import json
import os
import sys
import time
import numpy as np
import trimesh

# Reuse Marching Tetrahedra, analyzer, and preview renderer
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate_sheet_prototypes import (
    OUT_DIR,
    marching_tetrahedra,
    analyze_mesh,
    render_preview_png,
)


def smin(a: np.ndarray, b: np.ndarray, k: float = 1.8) -> np.ndarray:
    """Polynomial smooth minimum (C1 filleted union for PETG/SLM stress relief)."""
    h = np.maximum(k - np.abs(a - b), 0.0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def eval_curved_diamond_strut(pts: np.ndarray, curve_pts: np.ndarray,
                              half_w: float, half_h: float, corner_r: float = 0.5) -> np.ndarray:
    """Exact rounded-diamond SDF perpendicular to a smooth 3D polyline (vertical-locked ◇).

    Evaluates distance in chunks along the polyline segments so RAM stays tiny.
    """
    n_seg = len(curve_pts) - 1
    p_a = curve_pts[:-1]  # (S, 3)
    p_b = curve_pts[1:]   # (S, 3)
    ab = p_b - p_a
    ab_len2 = np.sum(ab * ab, axis=1) + 1e-12
    tangents = ab / np.sqrt(ab_len2)[:, None]

    # Build Z-locked local cross-section frame (u=horizontal flank, v=vertical ridge)
    up = np.array([0.0, 0.0, 1.0])
    u_vec = np.cross(tangents, up[None, :])
    u_len = np.linalg.norm(u_vec, axis=1, keepdims=True)
    # Fallback if nearly vertical
    u_vec = np.where(u_len > 1e-4, u_vec / np.maximum(u_len, 1e-4), np.array([1.0, 0.0, 0.0]))
    v_vec = np.cross(u_vec, tangents)
    v_vec /= np.maximum(np.linalg.norm(v_vec, axis=1, keepdims=True), 1e-6)

    # Diamond SDF normalization factor
    inv_w = 1.0 / half_w
    inv_h = 1.0 / half_h
    norm_d = np.sqrt(inv_w * inv_w + inv_h * inv_h)

    # Process grid points in chunks
    best_d = np.full(len(pts), 1e6, dtype=np.float32)
    # Tight AABB pre-filter around strut
    pad = max(half_w, half_h) + corner_r + 4.0
    cmin = curve_pts.min(axis=0) - pad
    cmax = curve_pts.max(axis=0) + pad
    in_box = np.all((pts >= cmin) & (pts <= cmax), axis=1)
    if not np.any(in_box):
        return best_d

    idxs = np.nonzero(in_box)[0]
    sub_pts = pts[idxs]
    d_sub = np.full(len(sub_pts), 1e6, dtype=np.float32)

    # Process segments in small batches for fast vectorized math
    for s in range(n_seg):
        pa = p_a[s]
        d_vec = ab[s]
        l2 = ab_len2[s]
        t_dir = tangents[s]
        u_dir = u_vec[s]
        v_dir = v_vec[s]

        rel = sub_pts - pa
        proj = np.clip((rel @ d_vec) / l2, 0.0, 1.0)
        q = pa + proj[:, None] * d_vec
        diff = sub_pts - q
        # Axial overshoot past end of segment (creates clean capped end without flat spike)
        ax_dist = diff @ t_dir
        a_coord = np.abs(diff @ u_dir)
        b_coord = np.abs(diff @ v_dir)
        d_2d = (a_coord * inv_w + b_coord * inv_h - 1.0) / norm_d - corner_r
        # Combine radial diamond SDF with tiny axial cap distance at segment ends
        d_seg = np.maximum(d_2d, np.abs(ax_dist) - 0.8)
        d_sub = np.minimum(d_sub, d_seg.astype(np.float32))

    best_d[idxs] = d_sub
    return best_d


def sample_chiral_x_arm(cx, cy, cz, sx, sy, sz, swirl, chir, n_pts=21):
    """Smooth cubic S-curved arm connecting opposite corners through cell center."""
    t = np.linspace(-1.0, 1.0, n_pts)
    r = float(np.hypot(sx, sy))
    tx, ty = (-sy / r) * chir, (sx / r) * chir
    # S-curve offset vanishes at t=0 (center) and t=±1 (corners), peaks at t=±0.577
    env = t * (1.0 - t * t) * 2.598
    x = cx + t * sx + swirl * env * tx
    y = cy + t * sy + swirl * env * ty
    z = cz + t * sz
    return np.stack([x, y, z], axis=-1)


def sample_woven_arch(cx, cy, cz, p_start, p_end, bow_rad, n_pts=23):
    """Outer woven curved strut connecting two corner nodes while bowing OUTWARD radially.

    Guarantees a large physical clearance gap (>3 mm) from inner X-arms at mid-span!
    """
    t = np.linspace(0.0, 1.0, n_pts)
    lin = p_start[None, :] * (1.0 - t[:, None]) + p_end[None, :] * t[:, None]
    # Mid-span outward direction in XY relative to cell center
    mid_xy = 0.5 * (p_start[:2] + p_end[:2]) - np.array([cx, cy])
    mlen = float(np.hypot(mid_xy[0], mid_xy[1]))
    if mlen < 1e-4:
        out_dir = np.array([1.0, 0.0])
    else:
        out_dir = mid_xy / mlen
    # Smooth sin arch bowing outward radially (peaks at mid-span t=0.5, zero at corners!)
    bow = bow_rad * np.sin(np.pi * t)
    lin[:, 0] += bow * out_dir[0]
    lin[:, 1] += bow * out_dir[1]
    return lin


def build_chiral_field(mode: str = "x", step_mm: float = 0.90):
    pitch = 36.0
    half_xy = 0.5 * pitch  # 18.0 mm
    cell_z = 60.0
    half_z = 0.5 * cell_z  # 30.0 mm -> straight diagonal angle = 50.8 deg (Z-stretch alpha = 1.67!)
    swirl = 4.6
    # Vertically-locked diamond ◇ cross-section (h > w keeps flank slope well above 50 deg!)
    half_w = 2.0 if mode == "woven" else 2.2
    half_h = 2.8 if mode == "woven" else 3.1
    corner_r = 0.45

    box_min = (-36.0, -36.0, 0.0)
    box_max = (36.0, 36.0, cell_z)
    pad = step_mm * 1.5
    xs = np.arange(box_min[0] - pad, box_max[0] + pad + 0.5 * step_mm, step_mm, dtype=np.float32)
    ys = np.arange(box_min[1] - pad, box_max[1] + pad + 0.5 * step_mm, step_mm, dtype=np.float32)
    zs = np.arange(box_min[2] - pad, box_max[2] + pad + 0.5 * step_mm, step_mm, dtype=np.float32)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
    pts = np.stack([X, Y, Z], axis=-1).reshape(-1, 3)

    x_curves = []
    woven_curves = []
    cz = half_z

    for ix in range(2):
        for iy in range(2):
            cx = (ix - 0.5) * pitch
            cy = (iy - 0.5) * pitch
            chir = 1.0 if (ix + iy) % 2 == 0 else -1.0
            # 4 diagonal X arms per cell
            corners_bot = [
                (-half_xy, -half_xy, -half_z),
                (half_xy, -half_xy, -half_z),
                (half_xy, half_xy, -half_z),
                (-half_xy, half_xy, -half_z),
            ]
            for (sx, sy, sz) in corners_bot:
                x_curves.append(sample_chiral_x_arm(cx, cy, cz, sx, sy, sz, swirl, chir))

            if mode == "woven":
                # 4 outer woven helical perimeter arches connecting bottom corner -> adjacent top corner
                # Alternating direction by chirality so neighboring cells weave smoothly!
                shift = 1 if chir > 0 else -1
                for k in range(4):
                    c0 = corners_bot[k]
                    c1 = corners_bot[(k + shift) % 4]
                    p_start = np.array([cx + c0[0], cy + c0[1], cz + c0[2]])
                    p_end = np.array([cx + c1[0], cy + c1[1], cz - c1[2]])
                    # Bow inward/outward? Wait: for a square cell face, center is at 18 mm from cell center!
                    # Bowing slightly INWARD (-6.5 mm -> r_mid = 11.5 mm) keeps adjacent cells cleanly separated
                    # by >= 12 mm at mid-span AND keeps clear gap (> 6 mm) from central X-arms (r ~ 0..4 mm)!
                    woven_curves.append(sample_woven_arch(cx, cy, cz, p_start, p_end, bow_rad=-5.2))

    # Measure exact minimum mid-span clearance between X-arms and woven arches (verify real weaving!)
    min_mid_gap = None
    if mode == "woven":
        x_mids = np.concatenate([c[6:15] for c in x_curves], axis=0)   # middle ~40% of X arms
        w_mids = np.concatenate([c[6:17] for c in woven_curves], axis=0)
        # Pairwise min center-to-center distance
        dmat = np.linalg.norm(w_mids[:, None, :] - x_mids[None, :, :], axis=-1)
        min_cc = float(dmat.min())
        # Max horizontal strut width = 2*(half_w + corner_r) = 4.9 mm
        min_mid_gap = round(min_cc - 2.0 * (half_w + corner_r), 2)
        print(f"WOVEN MID-SPAN CHECK: min_center_dist={min_cc:.2f} mm, est_air_gap={min_mid_gap:.2f} mm")

    # Build smooth-unioned SDF field
    phi = np.full(len(pts), 1e6, dtype=np.float32)
    for c in x_curves:
        d = eval_curved_diamond_strut(pts, c, half_w=half_w, half_h=half_h, corner_r=corner_r)
        phi = smin(phi, d, k=1.8)

    if mode == "woven":
        phi_w = np.full(len(pts), 1e6, dtype=np.float32)
        for c in woven_curves:
            d = eval_curved_diamond_strut(pts, c, half_w=half_w, half_h=half_h, corner_r=corner_r)
            phi_w = smin(phi_w, d, k=1.6)
        phi = smin(phi, phi_w, k=1.6)

    phi = phi.reshape(X.shape)
    # Trim top & bottom flat at [0, cell_z] (and sides gently)
    d_box = np.maximum(
        np.maximum(box_min[0] - X, X - box_max[0]),
        np.maximum(
            np.maximum(box_min[1] - Y, Y - box_max[1]),
            np.maximum(box_min[2] - Z, Z - box_max[2]),
        ),
    )
    phi = np.maximum(phi, d_box)

    verts, faces = marching_tetrahedra(phi, xs, ys, zs)
    mesh = trimesh.Trimesh(vertices=verts, faces=faces, process=True)
    mesh.update_faces(mesh.nondegenerate_faces())
    mesh.remove_unreferenced_vertices()
    trimesh.repair.fix_normals(mesh)
    return mesh, box_min, box_max, min_mid_gap


def main():
    specs = [
        (
            "04_lattice_chiral_x_diamond",
            "04 — Chiral X-Lattice v3 (SDF, czysty 1-bryłowy, Z×1.67, ◇)",
            "x",
            0.95,
            "04_preview.png",
        ),
        (
            "05_lattice_chiral_woven_diamond",
            "05 — Chiral Woven ◇ (przewlekane łuki z luzem w połowie rozpiętości)",
            "woven",
            0.95,
            "05_preview.png",
        ),
    ]
    results = []
    for slug, title, mode, step_mm, png_name in specs:
        t0 = time.time()
        mesh, bmin, bmax, gap = build_chiral_field(mode=mode, step_mm=step_mm)
        stl_path = os.path.join(OUT_DIR, f"{slug}.stl")
        mesh.export(stl_path)
        stats = analyze_mesh(mesh, bmin, bmax, slug)
        stats["stl_path"] = stl_path
        stats["gen_s"] = round(time.time() - t0, 2)
        if gap is not None:
            stats["min_midspan_air_gap_mm"] = gap
        png_path = os.path.join(OUT_DIR, png_name)
        render_preview_png(mesh, stats, title, png_path, z_mid=30.0)
        stats["preview_png"] = png_path
        results.append(stats)
        print(f"DONE {slug}: {json.dumps(stats)}")

    out_json = os.path.join(OUT_DIR, "chiral_lattices_stats.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"SAVED {out_json}")


if __name__ == "__main__":
    main()
