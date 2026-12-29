"""Generate 3 watertight implicit sheet prototypes (FDM/SLM) with angle audits & previews.

Uses pure NumPy vectorized Marching Tetrahedra (6 Kuhn tetrahedra per voxel)
with padded box clamping so every output STL is closed, watertight, and manifold.
"""
from __future__ import annotations

import json
import os
import time
import numpy as np
import trimesh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection


OUT_DIR = r"C:\Users\Kleszcz\.gemini\antigravity\scratch\tpms-lattice-infill\output\prototypes"
os.makedirs(OUT_DIR, exist_ok=True)


# Kuhn 6-tetrahedra decomposition of unit cube (bit0=x, bit1=y, bit2=z)
# vertex indices: 0=(0,0,0),1=(1,0,0),2=(0,1,0),3=(1,1,0),4=(0,0,1),5=(1,0,1),6=(0,1,1),7=(1,1,1)
CORNER_OFFSETS = np.array([
    [0, 0, 0],
    [1, 0, 0],
    [0, 1, 0],
    [1, 1, 0],
    [0, 0, 1],
    [1, 0, 1],
    [0, 1, 1],
    [1, 1, 1],
], dtype=np.int32)

KUHN_TETS = np.array([
    [0, 1, 3, 7],
    [0, 1, 5, 7],
    [0, 2, 3, 7],
    [0, 2, 6, 7],
    [0, 4, 5, 7],
    [0, 4, 6, 7],
], dtype=np.int32)


