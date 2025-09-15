// frontend/src/pages/Faculty.tsx
import { useEffect, useMemo, useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { API_URL, api } from "../api";
import type { SectionOut, SessionOut, RosterItemOut, BulkUpdate } from "../types";

function todayISO() {
  const d = new Date();
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

type AuditRow = {
  student_id: number;
  old_status: "P" | "A" | "OD" | null;
  new_status: "P" | "A" | "OD";
  marked_by: string;
  marked_at: string;
};

export default function Faculty() {
  const qc = useQueryClient();
  const [date, setDate] = useState(todayISO());
  const [sectionId, setSectionId] = useState<number | "">("");
  const [sessionId, setSessionId] = useState<number | "">("");
  const [markAllPresent, setMarkAllPresent] = useState(false);
  const [overrides, setOverrides] = useState<Map<number, "P" | "A" | "OD">>(new Map());
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string>("");

  // audit viewer state
  const [auditOpen, setAuditOpen] = useState(false);
  const [auditLoading, setAuditLoading] = useState(false);
  const [audit, setAudit] = useState<AuditRow[]>([]);

  // add student state
  const [showAdd, setShowAdd] = useState(false);
  const [newRoll, setNewRoll] = useState("");
  const [newName, setNewName] = useState("");
  const [addMsg, setAddMsg] = useState("");
  const [adding, setAdding] = useState(false);

  // fetch sections
  const sectionsQ = useQuery({
    queryKey: ["sections"],
    queryFn: api.listSections,
  });

  // fetch sessions when section/date selected
  const sessionsQ = useQuery({
    queryKey: ["sessions", sectionId, date],
    queryFn: () => api.listSessions(sectionId as number, date),
    enabled: !!sectionId,
  });

  // fetch roster when session chosen
  const rosterQ = useQuery({
    queryKey: ["roster", sessionId],
    queryFn: () => api.getRoster(sessionId as number),
    enabled: !!sessionId,
  });

  async function onAddStudent() {
    if (!sectionId) {
      setAddMsg("Choose a Section first.");
      return;
    }
    if (!newRoll.trim() || !newName.trim()) {
      setAddMsg("Enter roll & name.");
      return;
    }
    setAdding(true);
    setAddMsg("");
    try {
      await api.addStudent(newRoll.trim(), newName.trim(), Number(sectionId), true);
      setAddMsg("Student added ✔");
      setNewRoll("");
      setNewName("");
      // Refresh roster if a session is selected
      if (sessionId) qc.invalidateQueries({ queryKey: ["roster", sessionId] });
    } catch (e: any) {
      setAddMsg(e.message || String(e));
    } finally {
      setAdding(false);
    }
  }

  // whenever you change section/date, clear session/overrides
  useEffect(() => {
    setSessionId("");
    setOverrides(new Map());
    setMarkAllPresent(false);
    setMessage("");
    setAuditOpen(false);
    setAudit([]);
  }, [sectionId, date]);

  // when session changes, reset overrides & audit panel
  useEffect(() => {
    setOverrides(new Map());
    setMarkAllPresent(false);
    setMessage("");
    setAuditOpen(false);
    setAudit([]);
  }, [sessionId]);

  const mutation = useMutation({
    mutationFn: (body: { sid: number; mark_all_present: boolean; updates: BulkUpdate[] }) =>
      api.bulkMark(body.sid, {
        mark_all_present: body.mark_all_present,
        updates: body.updates,
      }),
    onSuccess: (res) => {
      setMessage(`Saved ✔  (created: ${res.created}, updated: ${res.updated})`);
      // refresh roster
      qc.invalidateQueries({ queryKey: ["roster", sessionId] });
      // clear local state
      setMarkAllPresent(false);
      setOverrides(new Map());
    },
    onError: (e: any) => setMessage(`Save failed: ${e.message || e}`),
    onSettled: () => setSaving(false),
  });

  const sections = sectionsQ.data || [];
  const sessions = sessionsQ.data || [];
  const roster = rosterQ.data || [];

  // compute displayed status per student: overrides > markAllPresent > existing mark
  const computedRoster = useMemo(() => {
    return roster.map((r) => {
      const override = overrides.get(r.student_id);
      let status: "P" | "A" | "OD" | null | undefined = override ?? r.status ?? null;
      if (markAllPresent && override === undefined) status = "P";
      return { ...r, _status: status as "P" | "A" | "OD" | null };
    });
  }, [roster, overrides, markAllPresent]);

  function setRowStatus(studentId: number, status: "P" | "A" | "OD") {
    setOverrides((prev) => {
      const m = new Map(prev);
      m.set(studentId, status);
      return m;
    });
  }

  function onMarkAllPresent() {
    setMarkAllPresent(true);
    setMessage(
      "Marked all as Present locally (not saved yet). You can override a few as Absent/OD and then Save."
    );
  }

  async function onGenerateSessionsForDate() {
    try {
      setMessage("Generating sessions…");
      const res = await api.generateSessions(date);
      setMessage(`Sessions for ${res.date}: created ${res.created_sessions}`);
      // refresh sessions dropdown for this section/date
      if (sectionId) qc.invalidateQueries({ queryKey: ["sessions", sectionId, date] });
    } catch (e: any) {
      setMessage(`Generate failed: ${e.message || e}`);
    }
  }

  async function downloadSessionCsv(sessionId: number) {
    const token = localStorage.getItem("token") || "";
    const res = await fetch(`${API_URL}/exports/session.csv?session_id=${sessionId}`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!res.ok) {
      alert(`Export failed: ${res.status}`);
      return;
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `session_${sessionId}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }

  async function loadAudit() {
    if (!sessionId) return;
    try {
      setAuditLoading(true);
      const token = localStorage.getItem("token") || "";
      const res = await fetch(`${API_URL}/sessions/${sessionId}/logs`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) throw new Error(await res.text());
      const rows = (await res.json()) as AuditRow[];
      setAudit(rows);
      setAuditOpen(true);
    } catch (e: any) {
      setMessage(`Audit load failed: ${e.message || e}`);
    } finally {
      setAuditLoading(false);
    }
  }

  function onSave() {
    if (!sessionId) return;
    setSaving(true);
    // Build updates array from overrides
    const updates: BulkUpdate[] = [];
    overrides.forEach((st, sid) => updates.push({ student_id: sid, status: st }));
    mutation.mutate({ sid: sessionId as number, mark_all_present: markAllPresent, updates });
  }

  const disabledSave = !sessionId || (overrides.size === 0 && !markAllPresent) || saving;

  return (
    <div className="container page">
      <h1>Smart Attendance — Faculty</h1>
      <p className="badge">MVP • Quick Mark</p>

      <div className="row" style={{ marginTop: 16, gap: 12, alignItems: "end" }}>
        <div>
          <label>
            Date
            <br />
            <input className="input" type="date" value={date} onChange={(e) => setDate(e.target.value)} />
          </label>
        </div>
        <div>
          <button className="btn ghost" onClick={onGenerateSessionsForDate}>
            Generate Sessions for Date
          </button>
        </div>
        <div>
          <label>
            Section
            <br />
            <select
              className="input"
              value={sectionId}
              onChange={(e) => setSectionId(e.target.value ? Number(e.target.value) : "")}
            >
              <option value="">— choose —</option>
              {sections.map((s: SectionOut) => (
                <option key={s.id} value={s.id}>
                  {s.name} ({s.dept})
                </option>
              ))}
            </select>
          </label>
        </div>
        <div>
          <label>
            Session
            <br />
            <select
              className="input"
              value={sessionId}
              onChange={(e) => setSessionId(e.target.value ? Number(e.target.value) : "")}
              disabled={!sectionId}
            >
              <option value="">— choose —</option>
              {(sessions || []).map((s: SessionOut) => (
                <option key={s.id} value={s.id}>
                  #{s.id} • {s.date} • grp {s.grp}
                </option>
              ))}
            </select>
          </label>
          <div className="row" style={{ marginTop: 8, gap: 8 }}>
            <button className="btn" disabled={!sessionId} onClick={() => downloadSessionCsv(sessionId as number)}>
              Export CSV
            </button>
            <button className="btn ghost" disabled={!sessionId || auditLoading} onClick={loadAudit}>
              {auditLoading ? "Loading Audit…" : "View Audit"}
            </button>
          </div>
        </div>
      </div>

      {/* Add Student panel */}
      <div className="row" style={{ marginTop: 8 }}>
        <button className="btn" disabled={!sectionId} onClick={() => setShowAdd((v) => !v)}>
          {showAdd ? "Close Add Student" : "Add Student"}
        </button>
      </div>

      {showAdd && (
        <div className="card" style={{ marginTop: 8 }}>
          <div className="row" style={{ gap: 12 }}>
            <label>
              Roll No
              <br />
              <input
                className="input"
                value={newRoll}
                onChange={(e) => setNewRoll(e.target.value)}
                placeholder="e.g. S023"
              />
            </label>
            <label>
              Full Name
              <br />
              <input
                className="input"
                value={newName}
                onChange={(e) => setNewName(e.target.value)}
                placeholder="Student Name"
              />
            </label>
            <div style={{ alignSelf: "end" }}>
              <button className="btn primary" onClick={onAddStudent} disabled={!sectionId || adding}>
                {adding ? "Adding…" : "Create"}
              </button>
            </div>
            {addMsg && (
              <div
                className={`badge ${
                  addMsg.includes("✔") ? "success" : addMsg.toLowerCase().includes("enter") || addMsg.toLowerCase().includes("choose") ? "warn" : "danger"
                }`}
                style={{ alignSelf: "end" }}
              >
                {addMsg}
              </div>
            )}
          </div>
          <p className="muted" style={{ marginTop: 8 }}>
            New student will be auto-enrolled into all courses scheduled for this section so they appear in rosters
            immediately.
          </p>
        </div>
      )}

      <hr />

      {!sessionId ? (
        <p>Select a Section + Session to begin.</p>
      ) : rosterQ.isLoading ? (
        <p>Loading roster…</p>
      ) : computedRoster.length === 0 ? (
        <p>No students enrolled for this session.</p>
      ) : (
        <>
          <div className="row" style={{ marginBottom: 8, gap: 8 }}>
            <button className="btn ghost" onClick={onMarkAllPresent} disabled={saving}>
              Mark all Present
            </button>
            <button className="btn primary" onClick={onSave} disabled={disabledSave}>
              {saving ? "Saving…" : "Save"}
            </button>
            {message && <span style={{ marginLeft: 12 }}>{message}</span>}
          </div>

          <table className="table">
            <thead>
              <tr>
                <th style={{ width: 120 }}>Roll</th>
                <th>Name</th>
                <th style={{ width: 260 }}>Status</th>
              </tr>
            </thead>
            <tbody>
              {computedRoster.map((r: RosterItemOut & { _status: "P" | "A" | "OD" | null }) => (
                <tr key={r.student_id}>
                  <td>{r.roll_no}</td>
                  <td>{r.name}</td>
                  <td>
                    <div className="row" style={{ gap: 12 }}>
                      <label>
                        <input
                          type="radio"
                          name={`st-${r.student_id}`}
                          checked={r._status === "P"}
                          onChange={() => setRowStatus(r.student_id, "P")}
                        />{" "}
                        P
                      </label>
                      <label>
                        <input
                          type="radio"
                          name={`st-${r.student_id}`}
                          checked={r._status === "A"}
                          onChange={() => setRowStatus(r.student_id, "A")}
                        />{" "}
                        A
                      </label>
                      <label>
                        <input
                          type="radio"
                          name={`st-${r.student_id}`}
                          checked={r._status === "OD"}
                          onChange={() => setRowStatus(r.student_id, "OD")}
                        />{" "}
                        OD
                      </label>
                      {r.mark_id ? <span className="badge">saved</span> : <span className="badge">new</span>}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}

      {/* Audit viewer */}
      {auditOpen && (
        <div className="card" style={{ marginTop: 12 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <h3>Audit trail — session #{sessionId}</h3>
            <button className="btn" onClick={() => setAuditOpen(false)}>
              Close
            </button>
          </div>
          {audit.length === 0 ? (
            <p>No changes yet.</p>
          ) : (
            <table className="table">
              <thead>
                <tr>
                  <th>Student ID</th>
                  <th>Old</th>
                  <th>New</th>
                  <th>By</th>
                  <th>At</th>
                </tr>
              </thead>
              <tbody>
                {audit.map((r, i) => (
                  <tr key={i}>
                    <td>{r.student_id}</td>
                    <td>{r.old_status ?? ""}</td>
                    <td>{r.new_status}</td>
                    <td>{r.marked_by}</td>
                    <td>{r.marked_at}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}
    </div>
  );
}
