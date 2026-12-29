import json
import numpy as np
from build123d import *

STEP_PATH = r"C:\Users\Kleszcz\.gemini\antigravity\scratch\tpms-lattice-infill\input\tpms_Woven.step"

try:
    part = gemcad_load_step_cached(STEP_PATH)
except NameError:
    part = import_step(STEP_PATH)

bb = part.bounding_box()
bmin = np.array([bb.min.X, bb.min.Y, bb.min.Z], dtype=np.float64)
bmax = np.array([bb.max.X, bb.max.Y, bb.max.Z], dtype=np.float64)
dims = bmax - bmin
bbox_vol = float(dims[0] * dims[1] * dims[2])

solids = part.solids()
shells = part.shells()
faces = part.faces()
edges = part.edges()

geom_types = {}
for f in faces:
    gt = str(f.geom_type).split(".")[-1]
    geom_types[gt] = geom_types.get(gt, 0) + 1

vol = float(part.volume)
area_brep = float(part.area)

verts, tris = part.tessellate(0.15)
pts = np.array([[v.X, v.Y, v.Z] for v in verts], dtype=np.float64)
fidx = np.array(tris, dtype=np.int64)
v0, v1, v2 = pts[fidx[:, 0]], pts[fidx[:, 1]], pts[fidx[:, 2]]
cross = np.cross(v1 - v0, v2 - v0)
area2 = np.linalg.norm(cross, axis=1)
valid = area2 > 1e-12
areas = 0.5 * area2[valid]
normals = cross[valid] / area2[valid, None]
centroids = (v0[valid] + v1[valid] + v2[valid]) / 3.0

tol = 0.05
is_cap = np.zeros(len(areas), dtype=bool)
for ax in range(3):
    on_min = (np.abs(centroids[:, ax] - bmin[ax]) < tol) & (np.abs(normals[:, ax]) > 0.99)
    on_max = (np.abs(centroids[:, ax] - bmax[ax]) < tol) & (np.abs(normals[:, ax]) > 0.99)
    is_cap |= (on_min | on_max)

intr = ~is_cap
intr_areas = areas[intr]
intr_normals = normals[intr]
intr_total = float(intr_areas.sum())
cap_total = float(areas[is_cap].sum())

def weighted_percentile(values, weights, q):
    if len(values) == 0 or weights.sum() <= 0:
        return None
    order = np.argsort(values)
    v = values[order]
    w = weights[order]
    cdf = np.cumsum(w) / w.sum()
    return float(np.interp(q / 100.0, cdf, v))

def analyze_up_axis(ax_idx):
    n_up = intr_normals[:, ax_idx]
    beta = np.degrees(np.arccos(np.clip(np.abs(n_up), 0.0, 1.0)))
    bins = [(0, 30), (30, 45), (45, 60), (60, 75), (75, 90)]
    bin_stats = {}
    for lo, hi in bins:
        if hi == 90:
            m = (beta >= lo) & (beta <= hi)
        else:
            m = (beta >= lo) & (beta < hi)
        a = float(intr_areas[m].sum())
        bin_stats[f"{lo}-{hi}deg"] = {"area_mm2": round(a, 1), "pct": round(100.0 * a / intr_total, 2) if intr_total else 0.0}
    m85 = beta >= 85.0
    a85 = float(intr_areas[m85].sum())
    down = n_up < -0.01
    down_a = intr_areas[down]
    down_b = beta[down]
    down_total = float(down_a.sum())
    d_lt45 = float(down_a[down_b < 45.0].sum())
    d_lt30 = float(down_a[down_b < 30.0].sum())
    d_ge75 = float(down_a[down_b >= 75.0].sum())
    return {
        "all_interior_bins": bin_stats,
        "vertical_85_90_mm2": round(a85, 1),
        "vertical_85_90_pct": round(100.0 * a85 / intr_total, 2) if intr_total else 0.0,
        "downward_total_mm2": round(down_total, 1),
        "downward_lt45_mm2": round(d_lt45, 1),
        "downward_lt45_pct_of_downward": round(100.0 * d_lt45 / down_total, 2) if down_total else 0.0,
        "downward_lt45_pct_of_interior": round(100.0 * d_lt45 / intr_total, 2) if intr_total else 0.0,
        "downward_lt30_mm2": round(d_lt30, 1),
        "downward_lt30_pct_of_downward": round(100.0 * d_lt30 / down_total, 2) if down_total else 0.0,
        "downward_75_90_pct_of_downward": round(100.0 * d_ge75 / down_total, 2) if down_total else 0.0,
        "downward_angle_p1_p5_p50_deg": [
            round(weighted_percentile(down_b, down_a, 1), 1) if down_total else None,
            round(weighted_percentile(down_b, down_a, 5), 1) if down_total else None,
            round(weighted_percentile(down_b, down_a, 50), 1) if down_total else None,
        ],
    }

report = {
    "file": "tpms_Woven.step",
    "bbox_min": [round(float(x), 3) for x in bmin],
    "bbox_max": [round(float(x), 3) for x in bmax],
    "dims_mm": [round(float(x), 3) for x in dims],
    "num_solids": len(solids),
    "num_shells": len(shells),
    "num_faces": len(faces),
    "num_edges": len(edges),
    "face_geom_types": geom_types,
    "volume_mm3": round(vol, 2),
    "bbox_volume_mm3": round(bbox_vol, 2),
    "relative_density_pct": round(100.0 * vol / bbox_vol, 2) if bbox_vol else 0.0,
    "surface_area_brep_mm2": round(area_brep, 2),
    "surface_area_mesh_total_mm2": round(float(areas.sum()), 2),
    "surface_area_interior_mm2": round(intr_total, 2),
    "surface_area_bbox_caps_mm2": round(cap_total, 2),
    "surface_to_volume_ratio_1_mm": round(intr_total / vol, 3) if vol else 0.0,
    "d_eff_strut_4V_A_mm": round(4.0 * vol / intr_total, 3) if intr_total else 0.0,
    "t_eff_sheet_2V_A_mm": round(2.0 * vol / intr_total, 3) if intr_total else 0.0,
    "mesh_num_tris": int(len(areas)),
    "mesh_num_interior_tris": int(intr.sum()),
    "up_Z_analysis": analyze_up_axis(2),
    "up_Y_analysis": analyze_up_axis(1),
}

print("ANALYSIS_JSON=" + json.dumps(report))
result = part
