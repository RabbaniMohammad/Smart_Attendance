// frontend/src/pages/Enrollments.tsx
import { useState } from "react";
import { api, API_URL } from "../api";

export default function EnrollmentsPage() {
  const [file, setFile] = useState<File | null>(null);
  const [msg, setMsg] = useState<string>("");
  const [busy, setBusy] = useState(false);

  const sample = `roll_no,course_code,section_name,group
S001,DS101,CS-A,A
S002,DS101,CS-A,A
S003,DS101,CS-A,A
S004,DS101,CS-A,A
S005,DS101,CS-A,A
S001,DS101L,CS-A,A
S002,DS101L,CS-A,A
S003,DS101L,CS-A,A
S004,DS101L,CS-A,A
S005,DS101L,CS-A,A`;

  function downloadSample() {
    const blob = new Blob([sample], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a"); a.href = url; a.download = "enrollments_sample.csv"; a.click();
    URL.revokeObjectURL(url);
  }

  async function onImport() {
    if (!file) { setMsg("Choose a .csv file first."); return; }
    setBusy(true); setMsg("Importing…");
    try {
      const res = await api.importEnrollments(file);
      const c = res.created;
      setMsg(`Imported ✓  students:${c.students} sections:${c.sections} courses:${c.courses} enrollments:${c.enrollments} • skipped:${res.skipped_rows}`);
    } catch (e:any) {
      setMsg(`Import failed: ${e.message || e}`);
    } finally { setBusy(false); }
  }

  return (
    <div className="container page">
      <h1>Enrollments Import</h1>
      <p className="badge">CSV → Students & Enrollments</p>

      <p><strong>CSV headers:</strong> <code>roll_no, course_code, section_name, group</code></p>

      <div className="row" style={{marginTop:12}}>
        <input className="input" type="file" accept=".csv" onChange={(e)=>setFile(e.target.files?.[0] || null)} />
        <button className="btn primary" onClick={onImport} disabled={busy || !file}>
          {busy ? "Working…" : "Import CSV"}
        </button>
        <button className="btn" onClick={downloadSample}>Download sample.csv</button>
      </div>

      {msg && <p style={{marginTop:12}}>{msg}</p>}

      <hr/>
      <p>After importing, go to <strong>Faculty</strong> → pick a date with sessions → choose a session.
         The roster will now show students enrolled in that course/section/group.</p>
    </div>
  );
}
