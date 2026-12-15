import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import test from "node:test";
import {parse} from "yaml";
import {execFileSync} from "node:child_process";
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
test("YAML string controls round-trip in Node and the packaged Python importer",()=>{
  const row=library.records[0];
  const record=portableEnvelope(row,JSON.parse(read(row.path)),context);
  const values=[...Array.from({length:33},(_,i)=>i+0x7f),0x2028,0x2029,0xfffe,0xffff].map(c=>"A "+String.fromCodePoint(c)+"   B");
  record.data.example=Object.fromEntries(values.map(key=>[key,values]));
  const text=renderPortable(record,"yaml");
  assert.deepEqual(parse(text),record);
  const parsed=JSON.parse(execFileSync("python3",["-B","-c",
    "import json,sys;sys.path.insert(0,'dist');from import_record import convert;print(json.dumps(convert(sys.stdin.buffer.read(),'portable-yaml@1')['record'],ensure_ascii=True))"],{input:text,encoding:"utf8"}));
  assert.deepEqual(parsed,record);
  const python=execFileSync("python3",["-B","-c",
    "import json,sys;sys.path.insert(0,'dist');from portable_record import serialize;sys.stdout.write(serialize(json.load(sys.stdin),'yaml'))"],{input:JSON.stringify(record),encoding:"utf8"});
  assert.equal(text,python);
});
