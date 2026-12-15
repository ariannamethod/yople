// Both release variants must include the same local index. Fail closed on import drift.
import { readFileSync } from "node:fs";
const read = name => readFileSync(new URL(name, import.meta.url), "utf8");
let worker = read("./worker.mjs");
for (const [path, names] of [["search", "createSearch"], ["portable", "portableEnvelope, portableMime, renderPortable"]]) {
  const module = read(`../shared/${path}.mjs`).replace(/^export (?=(?:function|const) )/gm, "");
  const marker = `import { ${names} } from "../shared/${path}.mjs";`;
  if (worker.split(marker).length !== 2 || /^(?:import|export) /m.test(module))
    throw Error(`Review standalone ${path} module`);
  worker = worker.replace(marker, () => module);
}
export const standalone = worker;
