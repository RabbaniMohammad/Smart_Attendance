import React from "react";
import ReactDOM from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { createBrowserRouter, RouterProvider, Link } from "react-router-dom";
import Faculty from "./pages/Faculty";
import Student from "./pages/Student";
import Incharge from "./pages/Incharge";
import Hod from "./pages/Hod";
import Principal from "./pages/Principal";
import Enrollments from "./pages/Enrollments";
import Timetable from "./pages/Timetable";
import Login from "./pages/Login";
import Signup from "./pages/Signup";
import "./index.css";
import { getRole, logout } from "./api";
import { RequireRole } from "./auth";

const qc = new QueryClient();

function Nav() {
  const role = getRole();
  return (
    <nav style={{ padding: 12, borderBottom: "1px solid #eee", display: "flex", gap: 12 }}>
      {!role && <Link to="/login" className="btn ghost">Login</Link>}
      {role === "faculty" && <Link to="/faculty" className="btn ghost">Faculty</Link>}
      {role === "student" && <Link to="/student" className="btn ghost">Student</Link>}
      {(role === "incharge" || role === "hod") && <Link to="/timetable" className="btn ghost">Timetable</Link>}
      {(role === "incharge" || role === "hod") && <Link to="/enrollments" className="btn ghost">Enrollments</Link>}
      {(role === "incharge" || role === "hod" || role === "principal") && <Link to="/incharge" className="btn ghost">Incharge</Link>}
      {role === "hod" && <Link to="/hod" className="btn ghost">HoD</Link>}
      {role === "principal" && <Link to="/principal" className="btn ghost">Principal</Link>}
      {role && <button className="btn" onClick={() => { logout(); window.location.href = "/login"; }}>Logout ({role})</button>}
      {!role && <Link to="/signup" className="btn ghost">Sign up</Link>}
    </nav>
  );
}

const Layout = ({ children }: any) => (<div><Nav />{children}</div>);

const router = createBrowserRouter([
  { path: "/", element: <Layout><Login/></Layout> },
  { path: "/login", element: <Layout><Login/></Layout> },
  { path: "/faculty", element: <Layout><Faculty/></Layout> },
  { path: "/student", element: <Layout><Student/></Layout> },
  { path: "/incharge", element: <Layout><Incharge/></Layout> },
  { path: "/hod", element: <Layout><Hod/></Layout> },
  { path: "/principal", element: <Layout><Principal/></Layout> },
  { path: "/timetable", element: <Layout><Timetable/></Layout> },
  { path: "/enrollments", element: <Layout><Enrollments/></Layout> },
  { path: "/signup", element: <Layout><Signup/></Layout> },
  { path: "/student", element: <RequireRole allow={["student"]}><Layout><Student/></Layout></RequireRole> },
  { path: "/faculty", element: <RequireRole allow={["faculty"]}><Layout><Faculty/></Layout></RequireRole> },
  { path: "/incharge", element: <RequireRole allow={["incharge","hod","principal"]}><Layout><Incharge/></Layout></RequireRole> },
]);

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <QueryClientProvider client={qc}>
      <RouterProvider router={router} />
    </QueryClientProvider>
  </React.StrictMode>
);
