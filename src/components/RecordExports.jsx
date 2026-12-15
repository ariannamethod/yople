import {useEffect,useState} from "react";
import "./RecordExports.css";

const names={md:"Markdown",yaml:"YAML",json:"JSON"};
export default function RecordExports({section,id}) {
  const [format,setFormat]=useState("md");
  const [status,setStatus]=useState("");
  const [busy,setBusy]=useState(false);
  const [ready,setReady]=useState(false);
  useEffect(()=>setReady(true),[]);
  function chooseFormat(value) {
    // Keep DOM values out of links: only these literal extensions are supported.
    setFormat(value === "json" ? "json" : value === "yaml" ? "yaml" : "md");
    setStatus("");
  }
  const path=`/exports/v1/${section}/${id}.${format}`;
  async function copy() {
    setBusy(true);setStatus("");
    try {
      const response=await fetch(path,{credentials:"omit",referrerPolicy:"no-referrer",signal:AbortSignal.timeout(5000)});
      if(!response.ok || Number(response.headers.get("Content-Length") ?? 0)>1048576) throw Error("Unavailable export");
      const text=await response.text();
      if(new TextEncoder().encode(text).length>1048576) throw Error("Oversized export");
      await navigator.clipboard.writeText(text);
      setStatus(names[format]+" copied.");
    } catch {setStatus("Copy unavailable. Use Download to keep the complete record.");}
    finally {setBusy(false);}
  }
  return <section className="record-exports" aria-label="Export this record">
    <div className="record-export-controls">
      <label htmlFor={`export-${section}-${id}`}>Export</label>
      <select id={`export-${section}-${id}`} value={format} onChange={e=>chooseFormat(e.target.value)} disabled={busy}>
        {Object.entries(names).map(([value,label])=><option key={value} value={value}>{label}</option>)}
      </select>
      <button type="button" onClick={copy} disabled={busy || !ready} aria-label={`Copy ${names[format]} export`}>{busy ? "Copying…" : "Copy"}</button>
      <a href={path} download={`${id}.${format}`}>Download</a>
    </div>
    <p className="record-export-note">Complete record with sources, language and catalog version. <a href="https://docs.yople.org/formats/">Format guide</a></p>
    <span className="record-export-status" role="status" aria-live="polite">{status}</span>
    <noscript><p>Download <a href={`/exports/v1/${section}/${id}.md`}>Markdown</a>, <a href={`/exports/v1/${section}/${id}.yaml`}>YAML</a> or <a href={`/exports/v1/${section}/${id}.json`}>JSON</a>.</p></noscript>
  </section>;
}
