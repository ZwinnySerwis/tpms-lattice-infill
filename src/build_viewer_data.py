"""Pack the 4 generated STL prototypes into an offline zero-CDN viewer_data.js."""
from __future__ import annotations

import base64
import json
import os
import numpy as np
import trimesh

PROTO_DIR = r"C:\Users\Kleszcz\.gemini\antigravity\scratch\tpms-lattice-infill\output\prototypes"
VIEWER_DIR = r"C:\Users\Kleszcz\.gemini\antigravity\scratch\tpms-lattice-infill\viewer"
os.makedirs(VIEWER_DIR, exist_ok=True)


def vertex_cluster_decimate(verts: np.ndarray, faces: np.ndarray, grid_res: int = 80):
    """Fast pure-NumPy vertex-clustering decimation preserving topology & solid coverage."""
    bmin = verts.min(axis=0)
    bmax = verts.max(axis=0)
    span = float((bmax - bmin).max())
    if span < 1e-6:
        return verts, faces
    cell = span / float(grid_res)
    q = np.floor((verts - bmin) / cell).astype(np.int64)
    # Encode 3D cell coords into unique integer key
    base = np.int64(grid_res + 4)
    keys = (q[:, 0] * base + q[:, 1]) * base + q[:, 2]
    uniq, inv = np.unique(keys, return_inverse=True)
    # Average vertex positions inside each cluster
    new_v = np.zeros((len(uniq), 3), dtype=np.float64)
    counts = np.bincount(inv, minlength=len(uniq)).astype(np.float64)[:, None]
    np.add.at(new_v, inv, verts)
    new_v /= np.maximum(counts, 1.0)
    new_f = inv[faces]
    ok = (new_f[:, 0] != new_f[:, 1]) & (new_f[:, 1] != new_f[:, 2]) & (new_f[:, 0] != new_f[:, 2])
    new_f = new_f[ok]
    # Remove duplicate faces (ignoring winding order for fast dedup)
    sf = np.sort(new_f, axis=1)
    fview = np.ascontiguousarray(sf).view(np.dtype((np.void, sf.dtype.itemsize * 3))).ravel()
    _, f_idx = np.unique(fview, return_index=True)
    return new_v.astype(np.float32), new_f[f_idx].astype(np.int32)


def pack_mesh_b64(stl_path: str, max_tris: int = 55000):
    mesh = trimesh.load(stl_path, force="mesh")
    verts = np.asarray(mesh.vertices, dtype=np.float32)
    faces = np.asarray(mesh.faces, dtype=np.int32)

    if len(faces) > max_tris:
        # Step grid resolution down until triangle count <= max_tris
        for gres in (110, 92, 78, 66, 56, 48):
            dv, df = vertex_cluster_decimate(verts, faces, grid_res=gres)
            if len(df) <= max_tris:
                verts, faces = dv, df
                break
        else:
            verts, faces = dv, df

    bmin = verts.min(axis=0)
    bmax = verts.max(axis=0)
    center = 0.5 * (bmin + bmax)
    scale = float((bmax - bmin).max())
    if scale < 1e-6:
        scale = 1.0

    # Normalize into roughly [-1, 1] preserving Z height ratio
    v_norm = ((verts - center) * (2.0 / scale)).astype(np.float32)
    # Build flat triangle arrays for crisp flat/angle-accurate normals in WebGL
    tri_pos = v_norm[faces].reshape(-1, 3)
    v0 = v_norm[faces[:, 0]]
    v1 = v_norm[faces[:, 1]]
    v2 = v_norm[faces[:, 2]]
    fn = np.cross(v1 - v0, v2 - v0)
    flen = np.linalg.norm(fn, axis=1, keepdims=True)
    fn = np.where(flen > 1e-10, fn / np.maximum(flen, 1e-10), np.array([0.0, 0.0, 1.0], dtype=np.float32))
    tri_nrm = np.repeat(fn.astype(np.float32), 3, axis=0)

    # Quantize positions to Int16 (-32767..32767) and normals to Int8 (-127..127) -> super small!
    pos_i16 = np.clip(np.round(tri_pos * 30000.0), -32767, 32767).astype(np.int16)
    nrm_i8 = np.clip(np.round(tri_nrm * 127.0), -127, 127).astype(np.int8)

    z_min_n = float(v_norm[:, 2].min())
    z_max_n = float(v_norm[:, 2].max())

    return {
        "tri_count": int(len(faces)),
        "pos_b64": base64.b64encode(pos_i16.tobytes()).decode("ascii"),
        "nrm_b64": base64.b64encode(nrm_i8.tobytes()).decode("ascii"),
        "z_min": round(z_min_n, 4),
        "z_max": round(z_max_n, 4),
        "real_z_min": round(float(bmin[2]), 2),
        "real_z_max": round(float(bmax[2]), 2),
    }