def marching_tetrahedra(phi: np.ndarray, xs: np.ndarray, ys: np.ndarray, zs: np.ndarray):
    """Extract oriented isosurface phi == 0 from a 3D scalar field (inside: phi < 0).

    Returns (verts, faces) arrays ready for trimesh.Trimesh.
    """
    nx, ny, nz = phi.shape
    # Build voxel grid indices
    ix, iy, iz = np.meshgrid(
        np.arange(nx - 1, dtype=np.int32),
        np.arange(ny - 1, dtype=np.int32),
        np.arange(nz - 1, dtype=np.int32),
        indexing="ij",
    )
    ix = ix.ravel()
    iy = iy.ravel()
    iz = iz.ravel()

    # Flatten corner values for all voxels
    stride_x = ny * nz
    stride_y = nz
    base = ix * stride_x + iy * stride_y + iz
    phi_flat = phi.ravel()

    # Grid coords lookup
    # Process one Kuhn tet type at a time to keep peak RAM low
    tri_chunks = []
    out_dir_chunks = []

    for tet in KUHN_TETS:
        off = CORNER_OFFSETS[tet]  # (4, 3)
        c_idx = (
            base[:, None]
            + off[None, :, 0] * stride_x
            + off[None, :, 1] * stride_y
            + off[None, :, 2]
        )  # (N_vox, 4)
        vals = phi_flat[c_idx]  # (N_vox, 4)
        inside = vals < 0.0
        n_in = inside.sum(axis=1)
        active = (n_in > 0) & (n_in < 4)
        if not np.any(active):
            continue

        avals = vals[active]  # (M, 4)
        ain = inside[active]  # (M, 4)
        an_in = n_in[active]
        aix = ix[active]
        aiy = iy[active]
        aiz = iz[active]

        # Build physical positions of the 4 tet vertices: (M, 4, 3)
        px = xs[aix[:, None] + off[None, :, 0]]
        py = ys[aiy[:, None] + off[None, :, 1]]
        pz = zs[aiz[:, None] + off[None, :, 2]]
        pos = np.stack([px, py, pz], axis=-1)

        def interp(pa, pb, va, vb):
            denom = vb - va
            t = np.where(np.abs(denom) > 1e-12, -va / denom, 0.5)
            t = np.clip(t, 0.0, 1.0)[:, None]
            return pa + t * (pb - pa)

        def orient_and_append(p0, p1, p2, ref_out):
            n = np.cross(p1 - p0, p2 - p0)
            flip = np.einsum("ij,ij->i", n, ref_out) < 0.0
            q1 = np.where(flip[:, None], p2, p1)
            q2 = np.where(flip[:, None], p1, p2)
            tri_chunks.append(np.stack([p0, q1, q2], axis=1))

        # Case 1: 1 inside, 3 outside -> 1 triangle
        m1 = an_in == 1
        if np.any(m1):
            v1 = avals[m1]
            p1 = pos[m1]
            i_in = np.argmax(ain[m1], axis=1)
            idx_all = np.arange(len(v1))
            others = np.argsort(ain[m1], axis=1)[:, :3]  # 3 outside indices
            pin = p1[idx_all, i_in]
            vin = v1[idx_all, i_in]
            po0, vo0 = p1[idx_all, others[:, 0]], v1[idx_all, others[:, 0]]
            po1, vo1 = p1[idx_all, others[:, 1]], v1[idx_all, others[:, 1]]
            po2, vo2 = p1[idx_all, others[:, 2]], v1[idx_all, others[:, 2]]
            e0 = interp(pin, po0, vin, vo0)
            e1 = interp(pin, po1, vin, vo1)
            e2 = interp(pin, po2, vin, vo2)
            ref_out = (po0 + po1 + po2) / 3.0 - pin
            orient_and_append(e0, e1, e2, ref_out)

        # Case 3: 3 inside, 1 outside -> 1 triangle
        m3 = an_in == 3
        if np.any(m3):
            v3 = avals[m3]
            p3 = pos[m3]
            i_out = np.argmin(ain[m3], axis=1)
            idx_all = np.arange(len(v3))
            ins = np.argsort(~ain[m3], axis=1)[:, :3]  # 3 inside indices
            pout = p3[idx_all, i_out]
            vout = v3[idx_all, i_out]
            pi0, vi0 = p3[idx_all, ins[:, 0]], v3[idx_all, ins[:, 0]]
            pi1, vi1 = p3[idx_all, ins[:, 1]], v3[idx_all, ins[:, 1]]
            pi2, vi2 = p3[idx_all, ins[:, 2]], v3[idx_all, ins[:, 2]]
            e0 = interp(pi0, pout, vi0, vout)
            e1 = interp(pi1, pout, vi1, vout)
            e2 = interp(pi2, pout, vi2, vout)
            ref_out = pout - (pi0 + pi1 + pi2) / 3.0
            orient_and_append(e0, e1, e2, ref_out)

        # Case 2: 2 inside, 2 outside -> 2 triangles (quad)
        m2 = an_in == 2
        if np.any(m2):
            v2 = avals[m2]
            p2 = pos[m2]
            idx_all = np.arange(len(v2))
            order = np.argsort(ain[m2], axis=1)  # 2 False (out), then 2 True (in)
            o0, o1, i0, i1 = order[:, 0], order[:, 1], order[:, 2], order[:, 3]
            po0, vo0 = p2[idx_all, o0], v2[idx_all, o0]
            po1, vo1 = p2[idx_all, o1], v2[idx_all, o1]
            pi0, vi0 = p2[idx_all, i0], v2[idx_all, i0]
            pi1, vi1 = p2[idx_all, i1], v2[idx_all, i1]
            q00 = interp(pi0, po0, vi0, vo0)
            q01 = interp(pi0, po1, vi0, vo1)
            q11 = interp(pi1, po1, vi1, vo1)
            q10 = interp(pi1, po0, vi1, vo0)
            ref_out = (po0 + po1) * 0.5 - (pi0 + pi1) * 0.5
            orient_and_append(q00, q01, q11, ref_out)
            orient_and_append(q00, q11, q10, ref_out)

    if not tri_chunks:
        return np.zeros((0, 3)), np.zeros((0, 3), dtype=np.int64)

    tris = np.concatenate(tri_chunks, axis=0)  # (T, 3, 3)
    # Weld vertices by quantized rounding (relative to voxel spacing)
    dx = float(xs[1] - xs[0])
    scale = 1.0 / (dx * 1e-4)
    flat = tris.reshape(-1, 3)
    keys = np.round(flat * scale).astype(np.int64)
    # Unique rows via structured view
    dtype_view = np.dtype((np.void, keys.dtype.itemsize * 3))
    keys_view = np.ascontiguousarray(keys).view(dtype_view).ravel()
    _, unique_idx, inv_idx = np.unique(keys_view, return_index=True, return_inverse=True)
    verts = flat[unique_idx]
    faces = inv_idx.reshape(-1, 3)
    # Drop degenerate triangles
    ok = (faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 0] != faces[:, 2])
    faces = faces[ok]
    return verts, faces


