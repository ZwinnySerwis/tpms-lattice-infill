#!/usr/bin/env node
// Exports watertight binary STLs + geometry_meta.json directly from viewer/parametric_studio.html
// Usage: node src/fea/export_studio_stl.mjs [--fam all|tri_p,ogd] [--grid 36] [--smooth 2] [--out output/fea] [--ref-grid 80]

import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "..", "..");
const HTML_PATH = path.join(REPO_ROOT, "viewer", "parametric_studio.html");

function parseArgs(argv) {
  const args = { fam: "all", grid: 36, smooth: 2, out: path.join(REPO_ROOT, "output", "fea"), refGrid: 80 };
  for (let i = 2; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--fam" && i + 1 < argv.length) args.fam = argv[++i];
    else if (a === "--grid" && i + 1 < argv.length) args.grid = parseInt(argv[++i], 10);
    else if (a === "--smooth" && i + 1 < argv.length) args.smooth = parseInt(argv[++i], 10);
    else if (a === "--ref-grid" && i + 1 < argv.length) args.refGrid = parseInt(argv[++i], 10);
    else if (a === "--out" && i + 1 < argv.length) args.out = path.resolve(argv[++i]);
    else if (a === "--help") {
      console.log("Usage: node src/fea/export_studio_stl.mjs [--fam all|key1,key2] [--grid 36] [--smooth 2] [--ref-grid 80] [--out output/fea]");
      process.exit(0);
    }
  }
  return args;
}

function loadStudio() {
  const html = fs.readFileSync(HTML_PATH, "utf8");
  const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];
  if (!scripts.length) throw new Error("No inline <script> block found in parametric_studio.html");
  const jsCode = scripts[scripts.length - 1][1];
  const ctx = vm.createContext({
    console,
    Math,
    Float32Array,
    Float64Array,
    Int32Array,
    Uint32Array,
    Uint16Array,
    Uint8Array,
    ArrayBuffer,
    DataView,
    Map,
    Set,
    Object,
    Array,
    JSON,
    Number,
    String,
    Boolean,
    Error,
    RegExp,
    performance,
    globalThis: null,
  });
  ctx.globalThis = ctx;
  vm.runInContext(jsCode, ctx, { filename: "parametric_studio.inline.js" });
  if (!ctx.__STUDIO_TEST__) throw new Error("__STUDIO_TEST__ was not exported");
  return ctx.__STUDIO_TEST__;
}

function writeBinarySTL(meshData, outPath) {
  const pos = meshData.rawPos;
  const nrm = meshData.nrm;
  const nT = meshData.triCount;
  const buf = Buffer.allocUnsafe(84 + nT * 50);
  buf.fill(0, 0, 84);
  buf.write("TPMS FEA Studio Binary STL", 0, "ascii");
  buf.writeUInt32LE(nT, 80);
  let off = 84;
  for (let t = 0; t < nT; t++) {
    const o = t * 9;
    buf.writeFloatLE(nrm[o], off);
    buf.writeFloatLE(nrm[o + 1], off + 4);
    buf.writeFloatLE(nrm[o + 2], off + 8);
    buf.writeFloatLE(pos[o], off + 12);
    buf.writeFloatLE(pos[o + 1], off + 16);
    buf.writeFloatLE(pos[o + 2], off + 20);
    buf.writeFloatLE(pos[o + 3], off + 24);
    buf.writeFloatLE(pos[o + 4], off + 28);
    buf.writeFloatLE(pos[o + 5], off + 32);
    buf.writeFloatLE(pos[o + 6], off + 36);
    buf.writeFloatLE(pos[o + 7], off + 40);
    buf.writeFloatLE(pos[o + 8], off + 44);
    buf.writeUInt16LE(0, off + 48);
    off += 50;
  }
  fs.mkdirSync(path.dirname(outPath), { recursive: true });
  fs.writeFileSync(outPath, buf);
}

function computeBBox(pos, triCount) {
  let minX = Infinity, minY = Infinity, minZ = Infinity;
  let maxX = -Infinity, maxY = -Infinity, maxZ = -Infinity;
  const n = triCount * 9;
  for (let i = 0; i < n; i += 3) {
    const x = pos[i], y = pos[i + 1], z = pos[i + 2];
    if (x < minX) minX = x; if (x > maxX) maxX = x;
    if (y < minY) minY = y; if (y > maxY) maxY = y;
    if (z < minZ) minZ = z; if (z > maxZ) maxZ = z;
  }
  return [
    +minX.toFixed(4), +minY.toFixed(4), +minZ.toFixed(4),
    +maxX.toFixed(4), +maxY.toFixed(4), +maxZ.toFixed(4),
  ];
}

const args = parseArgs(process.argv);
const studio = loadStudio();
const allKeys = Object.keys(studio.FAMILIES);
const targetKeys = args.fam === "all"
  ? allKeys
  : args.fam.split(",").map(s => s.trim()).filter(Boolean);

for (const k of targetKeys) {
  if (!studio.FAMILIES[k]) {
    console.error(`Unknown family key: ${k}`);
    process.exit(1);
  }
}

for (const fam of targetKeys) {
  const def = studio.FAMILIES[fam];
  const params = { ...def.defaults };
  const t0 = performance.now();
  let meshData = studio.buildFieldAndMesh(fam, params, args.grid, false, true);
  const gridStats = meshData.stats;
  const gridDims = meshData.dims;
  if (args.smooth > 0) {
    meshData = studio.smoothMeshTaubin(meshData, false, args.smooth);
  }
  const famDir = path.join(args.out, fam);
  const stlPath = path.join(famDir, `${fam}_grid${args.grid}.stl`);
  writeBinarySTL(meshData, stlPath);
  const exportMs = Math.round(performance.now() - t0);

  let refStats = null;
  if (args.refGrid > 0 && args.refGrid !== args.grid) {
    const refData = studio.buildFieldAndMesh(fam, params, args.refGrid, false, false);
    refStats = refData.stats;
  } else {
    refStats = gridStats;
  }

  const meta = {
    family: fam,
    title: def.desc.title,
    defaults: params,
    grid_n: args.grid,
    smooth_passes: args.smooth,
    stl_path: stlPath,
    tri_count: meshData.triCount,
    bbox_mm: computeBBox(meshData.rawPos, meshData.triCount),
    dims_nominal_mm: gridDims,
    rel_dens_grid_pct: gridStats ? gridStats.relDens : 0,
    rel_dens_studio_80_pct: refStats ? refStats.relDens : (gridStats ? gridStats.relDens : 0),
    print_stats_80: refStats,
    export_ms: exportMs,
  };
  fs.writeFileSync(path.join(famDir, "geometry_meta.json"), JSON.stringify(meta, null, 2), "utf8");
  console.log(`[EXPORT] ${fam.padEnd(16)} grid=${args.grid} smooth=${args.smooth} tris=${String(meshData.triCount).padStart(7)} dens=${meta.rel_dens_grid_pct.toFixed(1)}% (80^3:${meta.rel_dens_studio_80_pct.toFixed(1)}%) ${exportMs}ms`);
}
