import assert from "node:assert/strict";
import test from "node:test";
import {readFileSync} from "node:fs";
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

test("HowTo files retain JSON-LD media type even when the static origin mislabels them",async t=>{
  const path="exports/howto-v1/kit-return-readiness.jsonld";
  const raw=readFileSync("dist/"+path);
  t.mock.method(globalThis,"fetch",async url=>{
    assert.equal(url,"https://sipyourdrink-ltd.github.io/yople/"+path);
    return new Response(raw,{headers:{"Content-Type":"application/octet-stream",ETag:'"howto-fixture"'}});
  });
  for(const method of ["GET","HEAD"]) {
    const response=await site.fetch(new Request("https://yople.org/"+path,{method,headers:{Accept:"application/ld+json"}}));
    assert.equal(response.status,200);
    assert.equal(response.headers.get("Content-Type"),"application/ld+json; charset=utf-8");
    assert.equal(response.headers.get("X-Content-Type-Options"),"nosniff");
    assert.equal(await response.text(),method==="GET"?raw.toString():"");
  }
  const cached=await site.fetch(new Request("https://yople.org/"+path,{headers:{"If-None-Match":'"howto-fixture"'}}));
  assert.equal(cached.status,304);
  assert.equal(cached.body,null);
  assert.equal(cached.headers.get("Content-Type"),"application/ld+json; charset=utf-8");
});
