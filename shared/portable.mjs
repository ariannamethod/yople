// Representations of the existing public Record. No execution, fetching or client adapters.
export const portableMime = Object.freeze({json:"application/json",yaml:"application/yaml",md:"text/markdown"});
const portableFolders = Object.freeze({workflow:"workflows",role:"roles",sop:"sops",company:"companies",enterprise:"enterprises",graph:"graphs"});
const portableMarker = "<!-- yople-record-v1 -->";
const portableEncoder = new TextEncoder();

function portableOrder(a,b) {
  const left=Array.from(a), right=Array.from(b);
  for(let i=0;i<Math.min(left.length,right.length);i++) {
    const delta=left[i].codePointAt(0)-right[i].codePointAt(0);
    if(delta) return delta;
  }
  return left.length-right.length;
}
function portableValue(value) {
  let nodes=0;
  const pending=[[value,0]];
  while(pending.length) {
    const [item,depth]=pending.pop();
    if(++nodes>100000 || depth>32) throw Error("Document exceeds the depth or node limit");
    if(item===null || typeof item==="boolean") continue;
    if(typeof item==="string") {
      for(let i=0;i<item.length;i++) {
        const code=item.charCodeAt(i);
        if(code>=0xD800 && code<=0xDBFF) {
          const low=item.charCodeAt(++i);
          if(!(low>=0xDC00 && low<=0xDFFF)) throw Error("Unpaired surrogate in JSON string");
        } else if(code>=0xDC00 && code<=0xDFFF) throw Error("Unpaired surrogate in JSON string");
      }
    } else if(typeof item==="number") {
      if(!Number.isSafeInteger(item)) throw Error("Version 1 accepts safe integers only");
    } else if(Array.isArray(item)) pending.push(...item.map(x=>[x,depth+1]));
    else if(item && typeof item==="object" && Object.getPrototypeOf(item)===Object.prototype) {
      for(const [key,val] of Object.entries(item)) pending.push([key,depth+1],[val,depth+1]);
    } else throw Error("Expected JSON values");
  }
}
export function portableCanonical(value) {
  portableValue(value);
  function encode(item) {
    if(Array.isArray(item)) return "["+item.map(encode).join(",")+"]";
    if(item && typeof item==="object") return "{"+Object.keys(item).sort(portableOrder).map(k=>JSON.stringify(k)+":"+encode(item[k])).join(",")+"}";
    return JSON.stringify(item);
  }
  return encode(value);
}
export function portableEnvelope(row,data,context) {
  const {kind,id,url,sha256}=row;
  if(!Object.hasOwn(portableFolders,kind) || !/^[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*$/.test(id) ||
      (data.id ?? data.role)!==id || !/^[a-f0-9]{64}$/.test(sha256) || !/^[a-f0-9]{64}$/.test(context.snapshot))
    throw Error("Unexpected public record identity");
  const source=data.source || (["workflow","role","sop"].includes(kind) ? context.source : context.original_source);
  const revision=source.match(/\/(?:tree|blob)\/([a-f0-9]{40})(?:\/|$)/);
  const result={schema_version:1,mode:"reference-only",locale:data.locale ?? "en",snapshot:context.snapshot,kind,id,url,sha256,
    provenance:{record_path:portableFolders[kind]+"/"+id+".json",hash_basis:"raw-file",source,
      source_revision:revision?.[1] ?? null,source_verified:source===context.source ? context.source_verified : null,
      license:context.license,notices:context.notices,references:data.references ?? []},data};
  portableValue(result);
  return result;
}
function portableYamlScalar(value) {
  // Keep JSON string values that YAML readers otherwise reject or fold.
  return portableCanonical(value).replace(/[\u007f-\u009f\u2028\u2029\ufffe\uffff]/g,
    char=>"\\u"+char.charCodeAt(0).toString(16).padStart(4,"0"));
}
function portableYaml(value,depth=0) {
  const indent="  ".repeat(depth);
  const nested=item=>item && typeof item==="object" && Object.keys(item).length;
  if(Array.isArray(value) && value.length)
    return value.map(item=>indent+"-"+(nested(item) ? "\n"+portableYaml(item,depth+1) : " "+portableYamlScalar(item))).join("\n");
  if(value && typeof value==="object" && !Array.isArray(value) && Object.keys(value).length)
    return Object.keys(value).sort(portableOrder).map(key=>indent+portableYamlScalar(key)+":"+
      (nested(value[key]) ? "\n"+portableYaml(value[key],depth+1) : " "+portableYamlScalar(value[key]))).join("\n");
  return indent+portableYamlScalar(value);
}
function portableMarkdown(record) {
  const {data}=record;
  const title=data.title || data.scenarios?.[0]?.title || record.id;
  const lines=["# "+title,"","Reference only. Human review and approval gates still apply.","",
    `[Catalog record](${record.url}) · ${record.kind} · ${record.locale}`,"",
    `Schema: ${record.schema_version} · ID: \`${record.id}\``,
    `Snapshot: \`${record.snapshot}\``,`Source file SHA-256: \`${record.sha256}\``,""];
  if(data.body) lines.push(data.body,"");
  if(data.brief) for(const [label,key] of [["Inputs","inputs"],["Deliverable","deliverable"],["Stop if","blocked_if"]])
    lines.push("## "+label,"",data.brief[key],"");
  for(const key of ["mission","trigger","deliverable"]) if(data[key]) lines.push("## "+key[0].toUpperCase()+key.slice(1),"",data[key],"");
  if(data.inputs?.length) lines.push("## Inputs","",...data.inputs.map(item=>"- "+item),"");
  if(data.case) lines.push("## Fictional case","",data.case,"");
  for(const step of data.stages ?? data.nodes ?? []) {
    lines.push("## "+step.id,"","Role: "+step.role,"After: "+(step.depends_on?.join(", ") || "intake"),"");
    if(step.mode) lines.push("Mode: "+step.mode,"");
    if(step.inputs?.length) lines.push("Inputs: "+step.inputs.join(" / "),"");
    for(const key of ["instruction","output","acceptance","stop_if"]) if(step[key])
      lines.push(key[0].toUpperCase()+key.slice(1).replaceAll("_"," ")+": "+step[key],"");
    if(step.approval_gates?.length) lines.push("Approval: "+step.approval_gates.join(", "),"");
  }
  for(const item of data.handoffs ?? []) lines.push("## "+item.from+" → "+item.to,"",item.artifact,item.acceptance,"");
  lines.push("## Provenance","","Record license: "+record.provenance.license,"","Source: "+record.provenance.source,"",
    "References describe context; their licenses apply separately.","",...record.provenance.notices,...record.provenance.references);
  const payload=portableCanonical(record);
  const fence="`".repeat(Math.max(3,1+Math.max(0,...Array.from(payload.matchAll(/`+/g),m=>m[0].length))));
  lines.push("","## Portable record","","Keep this terminal block intact for a lossless import.","",portableMarker,
    fence+"yople-record-v1",payload,fence);
  return lines.join("\n")+"\n";
}
export function renderPortable(record,format) {
  portableValue(record);
  if(record.schema_version!==1 || record.mode!=="reference-only") throw Error("Unsupported portable record");
  const text=format==="json" ? portableCanonical(record)+"\n" : format==="yaml" ? portableYaml(record)+"\n" : format==="md" ? portableMarkdown(record) : null;
  if(text===null) throw Error("Unsupported format; use json, yaml or md");
  if(portableEncoder.encode(text).length>1048576) throw Error("Export exceeds 1048576 bytes");
  return text;
}
