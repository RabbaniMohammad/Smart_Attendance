import { useEffect, useState } from "react";

function App() {
  const [msg, setMsg] = useState("…pinging API");
  useEffect(() => {
    fetch(import.meta.env.VITE_API_URL + "/health")
      .then(r => r.json())
      .then(d => setMsg(`API: ${d.status}`))
      .catch(() => setMsg("API: unreachable"));
  }, []);
  return (
    <div style={{padding: 24, fontFamily: "system-ui"}}>
      <h1>Smart Attendance (MVP)</h1>
      <p>{msg}</p>
    </div>
  );
}
export default App;
