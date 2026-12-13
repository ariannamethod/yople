// Both release variants must include the same local index. Fail closed on import drift.
import { readFileSync } from "node:fs";
const read = name => readFileSync(new URL(name, import.meta.url), "utf8");
const worker = read("./worker.mjs");
const search = read("../shared/search.mjs").replace("export function createSearch(", "function createSearch(");
const marker = 'import { createSearch } from "../shared/search.mjs";';
if (worker.split(marker).length !== 2 || /^(?:import|export) /m.test(search))
  throw Error("Review standalone search module");
export const standalone = worker.replace(marker, () => search);
