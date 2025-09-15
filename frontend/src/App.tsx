// frontend/src/App.tsx
import { useEffect, useState } from "react";

function App() {
  const [msg, setMsg] = useState("…pinging API");

  useEffect(() => {
    const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";
    console.log("API_URL =", API_URL);
    fetch(`${API_URL}/health`)
      .then((r) => r.json())
      .then((d) => setMsg(`API: ${d.status}`))
      .catch((e) => {
        console.error(e);
        setMsg("API: unreachable");
      });
  }, []);

  return (
    <div style={{ padding: 24, fontFamily: "system-ui" }}>
      <h1>Smart Attendance (MVP)</h1>
      <p>{msg}</p>
    </div>
  );
}

export default App;
