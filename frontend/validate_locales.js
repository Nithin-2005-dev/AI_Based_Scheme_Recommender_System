/* eslint-disable @typescript-eslint/no-require-imports */
const fs = require("fs");
const path = require("path");
const vm = require("vm");

function loadLocale(filePath, exportName) {
  const src = fs.readFileSync(filePath, "utf8");
  const transformed = src.replace(new RegExp(`export const ${exportName}\\s*=`), `const ${exportName} =`);
  const sandbox = {};
  vm.runInNewContext(`${transformed}\nthis.__result = ${exportName};`, sandbox);
  return sandbox.__result;
}

function flattenKeys(obj, prefix = "") {
  const keys = [];
  for (const [k, v] of Object.entries(obj)) {
    const full = prefix ? `${prefix}.${k}` : k;
    if (v && typeof v === "object" && !Array.isArray(v)) {
      keys.push(...flattenKeys(v, full));
    } else {
      keys.push(full);
    }
  }
  return keys;
}

function hasKey(obj, keyPath) {
  let cur = obj;
  for (const p of keyPath.split(".")) {
    if (cur && typeof cur === "object" && p in cur) cur = cur[p];
    else return false;
  }
  return typeof cur === "string";
}

const en = loadLocale("src/locales/en.ts", "en");
const te = loadLocale("src/locales/te.ts", "te");
const hi = loadLocale("src/locales/hi.ts", "hi");

const enKeys = flattenKeys(en);
const teKeys = flattenKeys(te);
const hiKeys = flattenKeys(hi);

console.log("EN keys count:", enKeys.length);
console.log("TE keys count:", teKeys.length);
console.log("HI keys count:", hiKeys.length);

const teSet = new Set(teKeys);
const hiSet = new Set(hiKeys);

const missingTe = enKeys.filter((k) => !teSet.has(k));
const missingHi = enKeys.filter((k) => !hiSet.has(k));

console.log("Missing in TE count:", missingTe.length);
if (missingTe.length > 0) console.log("Missing in TE:", missingTe);

console.log("Missing in HI count:", missingHi.length);
if (missingHi.length > 0) console.log("Missing in HI:", missingHi);

// Audit every static t("...") / uiT("...") call across src/
const srcFiles = [];
function walk(dir) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) walk(full);
    else if (full.endsWith(".tsx") || full.endsWith(".ts")) srcFiles.push(full);
  }
}
walk("src");

const missingUsed = [];
for (const file of srcFiles) {
  const content = fs.readFileSync(file, "utf8");
  for (const m of content.matchAll(/(?:\bt|\buiT)\("([a-zA-Z0-9_.]+)"/g)) {
    const key = m[1];
    if (!hasKey(en, key) || !hasKey(te, key) || !hasKey(hi, key)) {
      missingUsed.push({ file, key, en: hasKey(en, key), te: hasKey(te, key), hi: hasKey(hi, key) });
    }
  }
}

console.log("Missing used keys in TSX/TS:", missingUsed.length);
if (missingUsed.length > 0) console.log(missingUsed);

if (missingTe.length === 0 && missingHi.length === 0 && missingUsed.length === 0) {
  console.log("PASS: All translation keys are completely translated across EN, TE, HI and all TSX usages resolve!");
} else {
  process.exit(1);
}
