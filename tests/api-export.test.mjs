import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import test from "node:test";
import worker from "../build/api.mjs";
import {createPlayground, makeRequest, operations} from "../src/lib/playground/core.mjs";
const library=JSON.parse(readFileSync("dist/library.json"));
const env={RATE:{limit:async()=>({success:true})}};
const get=(path,headers={},method="GET")=>worker.fetch(new Request("https://api.yople.org"+path,
  {method,headers:{"CF-Connecting-IP":"192.0.2.19",...headers}}),env);

test("REST export bytes equal the offline representations for all public kinds",async()=>{
  for(const row of library.records) for(const format of ["json","yaml","md"]) {
    const response=await get(`/v1/export/${row.kind}/${row.id}?format=${format}`);
    assert.equal(response.status,200,row.path+" "+format);
    assert.equal(response.headers.get("X-Yople-Snapshot"),library.snapshot);
    assert.equal(response.headers.get("X-Yople-Record-SHA256"),row.sha256);
    assert.equal(response.headers.get("X-Yople-Schema-Version"),"1");
    assert.equal(await response.text(),readFileSync("dist/exports/v1/"+row.path.slice(0,-5)+"."+format,"utf8"));
  }
});
test("Format selection, representation validators, HEAD and bounded errors",async()=>{
  const path="/v1/export/graph/harvest-network";
  const yaml=await get(path,{Accept:"application/yaml"});
  assert.equal(yaml.status,200);
  assert.match(yaml.headers.get("Content-Type"),/^application\/yaml/);
  assert.match(yaml.headers.get("Content-Disposition"),/harvest-network\.yaml/);
  const tag=yaml.headers.get("ETag");
  assert.match(tag,/^"[a-f0-9]{64}"$/);
  assert.equal((await get(path+"?format=yaml",{"If-None-Match":tag})).status,304);
  const head=await get(path+"?format=yaml",{},"HEAD");
  assert.equal(await head.text(),""); assert.equal(head.headers.get("ETag"),tag);
  assert.notEqual((await get(path+"?format=json")).headers.get("ETag"),tag);
  assert.match((await get(path,{Accept:"application/json;q=0, application/yaml;q=0, text/markdown;q=0.9"})).headers.get("Content-Type"),/^text\/markdown/);
  assert.equal((await get(path,{Accept:"text/html"})).status,406);
  assert.equal((await get(path+"?format=json",{Accept:"text/html"})).status,200);
  for(const suffix of ["?format=toml","?format=js","?format=","?format=yaml&format=json","?q=a"])
    assert.equal((await get(path+suffix)).status,400,suffix);
  for(const unknown of ["/v1/export/answer/hidden","/v1/export/workflow/missing","/v1/export/sop/sop-ops-02"])
    assert.equal((await get(unknown)).status,404,unknown);
});

test("Playground opens real JSON, YAML and Markdown exports for every public kind",async()=>{
  const op=operations.find(item=>item.id==="exportRecord");
  const pg=createPlayground({fetchImpl:(url,init)=>{
    const request=new Request(url,init);
    request.headers.set("CF-Connecting-IP","192.0.2.19");
    return worker.fetch(request,env);
  }});
  for(const kind of new Set(library.records.map(row=>row.kind))) {
    const row=library.records.find(item=>item.kind===kind);
    for(const format of ["json","yaml","md"]) {
      pg.replace(makeRequest(op,{pathParams:{kind,id:row.id},query:[{name:"format",value:format}]}));
      await pg.run();
      const response=pg.getSnapshot().response;
      assert.equal(response.status,200);
      assert.equal(response.parseError,"",`${kind} ${format}`);
      assert.equal(response.text,readFileSync("dist/exports/v1/"+row.path.slice(0,-5)+"."+format,"utf8"));
      if(format==="json") assert.equal(response.json.id,row.id);
    }
  }
});

test("Playground refuses invalid constants and kinds in portable JSON",async()=>{
  const original=JSON.parse(await (await get("/v1/export/workflow/kit-return-readiness?format=json")).text());
  const op=operations.find(item=>item.id==="exportRecord");
  for(const patch of [{schema_version:2},{schema_version:true},{mode:"execute"},{kind:"answer"},
                      {provenance:{...original.provenance,hash_basis:"envelope"}}]) {
    const pg=createPlayground({fetchImpl:async()=>Response.json({...original,...patch})});
    pg.replace(makeRequest(op,{pathParams:{kind:"workflow",id:original.id},query:[{name:"format",value:"json"}]}));
    await pg.run();
    const response=pg.getSnapshot().response;
    assert.equal(response.status,200);
    assert.equal(response.json,null);
    assert.match(response.parseError,/expected Yople format/);
  }
});