def main():
    with open(os.path.join(PROTO_DIR, "sheet_stats.json"), "r", encoding="utf-8") as f:
        sheet_stats = {s["name"]: s for s in json.load(f)}
    with open(os.path.join(PROTO_DIR, "chiral_lattices_stats.json"), "r", encoding="utf-8") as f:
        chiral_stats = {s["name"]: s for s in json.load(f)}

    catalog = [
        (
            "01_sheet_tiled_helicoid",
            "01 · Kafelkowana helikoida stożkowa",
            "FDM / SLM · Sheet",
            "Siatka 2×2 przeciwbieżnych spiral Archimedesa (podwójna spirala, kąt 50°). Ciągłe łuki na warstwie Z = szybki druk i praca jak sprężyna talerzowo-śrubowa.",
            sheet_stats["01_sheet_tiled_helicoid"],
        ),
        (
            "02_sheet_miura_accordion",
            "02 · 3D Miura-ori / Akordeon",
            "FDM / SLM · Sheet",
            "Połączone fałdowane powłoki z łagodnymi grzbietami ∧ (~50°). Działa jak 3D sprężyna miechowa: bardzo miękkie wejście, duże odkształcenie i 0% mostków.",
            sheet_stats["02_sheet_miura_accordion"],
        ),
        (
            "03_sheet_gothic_tpms",
            "03 · Ostry Gotycki Diament TPMS",
            "FDM / SLM · Sheet · 2 labirynty",
            "Trójkątny Schwarz-D (k=0.998, Z×2.2): ostre daszki ∧ zamiast okrągłych łuków, 2 w pełni niezależne labirynty 50%/50% i ponad 2× mniej ścian pionowych niż L1 Voronoi (~15% zamiast ~35%).",
            sheet_stats["03_sheet_gothic_tpms"],
        ),
        (
            "04_lattice_chiral_x_diamond",
            "04 · Chiral X-Lattice v3 (◇, czysty)",
            "SLM / SLA / SLS · Lattice",
            "Naprawiona 1-bryłowa siatka SDF z gładkimi węzłami smin (zero błędów geometrii!). Rozciągnięcie Z ×1.67, przekrój romb ◇ z zaokrągleniem oraz pary prawo/lewoskrętne.",
            chiral_stats["04_lattice_chiral_x_diamond"],
        ),
        (
            "05_lattice_chiral_woven_diamond",
            "05 · Chiral Woven ◇ (przewlekany)",
            "SLM / SLA / SLS · Lattice",
            "Rdzeń Chiral X + przewlekane łuki zewnętrzne z realnym luzem powietrznym w połowie rozpiętości (łączenie tylko w narożnikach = 2× dłuższa droga ugięcia i progresywne utwardzanie przez samokontakt!).",
            chiral_stats["05_lattice_chiral_woven_diamond"],
        ),
    ]

    models = []
    for slug, label, tag, desc, st in catalog:
        stl_path = os.path.join(PROTO_DIR, f"{slug}.stl")
        packed = pack_mesh_b64(stl_path, max_tris=42000)
        models.append({
            "id": slug,
            "label": label,
            "tag": tag,
            "desc": desc,
            "stats": st,
            "mesh": packed,
        })
        print(f"PACKED {slug}: {packed['tri_count']} tris, pos_b64={len(packed['pos_b64'])//1024} KB")

    out_js = os.path.join(VIEWER_DIR, "viewer_data.js")
    with open(out_js, "w", encoding="utf-8") as f:
        f.write("window.LATTICE_MODELS = ")
        json.dump(models, f, ensure_ascii=False)
        f.write(";\n")
    size_mb = os.path.getsize(out_js) / (1024 * 1024)
    print(f"WROTE {out_js} ({size_mb:.2f} MB)")


if __name__ == "__main__":
    main()
