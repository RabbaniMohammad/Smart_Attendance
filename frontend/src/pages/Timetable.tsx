// frontend/src/pages/Timetable.tsx
import { useState } from "react";
import { api } from "../api";

function todayISO() {
  const d = new Date(); const p = (n:number)=>String(n).padStart(2,"0");
  return `${d.getFullYear()}-${p(d.getMonth()+1)}-${p(d.getDate())}`;
}

export default function TimetablePage() {
  const [file, setFile] = useState<File | null>(null);
  const [msg, setMsg] = useState<string>("");
  const [genDate, setGenDate] = useState(todayISO());
  const [busy, setBusy] = useState(false);

  const sampleCsv = `course_code,course_name,section_name,dept,day_of_week,start_time,end_time,room,group
DS101,Data Science I,CS-A,CS,Mon,09:00,10:00,R101,A
DS101,Data Science I,CS-A,CS,Mon,10:00,11:00,R101,B
ALG201,Algorithms,CS-A,CS,Mon,11:00,12:00,R202,A`;

  function downloadSample() {
    const blob = new Blob([sampleCsv], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url; a.download = "timetable_template.csv"; a.click();
    URL.revokeObjectURL(url);
  }

  async function onImport() {
    if (!file) { setMsg("Choose a .csv file first."); return; }
    setBusy(true); setMsg("Importing…");
    try {
      const res = await api.importTimetable(file);
      setMsg(`Imported ✓  courses:${res.created.courses} sections:${res.created.sections} slots:${res.created.slots} • today_sessions:${res.created.today_sessions}`);
    } catch (e:any) {
      setMsg(`Import failed: ${e.message || e}`);
    } finally { setBusy(false); }
  }

  async function onGenerate() {
    setBusy(true); setMsg("Generating sessions…");
    try {
      const res = await api.generateSessions(genDate);
      setMsg(`Sessions for ${res.date}: created ${res.created_sessions}`);
    } catch (e:any) {
      setMsg(`Generate failed: ${e.message || e}`);
    } finally { setBusy(false); }
  }

  return (
    <div className="container page">
      <h1>Timetable Import</h1>
      <p className="badge">CSV → slots (+ optional create sessions)</p>

      <p><strong>CSV headers (required):</strong><br/>
        <code>course_code, course_name, section_name, dept, day_of_week, start_time, end_time, room, group</code><br/>
        <small>day_of_week: 0–6 or Mon/Tue/… • time: HH:MM (24h) • group: A/B</small>
      </p>

      <div className="row" style={{marginTop:12}}>
        <input className="input" type="file" accept=".csv" onChange={(e)=>setFile(e.target.files?.[0] || null)} />
        <button className="btn primary" onClick={onImport} disabled={busy || !file}>
          {busy ? "Working…" : "Import CSV"}
        </button>
        <button className="btn" onClick={downloadSample}>Download sample.csv</button>
      </div>

      <hr/>

      <div className="row">
        <label>Date to generate sessions<br/>
          <input className="input" type="date" value={genDate} onChange={e=>setGenDate(e.target.value)} />
        </label>
        <button className="btn ghost" onClick={onGenerate} disabled={busy}>Generate Sessions</button>
      </div>

      {msg && <p style={{marginTop:12}}>{msg}</p>}
    </div>
  );
}
