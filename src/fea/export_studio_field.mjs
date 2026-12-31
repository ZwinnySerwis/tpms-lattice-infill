#!/usr/bin/env node
// Exports exact signed-distance field `phi` (Float32Array, phi <= 0 = solid) directly from viewer/parametric_studio.html
// Usage: node src/fea/export_studio_field.mjs [--fam all|tri_p,chiral_woven] [--grid 32] [--out output/fea] [--ref-grid 80]

import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "..", "..");
const HTML_PATH = path.join(REPO_ROOT, "viewer", "parametric_studio.html");

function parseArgs(argv) {
  const args = { fam: "all", grid: 32, out: path.join(REPO_ROOT, "output", "fea"), refGrid: 80 };
  for (let i = 2; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--fam" && i + 1 < argv.length) args.fam = argv[++i];
    else if (a === "--grid" && i + 1 < argv.length) args.grid = parseInt(argv[++i], 10);
    else if (a === "--ref-grid" && i + 1 < argv.length) args.refGrid = parseInt(argv[++i], 10);
    else if (a === "--out" && i + 1 < argv.length) args.out = path.resolve(argv[++i]);
  }
  return args;
}

function loadStudio() {
  const html = fs.readFileSync(HTML_PATH, "utf8");
  const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];
  if (!scripts.length) throw new Error("No inline <script> block found");
  const jsCode = scripts[scripts.length - 1][1];
  const ctx = vm.createContext({
    console, Math, Float32Array, Float64Array, Int32Array, Uint32Array, Uint16Array, Uint8Array,
    ArrayBuffer, DataView, Map, Set, Object, Array, JSON, Number, String, Boolean, Error, RegExp,
    performance, globalThis: null,
  });
  ctx.globalThis = ctx;
  vm.runInContext(jsCode, ctx, { filename: "parametric_studio.inline.js" });
  return ctx.__STUDIO_TEST__;
}

const args = parseArgs(process.argv);
const studio = loadStudio();
const allKeys = Object.keys(studio.FAMILIES);
const targetKeys = args.fam === "all"
  ? allKeys
  : args.fam.split(",").map(s => s.trim()).filter(Boolean);

for (const fam of targetKeys) {
  const def = studio.FAMILIES[fam];
  if (!def) throw new Error(`Unknown family: ${fam}`);
  const params = { ...def.defaults };
  const t0 = performance.now();
  const field = studio.buildFieldAndMesh(fam, params, args.grid, false, "field");
  const famDir = path.join(args.out, fam);
  fs.mkdirSync(famDir, { recursive: true });
  const binPath = path.join(famDir, `field_grid${args.grid}.bin`);
  const buf = Buffer.from(field.phi.buffer, field.phi.byteOffset, field.phi.byteLength);
  fs.writeFileSync(binPath, buf);
  const exportMs = Math.round(performance.now() - t0);

  let refDens80 = field.relDens;
  if (args.refGrid > 0) {
    // Fast field-only density evaluation at 80^3 (no mesh extraction / Union-Find)
    const refField = studio.buildFieldAndMesh(fam, params, args.refGrid, false, "field");
    refDens80 = refField.relDens;
  }

  const meta = {
    family: fam,
    title: def.desc.title,
    defaults: params,
    grid_n: args.grid,
    field_bin: binPath,
    nx: field.nx,
    ny: field.ny,
    nz: field.nz,
    gx0: field.gx0, gx1: field.gx1,
    gy0: field.gy0, gy1: field.gy1,
    gz0: field.gz0, gz1: field.gz1,
    box_bounds: [field.x0, field.x1, field.y0, field.y1, field.z0, field.z1],
    rel_dens_field_pct: field.relDens,
    rel_dens_studio_80_pct: refDens80,
    export_ms: exportMs,
  };
  fs.writeFileSync(path.join(famDir, "geometry_meta.json"), JSON.stringify(meta, null, 2), "utf8");
  console.log(`[FIELD] ${fam.padEnd(16)} ${field.nx}x${field.ny}x${field.nz} dens=${field.relDens.toFixed(1)}% (80^3:${meta.rel_dens_studio_80_pct.toFixed(1)}%) ${exportMs}ms`);
}