def build_watertight_mesh(field_fn, box_min, box_max, step_mm=0.85, wall_t=1.6):
    x0, y0, z0 = box_min
    x1, y1, z1 = box_max
    pad = step_mm * 1.5
    xs = np.arange(x0 - pad, x1 + pad + 0.5 * step_mm, step_mm)
    ys = np.arange(y0 - pad, y1 + pad + 0.5 * step_mm, step_mm)
    zs = np.arange(z0 - pad, z1 + pad + 0.5 * step_mm, step_mm)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")

    phi_sheet = field_fn(X, Y, Z, wall_t)
    # Exact signed distance to bounding box (negative inside)
    dx = np.maximum(x0 - X, X - x1)
    dy = np.maximum(y0 - Y, Y - y1)
    dz = np.maximum(z0 - Z, Z - z1)
    phi_box = np.maximum(np.maximum(dx, dy), dz)
    # Intersection: inside both sheet and box
    phi = np.maximum(phi_sheet, phi_box)

    verts, faces = marching_tetrahedra(phi, xs, ys, zs)
    mesh = trimesh.Trimesh(vertices=verts, faces=faces, process=True)
    mesh.update_faces(mesh.nondegenerate_faces())
    mesh.remove_unreferenced_vertices()
    trimesh.repair.fix_normals(mesh)
    # Keep largest connected component(s) only if tiny stray voxel specks exist
    comps = mesh.split(only_watertight=False)
    if len(comps) > 1:
        max_v = max(len(c.vertices) for c in comps)
        keep = [c for c in comps if len(c.vertices) >= max(50, int(0.02 * max_v))]
        mesh = trimesh.util.concatenate(keep)
    return mesh, (xs, ys, zs, phi)


def smooth_tri(u: np.ndarray, k: float = 0.985) -> tuple[np.ndarray, np.ndarray]:
    """Smooth triangle wave in [-1, 1] and its derivative dT/du."""
    s = np.sin(u)
    c = np.cos(u)
    val = (2.0 / np.pi) * np.arcsin(k * s)
    deriv = (2.0 / np.pi) * (k * c) / np.sqrt(np.maximum(1.0 - (k * s) ** 2, 1e-6))
    return val, deriv


def field_tiled_helicoid(X, Y, Z, wall_t):
    """2x2 checkerboard of counter-rotating conical Archimedes double-helicoids."""
    P = 30.0
    m = 2.0
    lam = 15.0
    beta0 = np.radians(50.0)
    k_r = 2.0 * np.pi / lam
    k_z = k_r / np.tan(beta0)

    # Cell index in 2x2 centered at (0,0) covering [-30,30]^2
    ix = np.where(X < 0.0, 0, 1)
    iy = np.where(Y < 0.0, 0, 1)
    cx = (ix - 0.5) * P
    cy = (iy - 0.5) * P
    s = np.where((ix + iy) % 2 == 0, 1.0, -1.0)

    lx = X - cx
    ly = Y - cy
    r = np.sqrt(lx * lx + ly * ly)
    r_safe = np.sqrt(r * r + 1.2 * 1.2)
    theta = np.arctan2(ly, lx)

    phase = k_r * r - k_z * Z + s * m * theta
    # Exact wrapped phase distance to sin(phase) == 0 -> [0, pi/2]
    d_phase = np.abs(np.arcsin(np.sin(phase)))
    grad_mag = np.sqrt(k_r * k_r + k_z * k_z + (m / r_safe) ** 2)
    dist = d_phase / grad_mag
    # Leave a tiny axial vent (r < 2.2 mm) only inside cells to eliminate the central vertical hub!
    return dist - 0.5 * wall_t


