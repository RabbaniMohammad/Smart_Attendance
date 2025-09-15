import { useState } from "react";
import { api } from "../api";

export default function LoginPage() {
  const [u, setU] = useState("faculty1");
  const [p, setP] = useState("pass123");
  const [showPwd, setShowPwd] = useState(false);
  const [loading, setLoading] = useState(false);
  const [msg, setMsg] = useState("");

  function roleHome(role: string) {
    if (role === "faculty") return "/faculty";
    if (role === "incharge") return "/incharge";
    if (role === "hod") return "/hod";
    if (role === "principal") return "/principal";
    return "/student";
  }

  async function onLogin(e?: React.FormEvent) {
    e?.preventDefault();
    setMsg("");
    setLoading(true);
    try {
      const res = await api.login(u.trim(), p);
      localStorage.setItem("token", res.access_token);
      localStorage.setItem("role", res.role);
      setMsg(`Signed in as ${res.role}`);
      window.location.href = roleHome(res.role);
    } catch (e: any) {
      setMsg(e.message || String(e));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="container page" style={{ minHeight: "80dvh", display: "grid", placeItems: "center" }}>
      <div className="card" style={{ width: "100%", maxWidth: 520 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 6 }}>
          <span className="badge">Smart Attendance</span>
        </div>
        <h1 style={{ marginTop: 0, marginBottom: 4 }}>Sign in</h1>
        <p className="muted" style={{ marginTop: 0 }}>Welcome back. Enter your account details.</p>

        <form onSubmit={onLogin} className="slide-up" style={{ display: "grid", gap: 12, marginTop: 8 }}>
          <label>
            Username
            <input
              className="input"
              placeholder="username"
              value={u}
              onChange={(e) => setU(e.target.value)}
              autoComplete="username"
              required
            />
          </label>

          <label>
            Password
            <div style={{ position: "relative" }}>
              <input
                className="input"
                placeholder="password"
                type={showPwd ? "text" : "password"}
                value={p}
                onChange={(e) => setP(e.target.value)}
                autoComplete="current-password"
                required
                style={{ paddingRight: 90 }}
              />
              <button
                type="button"
                className="btn pill"
                onClick={() => setShowPwd((s) => !s)}
                style={{ position: "absolute", right: 6, top: 6 }}
              >
                {showPwd ? "Hide" : "Show"}
              </button>
            </div>
          </label>

          {msg && (
            <div className={`badge ${msg.toLowerCase().includes("fail") || msg.toLowerCase().includes("error") ? "danger" : "success"}`}>
              {msg}
            </div>
          )}

          <button className="btn primary" type="submit" disabled={loading}>
            {loading ? "Signing in…" : "Login"}
          </button>
        </form>

        <hr />
        <p className="muted" style={{ marginTop: 8, marginBottom: 0, fontSize: 13 }}>
          <strong>Demo users</strong> (pwd <code>pass123</code>):{" "}
          <code>faculty1</code>, <code>incharge1</code>, <code>hod1</code>, <code>principal1</code>, <code>student1</code>
        </p>
      </div>
    </div>
  );
}
