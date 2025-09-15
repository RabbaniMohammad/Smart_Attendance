import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "../api";
import type { StudentSummary } from "../types";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from "recharts";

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

export default function StudentPage() {
  const [fromDate, setFromDate] = useState(firstOfMonthISO());
  const [toDate, setToDate] = useState(todayISO());

  // Fetch ONLY the current student's summary (server authorizes by token)
  const summaryQ = useQuery({
    queryKey: ["mySummary", fromDate, toDate],
    queryFn: () => api.mySummary(fromDate, toDate),
  });

  const summary = summaryQ.data as StudentSummary | undefined;

  // Compute overall % locally: P / (P + A) * 100
  const totP = summary?.totals?.present ?? 0;
  const totA = summary?.totals?.absent ?? 0;
  const totOD = summary?.totals?.od ?? 0;
  const denom = totP + totA;
  const totalPct = denom > 0 ? Number(((totP / denom) * 100).toFixed(2)) : 0;

  const byCourse = (summary?.by_course ?? []).map((c) => ({
    course: c.course_code,
    pct: c.attendance_pct,
  }));

  return (
    <div className="container page">
      <h1>My Attendance</h1>
      <p className="badge">You’re viewing your own report only • OD excluded from denominator</p>

      <div className="row" style={{ marginTop: 16 }}>
        <div>
          <label>From<br/>
            <input className="input" type="date" value={fromDate} onChange={e=>setFromDate(e.target.value)} />
          </label>
        </div>
        <div>
          <label>To<br/>
            <input className="input" type="date" value={toDate} onChange={e=>setToDate(e.target.value)} />
          </label>
        </div>
      </div>

      <hr/>

      {summaryQ.isLoading ? (
        <p>Loading summary…</p>
      ) : summaryQ.isError ? (
        <p style={{color:"#b00020"}}>Failed to load. {String((summaryQ.error as any)?.message || summaryQ.error)}</p>
      ) : !summary ? (
        <p>No data.</p>
      ) : (
        <>
          <h3>{summary.roll_no} — {summary.name}</h3>
          <p>
            From <b>{summary.from_date}</b> to <b>{summary.to_date}</b>
          </p>

          <div className="card" style={{ marginTop: 12 }}>
            <h3>Overall</h3>
            <p>
              <strong>Total %:</strong> {totalPct}% &nbsp;
              <span className="badge">P {totP}</span> &nbsp;
              <span className="badge">A {totA}</span> &nbsp;
              <span className="badge">OD {totOD}</span> &nbsp;
              <span className="badge">Denom (P+A) {denom}</span>
            </p>
          </div>

          <div className="card" style={{ marginTop: 12 }}>
            <h3>By Course (%)</h3>
            <div style={{ width: "100%", height: 300 }}>
              <ResponsiveContainer>
                <BarChart data={byCourse}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="course" />
                  <YAxis domain={[0, 100]} />
                  <Tooltip />
                  <Bar dataKey="pct" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="card" style={{ marginTop: 12 }}>
            <h3>Details</h3>
            <table className="table">
              <thead>
                <tr>
                  <th>Course</th>
                  <th>Present</th>
                  <th>Absent</th>
                  <th>OD</th>
                  <th>% (P / (P+A))</th>
                </tr>
              </thead>
              <tbody>
                {summary.by_course.map(c => (
                  <tr key={c.course_id}>
                    <td>{c.course_code} — {c.course_name}</td>
                    <td>{c.present}</td>
                    <td>{c.absent}</td>
                    <td>{c.od}</td>
                    <td>{c.attendance_pct}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
