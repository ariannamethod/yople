import {hash} from "node:crypto";
import {readFileSync} from "node:fs";
import {join} from "node:path";
import {portableEnvelope, renderPortable} from "../../shared/portable.mjs";

const maxBytes = 1_048_576;

/**
 * Verify one canonical JSON download against a trusted, unpacked Yople catalog.
 * @param {Uint8Array} bytes
 * @param {string} catalog
 * @returns {import("../../src/lib/playground/generated/yople.ts").PortableRecord}
 */
export function readRecord(bytes, catalog) {
  if (bytes.byteLength > maxBytes) throw Error("Download exceeds 1 MiB");
  const text = new TextDecoder("utf-8", {fatal: true, ignoreBOM: true}).decode(bytes);
  const record = JSON.parse(text);
  const library = JSON.parse(readFileSync(join(catalog, "library.json"), "utf8"));
  const row = library.records.find(r => r.kind === record?.kind && r.id === record?.id);
  if (!row) throw Error("Unknown kind or ID");

  // Only the trusted catalog supplies local paths. Never follow links in a download.
  const source = readFileSync(join(catalog, row.path));
  const context = JSON.parse(readFileSync(join(catalog, "exports/v1/context.json"), "utf8"));
  if (hash("sha256", source) !== row.sha256 || library.snapshot !== context.snapshot)
    throw Error("Local record digest or snapshot mismatch");

  // Compare every field and the encoding. JSON.parse alone accepts duplicate keys.
  const expected = portableEnvelope(row, JSON.parse(source.toString("utf8")), context);
  if (text !== renderPortable(expected, "json")) throw Error("Unexpected download");
  return record;
}

if (import.meta.main) {
  try {
    if (process.argv.length !== 3) throw Error("Expected one catalog directory");
    const chunks = [];
    let size = 0;
    for await (const chunk of process.stdin) {
      size += chunk.length;
      if (size > maxBytes) throw Error("Download exceeds 1 MiB");
      chunks.push(chunk);
    }
    const {kind, id, locale, snapshot, sha256} = readRecord(Buffer.concat(chunks), process.argv[2]);
    console.log(JSON.stringify({kind, id, locale, snapshot, sha256}));
  } catch {
    console.error("Cannot verify this JSON download. Check the format and catalog directory.");
    process.exitCode = 2;
  }
}
