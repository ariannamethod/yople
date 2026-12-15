import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import test from "node:test";
import {parse} from "yaml";
import {portableEnvelope,portableCanonical,renderPortable} from "../shared/portable.mjs";
const read=path=>readFileSync("dist/"+path,"utf8");
const library=JSON.parse(read("library.json"));
const context=JSON.parse(read("exports/v1/context.json"));
test("Python and JavaScript emit identical JSON, YAML and Markdown for every public record",()=>{
  for(const row of library.records) {
    const data=JSON.parse(read(row.path));
    const record=portableEnvelope(row,data,context);
    for(const format of ["json","yaml","md"]) {
      const expected=read("exports/v1/"+row.path.slice(0,-5)+"."+format);
      assert.equal(renderPortable(record,format),expected,row.path+" "+format);
      if(format!=="md") assert.deepEqual(parse(expected),record);
    }
  }
});
test("Canonical values use stable codepoint order and reject nonportable numbers",()=>{
  assert.equal(portableCanonical({"🌱":1,"\uE000":2,"on":[null,false,"001"]}),'{"on":[null,false,"001"],"\uE000":2,"🌱":1}');
  for(const value of [NaN,Infinity,1.25,9007199254740992,undefined,"\ud800",["\udc00"]]) assert.throws(()=>portableCanonical(value));
});