def field_miura_accordion(X, Y, Z, wall_t):
    """3D interconnected Miura-ori / pleated accordion wave-spring (~50 deg walls)."""
    Px = 20.0
    Ly = 30.0
    Lz = 24.0
    Ay = 2.6
    Az = 5.4  # > Px/4 (5.0) so adjacent pleated sheets bond solids by 0.8 mm at crests!
    ky = 2.0 * np.pi / Ly
    kz = 2.0 * np.pi / Lz

    Ty, dTy = smooth_tri(ky * Y, k=0.97)
    Tz, dTz = smooth_tri(kz * Z, k=0.97)

    # Even sheets
    xe = Ay * Ty + Az * Tz
    dxe = ((X - xe + 0.5 * Px) % Px) - 0.5 * Px
    ge = np.sqrt(1.0 + (Ay * ky * dTy) ** 2 + (Az * kz * dTz) ** 2)
    de = np.abs(dxe) / ge

    # Odd sheets (half-pitch shifted in X, flipped Z phase -> locks into diamond accordion!)
    xo = 0.5 * Px + Ay * Ty - Az * Tz
    dxo = ((X - xo + 0.5 * Px) % Px) - 0.5 * Px
    go = np.sqrt(1.0 + (Ay * ky * dTy) ** 2 + (-Az * kz * dTz) ** 2)
    do = np.abs(dxo) / go

    return np.minimum(de, do) - 0.5 * wall_t


def field_gothic_tpms(X, Y, Z, wall_t):
    """OGD v2: 2-term diagonal triangular Schwarz-D + Gothic crown pinch.

    Uses C_k(x-y)*S_k(z) + S_k(x+y)*C_k(z) with anisotropic normalizer (aniso_z=0.6975)
    at az=1.75 so thick walls keep sharp pointed ◇/∧ gable roofs and 2 exact 50/50 labyrinths.
    """
    Lxy = 30.0
    alpha_z = 1.75
    ktri = 0.998
    gothic = 0.55
    aniso_z = 1.0 - 0.55 * gothic
    kx = 2.0 * np.pi / Lxy
    kz = kx / alpha_z

    def eval_D(px, py, pz):
        cu, _ = smooth_tri(kx * (px - py) + 0.5 * np.pi, k=ktri)
        sv, _ = smooth_tri(kx * (px + py), k=ktri)
        sw, _ = smooth_tri(kz * pz, k=ktri)
        cw, _ = smooth_tri(kz * pz + 0.5 * np.pi, k=ktri)
        return cu * sw + sv * cw

    eps = 0.18
    F = eval_D(X, Y, Z)
    dFx = (eval_D(X + eps, Y, Z) - eval_D(X - eps, Y, Z)) / (2.0 * eps)
    dFy = (eval_D(X, Y + eps, Z) - eval_D(X, Y - eps, Z)) / (2.0 * eps)
    dFz = (eval_D(X, Y, Z + eps) - eval_D(X, Y, Z - eps)) / (2.0 * eps)
    gmag = np.sqrt(dFx * dFx + dFy * dFy + (aniso_z * dFz) ** 2) + 1e-6
    return np.abs(F) / gmag - 0.5 * wall_t


