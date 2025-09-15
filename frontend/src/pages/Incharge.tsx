// frontend/src/pages/Incharge.tsx
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { API_URL, api } from "../api";
import type { SectionOut, DefaulterItem } from "../types";
import {
  ResponsiveContainer,
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  LineChart, Line
} from "recharts";

type CoursePct = {
  course_code: string;
  course_name: string;
  present: number;
  absent: number;
  od: number;
  denominator: number;
  pct: number;
};

type DailyPoint = {
  date: string;
  sessions: number;
  present: number;
  absent: number;
  od: number;
  marks: number;
  pct: number | null;
};

function firstOfMonthISO() {
  const d = new Date(); d.setDate(1);
  const pad = (n:number)=>String(n).padStart(2,"0");
  return `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}`;
}
function todayISO() {
  const d = new Date();
  const pad = (n:number)=>String(n).padStart(2,"0");
  return `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}`;
}

export default function InchargePage() {
  const [sectionId, setSectionId] = useState<number | "">("");
  const [fromDate, setFromDate] = useState(firstOfMonthISO());
  const [toDate, setToDate] = useState(todayISO());
  const [threshold, setThreshold] = useState(75);
  const [grp, setGrp] = useState<"" | "A" | "B">("");

  // Sections (typed + always an array)
  const { data: sections = [] } = useQuery<SectionOut[], Error>({
    queryKey: ["sections"],
    queryFn: (): Promise<SectionOut[]> => api.listSections() as Promise<SectionOut[]>,
    initialData: [],
  });

  // Defaulters (typed + always an array)
  const {
    data: rows = [],
    isLoading: defaultersLoading,
  } = useQuery<DefaulterItem[], Error>({
    queryKey: ["defaulters", sectionId, fromDate, toDate, threshold, grp],
    queryFn: (): Promise<DefaulterItem[]> =>
      api.defaulters(sectionId as number, fromDate, toDate, threshold, grp || undefined) as Promise<DefaulterItem[]>,
    enabled: !!sectionId,
    initialData: [],
  });

  // Course-wise % (typed + always an array)
  const {
    data: courseData = [],
    isLoading: courseLoading,
  } = useQuery<CoursePct[], Error>({
    queryKey: ["coursePct", sectionId, fromDate, toDate, grp],
    queryFn: (): Promise<CoursePct[]> =>
      api.sectionCoursePct(sectionId as number, fromDate, toDate, grp || undefined) as Promise<CoursePct[]>,
    enabled: !!sectionId,
    initialData: [],
  });

  // Daily trend (typed + always an array)
  const {
    data: dailyData = [],
    isLoading: dailyLoading,
  } = useQuery<DailyPoint[], Error>({
    queryKey: ["dailyTrend", sectionId, fromDate, toDate, grp],
    queryFn: (): Promise<DailyPoint[]> =>
      api.sectionDailyTrend(sectionId as number, fromDate, toDate, grp || undefined) as Promise<DailyPoint[]>,
    enabled: !!sectionId,
    initialData: [],
  });

  async function downloadCsv(url: string, filename: string) {
    const token = localStorage.getItem("token") || "";
    const res = await fetch(url, { headers: { Authorization: `Bearer ${token}` } });
    if (!res.ok) { alert(`Download failed: ${res.status} ${res.statusText}`); return; }
    const blob = await res.blob();
    const href = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = href; a.download = filename; a.click();
    URL.revokeObjectURL(href);
  }

  function onExportConsolidated() {
    if (!sectionId) return;
    const g = grp ? `&grp=${grp}` : "";
    const url = `${API_URL}/exports/section_consolidated.csv?section_id=${sectionId}&from=${fromDate}&to=${toDate}${g}`;
    downloadCsv(url, `section_${sectionId}_${fromDate}_to_${toDate}${grp ? `_grp_${grp}` : ""}.csv`);
  }

  function onExportDefaulters() {
    if (!sectionId) return;
    const g = grp ? `&grp=${grp}` : "";
    const url = `${API_URL}/exports/defaulters.csv?section_id=${sectionId}&from=${fromDate}&to=${toDate}${g}&threshold=${threshold}`;
    downloadCsv(url, `defaulters_${sectionId}_${fromDate}_to_${toDate}${grp ? `_grp_${grp}` : ""}_lt_${threshold}.csv`);
  }

  return (
    <div className="container page">
      <h1>Incharge — Defaulters & Exports</h1>
      <p className="badge">P/(P+A) below threshold • OD excluded from denominator</p>

      <div className="row" style={{ marginTop: 16, gap: 12 }}>
        <div>
          <label>Section<br/>
            <select
              className="input"
              value={sectionId}
              onChange={e => setSectionId(e.target.value ? Number(e.target.value) : "")}
            >
              <option value="">— choose —</option>
              {sections.map(s => (
                <option key={s.id} value={s.id}>{s.name} ({s.dept})</option>
              ))}
            </select>
          </label>
        </div>
        <div>
          <label>From<br/>
            <input className="input" type="date" value={fromDate} onChange={e => setFromDate(e.target.value)} />
          </label>
        </div>
        <div>
          <label>To<br/>
            <input className="input" type="date" value={toDate} onChange={e => setToDate(e.target.value)} />
          </label>
        </div>
        <div>
          <label>Group<br/>
            <select className="input" value={grp} onChange={e => setGrp((e.target.value as "A"|"B"|"") || "")}>
              <option value="">All</option>
              <option value="A">A only</option>
              <option value="B">B only</option>
            </select>
          </label>
        </div>
        <div>
          <label>Threshold (%)<br/>
            <input
              className="input"
              type="number"
              min={0}
              max={100}
              value={threshold}
              onChange={e => setThreshold(Number(e.target.value || 0))}
            />
          </label>
        </div>
        <div style={{ marginTop: 20, display: "flex", gap: 8 }}>
          <button className="btn" disabled={!sectionId} onClick={onExportConsolidated}>
            Export Consolidated CSV
          </button>
          <button className="btn ghost" disabled={!sectionId} onClick={onExportDefaulters}>
            Export Defaulters CSV
          </button>
        </div>
      </div>

      <hr/>

      {/* Defaulters table */}
      {!sectionId ? (
        <p>Select a section.</p>
      ) : defaultersLoading ? (
        <p>Loading…</p>
      ) : rows.length === 0 ? (
        <p>No defaulters under {threshold}% in this range.</p>
      ) : (
        <div className="card">
          <h3>Defaulters (&lt; {threshold}%){grp ? ` • Group ${grp}` : ""}</h3>
          <table className="table">
            <thead>
              <tr>
                <th>Roll</th>
                <th>Name</th>
                <th>Present</th>
                <th>Absent</th>
                <th>OD</th>
                <th>%</th>
              </tr>
            </thead>
            <tbody>
              {rows.map(r => (
                <tr key={r.student_id}>
                  <td>{r.roll_no}</td>
                  <td>{r.name}</td>
                  <td>{r.present}</td>
                  <td>{r.absent}</td>
                  <td>{r.od}</td>
                  <td>{r.attendance_pct}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Course-wise % chart */}
      {sectionId && (
        <div className="card" style={{ marginTop: 16 }}>
          <h3>Course-wise Attendance % {grp ? `• Group ${grp}` : ""}</h3>
          {courseLoading ? (
            <p>Loading…</p>
          ) : courseData.length ? (
            <div style={{ width: "100%", height: 320 }}>
              <ResponsiveContainer>
                <BarChart data={courseData as any[]}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="course_code" />
                  <YAxis domain={[0, 100]} />
                  <Tooltip />
                  <Bar dataKey="pct" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p>No data in this range.</p>
          )}
        </div>
      )}

      {/* Daily trend chart */}
      {sectionId && (
        <div className="card" style={{ marginTop: 16 }}>
          <h3>Daily Trend (P / (P+A)) {grp ? `• Group ${grp}` : ""}</h3>
          {dailyLoading ? (
            <p>Loading…</p>
          ) : dailyData.length ? (
            <div style={{ width: "100%", height: 320 }}>
              <ResponsiveContainer>
                <LineChart data={dailyData as any[]}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="date" />
                  <YAxis domain={[0, 100]} />
                  <Tooltip />
                  <Line dataKey="pct" />
                </LineChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p>No sessions in this range.</p>
          )}
        </div>
      )}
    </div>
  );
}
