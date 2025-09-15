import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "../api";
import type { CourseAgg, TotalsAgg } from "../types";

function firstOfMonthISO(){const d=new Date();d.setDate(1);const p=(n:number)=>String(n).padStart(2,"0");return `${d.getFullYear()}-${p(d.getMonth()+1)}-${p(d.getDate())}`;}
function todayISO(){const d=new Date();const p=(n:number)=>String(n).padStart(2,"0");return `${d.getFullYear()}-${p(d.getMonth()+1)}-${p(d.getDate())}`;}

export default function HodPage(){
  const [dept,setDept]=useState<string>("");
  const [fromDate,setFrom]=useState(firstOfMonthISO());
  const [toDate,setTo]=useState(todayISO());

  const deptsQ = useQuery({ queryKey:["depts"], queryFn: api.departments });
  const dataQ = useQuery({
    queryKey:["deptSummary",dept,fromDate,toDate],
    queryFn:()=>api.departmentSummary(dept,fromDate,toDate),
    enabled: !!dept
  });

  const depts = deptsQ.data || [];
  const totals: TotalsAgg | undefined = dataQ.data?.totals;
  const rows: CourseAgg[] = dataQ.data?.by_course || [];
  const csvUrl = dept ? api.departmentCsvUrl(dept, fromDate, toDate) : "#";

  return (
    <div className="container page">
      <h1>HoD — Department Summary</h1>
      <div className="row" style={{marginTop:16}}>
        <div>
          <label>Department<br/>
            <select className="input" value={dept} onChange={e=>setDept(e.target.value)}>
              <option value="">— choose —</option>
              {depts.map((d:string)=><option key={d} value={d}>{d}</option>)}
            </select>
          </label>
        </div>
        <div><label>From<br/><input className="input" type="date" value={fromDate} onChange={e=>setFrom(e.target.value)} /></label></div>
        <div><label>To<br/><input className="input" type="date" value={toDate} onChange={e=>setTo(e.target.value)} /></label></div>
        <div style={{marginTop:20}}>
          <a className="btn" href={csvUrl} target="_blank" rel="noreferrer" onClick={e=>!dept && e.preventDefault()}>Export CSV</a>
        </div>
      </div>

      <hr/>
      {!dept ? <p>Select a department.</p> :
        dataQ.isLoading ? <p>Loading…</p> :
        <>
          {totals && (
            <p><strong>Total %:</strong> {totals.attendance_pct}% &nbsp;
              <span className="badge">P {totals.present}</span> &nbsp;
              <span className="badge">A {totals.absent}</span> &nbsp;
              <span className="badge">OD {totals.od}</span>
            </p>
          )}
          <table className="table">
            <thead><tr><th>Course</th><th>P</th><th>A</th><th>OD</th><th>%</th></tr></thead>
            <tbody>
              {rows.map(c=>(
                <tr key={c.course_id}>
                  <td>{c.course_code} — {c.course_name}</td>
                  <td>{c.present}</td><td>{c.absent}</td><td>{c.od}</td><td>{c.attendance_pct}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      }
    </div>
  );
}