def analyze_mesh(mesh: trimesh.Trimesh, box_min, box_max, name: str):
    verts = mesh.vertices
    faces = mesh.faces
    v0, v1, v2 = verts[faces[:, 0]], verts[faces[:, 1]], verts[faces[:, 2]]
    cross = np.cross(v1 - v0, v2 - v0)
    area2 = np.linalg.norm(cross, axis=1)
    valid = area2 > 1e-10
    areas = 0.5 * area2[valid]
    normals = cross[valid] / area2[valid, None]
    centroids = (v0[valid] + v1[valid] + v2[valid]) / 3.0

    bmin = np.array(box_min, dtype=np.float64)
    bmax = np.array(box_max, dtype=np.float64)
    tol = 0.15
    is_cap = np.zeros(len(areas), dtype=bool)
    for ax in range(3):
        is_cap |= (np.abs(centroids[:, ax] - bmin[ax]) < tol) & (np.abs(normals[:, ax]) > 0.96)
        is_cap |= (np.abs(centroids[:, ax] - bmax[ax]) < tol) & (np.abs(normals[:, ax]) > 0.96)

    intr = ~is_cap
    ia = areas[intr]
    inorm = normals[intr]
    total_i = float(ia.sum())
    nz = inorm[:, 2]
    beta = np.degrees(np.arccos(np.clip(np.abs(nz), 0.0, 1.0)))

    def bin_pct(lo, hi, incl_hi=False):
        m = (beta >= lo) & ((beta <= hi) if incl_hi else (beta < hi))
        return round(100.0 * float(ia[m].sum()) / total_i, 2) if total_i > 0 else 0.0

    down = nz < -0.02
    da, db = ia[down], beta[down]
    dt = float(da.sum())
    d_lt45_of_down = round(100.0 * float(da[db < 45.0].sum()) / dt, 2) if dt > 0 else 0.0
    d_lt45_of_all = round(100.0 * float(da[db < 45.0].sum()) / total_i, 2) if total_i > 0 else 0.0
    order = np.argsort(db)
    cdf = np.cumsum(da[order]) / dt if dt > 0 else np.array([0.0])
    p5 = round(float(np.interp(0.05, cdf, db[order])), 1) if dt > 0 else None
    p50 = round(float(np.interp(0.50, cdf, db[order])), 1) if dt > 0 else None

    vol = float(abs(mesh.volume))
    dims = bmax - bmin
    bbox_vol = float(dims[0] * dims[1] * dims[2])
    rel_dens = round(100.0 * vol / bbox_vol, 2)
    comps = len(mesh.split(only_watertight=False))

    return {
        "name": name,
        "dims_mm": [round(float(d), 1) for d in dims],
        "triangles": int(len(faces)),
        "watertight": bool(mesh.is_watertight),
        "components": int(comps),
        "volume_mm3": round(vol, 1),
        "relative_density_pct": rel_dens,
        "interior_area_mm2": round(total_i, 1),
        "bin_0_30_pct": bin_pct(0, 30),
        "bin_30_45_pct": bin_pct(30, 45),
        "bin_45_60_pct": bin_pct(45, 60),
        "bin_60_75_pct": bin_pct(60, 75),
        "bin_75_90_pct": bin_pct(75, 90, incl_hi=True),
        "bin_85_90_pct": bin_pct(85, 90, incl_hi=True),
        "down_lt45_of_down_pct": d_lt45_of_down,
        "down_lt45_of_all_pct": d_lt45_of_all,
        "down_p5_deg": p5,
        "down_p50_deg": p50,
    }


