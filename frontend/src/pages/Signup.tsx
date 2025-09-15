import { useState } from "react";
import { api } from "../api";

type Role = "student" | "faculty";

export default function Signup() {
  const [role, setRole] = useState<Role>("student");
  const [username, setU] = useState("");
  const [password, setP] = useState("");
  const [showPwd, setShowPwd] = useState(false);
  const [fullName, setF] = useState("");
  const [roll, setRoll] = useState(""); // required for students
  const [loading, setLoading] = useState(false);
  const [msg, setMsg] = useState("");

  async function onSubmit(e?: React.FormEvent) {
    e?.preventDefault();
    setMsg("");
    setLoading(true);
    try {
      const res = await api.signup({
        username: username.trim(),
        password,
        full_name: fullName.trim() || undefined,
        role,
        student_roll_no: role === "student" ? roll.trim() : undefined,
      });
      localStorage.setItem("token", res.access_token);
      localStorage.setItem("role", res.role);
      setMsg("Account created!");
      window.location.href = role === "student" ? "/student" : "/faculty";
    } catch (e: any) {
      setMsg(e.message || String(e));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="container page" style={{ minHeight: "80dvh", display: "grid", placeItems: "center" }}>
      <div className="card" style={{ width: "100%", maxWidth: 640 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 6 }}>
          <span className="badge">Create Account</span>
        </div>
        <h1 style={{ marginTop: 0, marginBottom: 4 }}>Sign up</h1>
        <p className="muted" style={{ marginTop: 0 }}>Quickly create a student or faculty account.</p>

        <form onSubmit={onSubmit} className="slide-up" style={{ display: "grid", gap: 12, gridTemplateColumns: "1fr 1fr" }}>
          <label>
            Role
            <select className="input" value={role} onChange={(e) => setRole(e.target.value as Role)}>
              <option value="student">Student</option>
              <option value="faculty">Faculty</option>
            </select>
          </label>

          <label>
            Username {role === "student" ? <span className="muted">(recommend roll no)</span> : null}
            <input
              className="input"
              value={username}
              onChange={(e) => setU(e.target.value)}
              placeholder={role === "student" ? "e.g. S001" : "username"}
              required
            />
          </label>

          <label>
            Full name
            <input className="input" value={fullName} onChange={(e) => setF(e.target.value)} placeholder="Your name" />
          </label>

          {role === "student" ? (
            <label>
              Student Roll No
              <input className="input" value={roll} onChange={(e) => setRoll(e.target.value)} placeholder="S001" required />
            </label>
          ) : (
            <div />
          )}

          <label style={{ gridColumn: "1 / 3" }}>
            Password
            <div style={{ position: "relative" }}>
              <input
                className="input"
                type={showPwd ? "text" : "password"}
                value={password}
                onChange={(e) => setP(e.target.value)}
                placeholder="••••••••"
                autoComplete="new-password"
                required
                style={{ paddingRight: 90 }}
              />
              <button
                type="button"
                className="btn pill"
                onClick={() => setShowPwd((v) => !v)}
                style={{ position: "absolute", right: 6, top: 6 }}
              >
                {showPwd ? "Hide" : "Show"}
              </button>
            </div>
          </label>

          {msg && (
            <div className={`badge ${msg.toLowerCase().includes("fail") || msg.toLowerCase().includes("error") ? "danger" : "success"}`} style={{ gridColumn: "1 / 3" }}>
              {msg}
            </div>
          )}

          <div style={{ display: "flex", gap: 8, gridColumn: "1 / 3" }}>
            <button className="btn primary" type="submit" disabled={loading}>
              {loading ? "Creating…" : "Sign up"}
            </button>
            <a className="btn" href="/login">Back to sign in</a>
          </div>
        </form>
      </div>
    </div>
  );
}
