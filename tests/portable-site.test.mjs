import assert from "node:assert/strict";
import test from "node:test";
import site from "../edge/site.mjs";
test("Static exports retain paths, MIME types and download names without invented reader links",async t=>{
  const mock=t.mock.method(globalThis,"fetch",()=>new Response("record",{headers:{"Content-Type":"text/plain"}}));
  for(const [format,mime] of [["json","application/json"],["yaml","application/yaml"],["md","text/markdown"]]) {
    const path="exports/v1/sops/SOP-OPS-02."+format;
    const response=await site.fetch(new Request("https://yople.org/"+path));
    assert.equal(response.status,200);
    assert.equal(mock.mock.calls.at(-1).arguments[0],"https://sipyourdrink-ltd.github.io/yople/"+path);
    assert.equal(response.headers.get("Content-Type"),mime+"; charset=utf-8");
    assert.equal(response.headers.get("Content-Disposition"),'attachment; filename="SOP-OPS-02.'+format+'"');
    assert(!response.headers.get("Link").includes('type="text/html"'));
  }
});