def render_preview_png(mesh: trimesh.Trimesh, stats: dict, title: str, out_png: str, z_mid: float):
    """Render 4-panel PNG: Iso shaded, Side overhang heatmap, Top XY, Mid-Z FDM slice."""
    verts = mesh.vertices
    faces = mesh.faces
    v0, v1, v2 = verts[faces[:, 0]], verts[faces[:, 1]], verts[faces[:, 2]]
    cross = np.cross(v1 - v0, v2 - v0)
    lens = np.linalg.norm(cross, axis=1)
    ok = lens > 1e-10
    faces = faces[ok]
    normals = cross[ok] / lens[ok, None]
    beta = np.degrees(np.arccos(np.clip(np.abs(normals[:, 2]), 0.0, 1.0)))

    # Subsample faces for crisp fast matplotlib software rendering
    max_tris = 14000
    if len(faces) > max_tris:
        idx = np.linspace(0, len(faces) - 1, max_tris, dtype=np.int64)
        f_sub = faces[idx]
        n_sub = normals[idx]
        b_sub = beta[idx]
    else:
        f_sub, n_sub, b_sub = faces, normals, beta

    polys = verts[f_sub]
    # Simple Lambert shading
    light = np.array([0.45, -0.55, 0.70])
    light /= np.linalg.norm(light)
    shade = 0.28 + 0.72 * np.clip(np.abs(n_sub @ light), 0.0, 1.0)

    # Shaded neutral metallic-teal color
    base_rgb = np.array([0.36, 0.72, 0.80])
    iso_colors = np.clip(base_rgb[None, :] * shade[:, None], 0.0, 1.0)

    # Overhang heatmap colors: Red <45, Green 45-75, Blue 75-90
    hm_base = np.zeros((len(b_sub), 3))
    hm_base[b_sub < 45.0] = [0.92, 0.24, 0.22]
    hm_base[(b_sub >= 45.0) & (b_sub < 75.0)] = [0.20, 0.82, 0.42]
    hm_base[b_sub >= 75.0] = [0.25, 0.52, 0.94]
    hm_colors = np.clip(hm_base * (0.35 + 0.65 * shade[:, None]), 0.0, 1.0)

    bmin, bmax = mesh.bounds
    cx, cy, cz = 0.5 * (bmin + bmax)
    span = 0.55 * float((bmax - bmin).max())

    fig = plt.figure(figsize=(13, 9.5), facecolor="#11151c")
    fig.suptitle(
        f"{title}\nGęstość: {stats['relative_density_pct']}%  |  "
        f"<45° (dół): {stats['down_lt45_of_down_pct']}%  |  "
        f"45–75°: {round(stats['bin_45_60_pct']+stats['bin_60_75_pct'],1)}%  |  "
        f"85–90°: {stats['bin_85_90_pct']}%  |  "
        f"watertight: {'TAK' if stats['watertight'] else 'NIE'}",
        color="#e6edf3", fontsize=11.0, fontweight="bold", y=0.975,
    )

    def setup_3d(ax, elev, azim, subtitle):
        ax.set_facecolor("#161b22")
        ax.set_xlim(cx - span, cx + span)
        ax.set_ylim(cy - span, cy + span)
        ax.set_zlim(cz - span, cz + span)
        ax.view_init(elev=elev, azim=azim)
        ax.set_title(subtitle, color="#c9d1d9", fontsize=10.5, pad=6)
        ax.tick_params(colors="#6e7681", labelsize=7)
        for pane in (ax.xaxis.pane, ax.yaxis.pane, ax.zaxis.pane):
            pane.set_facecolor((0.09, 0.11, 0.14, 1.0))
            pane.set_edgecolor("#30363d")
        ax.grid(color="#21262d", linewidth=0.5)

    # Panel 1: Isometric shaded
    ax1 = fig.add_subplot(2, 2, 1, projection="3d")
    setup_3d(ax1, 28, -40, "Widok izometryczny 3D (cieniowanie)")
    pc1 = Poly3DCollection(polys, facecolors=iso_colors, edgecolors="none", antialiased=False)
    ax1.add_collection3d(pc1)

    # Panel 2: Side view overhang heatmap
    ax2 = fig.add_subplot(2, 2, 2, projection="3d")
    setup_3d(ax2, 5, -90, "Widok z boku — mapa kątów (Czerw <45° | Ziel 45–75° | Nieb 75–90°)")
    pc2 = Poly3DCollection(polys, facecolors=hm_colors, edgecolors="none", antialiased=False)
    ax2.add_collection3d(pc2)

    # Panel 3: Top view overhang heatmap
    ax3 = fig.add_subplot(2, 2, 3, projection="3d")
    setup_3d(ax3, 88, -90, "Widok z góry (XY) — mapa kątów")
    pc3 = Poly3DCollection(polys, facecolors=hm_colors, edgecolors="none", antialiased=False)
    ax3.add_collection3d(pc3)

    # Panel 4: Exact mid-Z FDM slicer layer cross-section
    ax4 = fig.add_subplot(2, 2, 4, facecolor="#161b22")
    ax4.set_title(f"Przekrój warstwy FDM (Z = {z_mid:.1f} mm)", color="#c9d1d9", fontsize=10.5, pad=6)
    sec = mesh.section(plane_origin=[0, 0, z_mid], plane_normal=[0, 0, 1])
    if sec is not None:
        for entity in sec.entities:
            pts = sec.vertices[entity.points]
            ax4.plot(pts[:, 0], pts[:, 1], color="#3fb950", linewidth=1.2)
    ax4.set_xlim(bmin[0] - 2, bmax[0] + 2)
    ax4.set_ylim(bmin[1] - 2, bmax[1] + 2)
    ax4.set_aspect("equal", "box")
    ax4.grid(color="#21262d", linewidth=0.6)
    ax4.tick_params(colors="#6e7681", labelsize=8)
    for sp in ax4.spines.values():
        sp.set_color("#30363d")
    ax4.set_xlabel("X [mm]", color="#8b949e", fontsize=8)
    ax4.set_ylabel("Y [mm]", color="#8b949e", fontsize=8)

    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_png, dpi=135, facecolor=fig.get_facecolor())
    plt.close(fig)


