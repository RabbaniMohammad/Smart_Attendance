import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "../api";
import type { DeptAgg, TotalsAgg } from "../types";

function firstOfMonthISO(){const d=new Date();d.setDate(1);const p=(n:number)=>String(n).padStart(2,"0");return `${d.getFullYear()}-${p(d.getMonth()+1)}-${p(d.getDate())}`;}
function todayISO(){const d=new Date();const p=(n:number)=>String(n).padStart(2,"0");return `${d.getFullYear()}-${p(d.getMonth()+1)}-${p(d.getDate())}`;}

export default function PrincipalPage(){
  const [fromDate,setFrom]=useState(firstOfMonthISO());
  const [toDate,setTo]=useState(todayISO());

  const dataQ = useQuery({
    queryKey:["institution",fromDate,toDate],
    queryFn:()=>api.institutionSummary(fromDate,toDate)
  });

  const totals: TotalsAgg | undefined = dataQ.data?.totals;
  const rows: DeptAgg[] = dataQ.data?.by_dept || [];
  const csvUrl = api.institutionCsvUrl(fromDate, toDate);

  return (
    <div className="container page">
      <h1>Principal — Institution Summary</h1>
      <div className="row" style={{marginTop:16}}>
        <div><label>From<br/><input className="input" type="date" value={fromDate} onChange={e=>setFrom(e.target.value)} /></label></div>
        <div><label>To<br/><input className="input" type="date" value={toDate} onChange={e=>setTo(e.target.value)} /></label></div>
        <div style={{marginTop:20}}>
          <a className="btn" href={csvUrl} target="_blank" rel="noreferrer">Export CSV</a>
        </div>
      </div>

      <hr/>
      {dataQ.isLoading ? <p>Loading…</p> :
        <>
          {totals && (
            <p><strong>Total %:</strong> {totals.attendance_pct}% &nbsp;
              <span className="badge">P {totals.present}</span> &nbsp;
              <span className="badge">A {totals.absent}</span> &nbsp;
              <span className="badge">OD {totals.od}</span>
            </p>
          )}
          <table className="table">
            <thead><tr><th>Department</th><th>P</th><th>A</th><th>OD</th><th>%</th></tr></thead>
            <tbody>
              {rows.map((d,i)=>(
                <tr key={i}>
                  <td>{d.dept}</td><td>{d.present}</td><td>{d.absent}</td><td>{d.od}</td><td>{d.attendance_pct}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      }
    </div>
  );
}