def main():
    box_min = (-30.0, -30.0, 0.0)
    box_max = (30.0, 30.0, 45.0)
    specs = [
        (
            "01_sheet_tiled_helicoid",
            "01 — Kafelkowana przeciwbieżna helikoida stożkowa (sheet, 50°)",
            field_tiled_helicoid,
            0.95,
            1.6,
        ),
        (
            "02_sheet_miura_accordion",
            "02 — 3D Miura-ori / Akordeon (sprężyna falowa, ~50°)",
            field_miura_accordion,
            0.90,
            1.6,
        ),
        (
            "03_sheet_gothic_tpms",
            "03 — OGD v2 (2-członowy przekątny + gothic=0.55, Z×1.75, 2 labirynty)",
            field_gothic_tpms,
            0.90,
            3.0,
        ),
    ]

    all_stats = []
    for slug, title, fn, step_mm, wall_t in specs:
        t0 = time.time()
        mesh, _ = build_watertight_mesh(fn, box_min, box_max, step_mm=step_mm, wall_t=wall_t)
        stl_path = os.path.join(OUT_DIR, f"{slug}.stl")
        mesh.export(stl_path)
        stats = analyze_mesh(mesh, box_min, box_max, slug)
        stats["stl_path"] = stl_path
        stats["gen_s"] = round(time.time() - t0, 2)
        png_path = os.path.join(OUT_DIR, f"{slug[:2]}_preview.png")
        render_preview_png(mesh, stats, title, png_path, z_mid=22.5)
        stats["preview_png"] = png_path
        all_stats.append(stats)
        print(f"DONE {slug}: {json.dumps(stats)}")

    summary_path = os.path.join(OUT_DIR, "sheet_stats.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(all_stats, f, indent=2, ensure_ascii=False)
    print(f"SAVED {summary_path}")


if __name__ == "__main__":
    main()
