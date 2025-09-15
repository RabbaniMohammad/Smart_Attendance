// frontend/src/api.ts
import type {
  SectionOut, SessionOut, RosterItemOut,
  BulkMarkRequest, BulkMarkResult, StudentOut, StudentSummary, DefaulterItem,
  CourseAgg, DeptAgg, TotalsAgg
} from "./types";

export const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

function getToken() {
  return localStorage.getItem("token") || "";
}
export function getRole() {
  return localStorage.getItem("role") || "";
}
export function logout() {
  localStorage.removeItem("token");
  localStorage.removeItem("role");
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers || {});
  if (!headers.has("Content-Type") && !(init.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const res = await fetch(`${API_URL}${path}`, { ...init, headers });
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}: ${await res.text()}`);
  return (await res.json()) as T;
}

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

export const api = {
  listSections: () => request<SectionOut[]>("/sections"),

  listSessions: (sectionId: number, date: string) =>
    request<SessionOut[]>(`/sections/${sectionId}/sessions?date_str=${encodeURIComponent(date)}`),

  getRoster: (sessionId: number) =>
    request<RosterItemOut[]>(`/sessions/${sessionId}/roster`),

  bulkMark: (sessionId: number, body: BulkMarkRequest) =>
    request<BulkMarkResult>(`/sessions/${sessionId}/marks/bulk`, {
      method: "POST",
      body: JSON.stringify(body),
    }),

  listStudents: (sectionId?: number) =>
    request<StudentOut[]>(sectionId ? `/students?section_id=${sectionId}` : `/students`),

  studentSummary: (studentId: number, frm: string, to: string) =>
    request<StudentSummary>(`/students/${studentId}/summary?frm=${frm}&to=${to}`),

  // optional grp
  defaulters: (sectionId: number, frm: string, to: string, threshold: number, grp?: "A" | "B") =>
    request<DefaulterItem[]>(
      `/incharge/defaulters?section_id=${sectionId}&frm=${frm}&to=${to}&threshold=${threshold}${grp ? `&grp=${grp}` : ""}`
    ),

  // optional grp
  defaultersCsvUrl: (sectionId: number, frm: string, to: string, threshold: number, grp?: "A" | "B") =>
    `${API_URL}/incharge/defaulters.csv?section_id=${sectionId}&frm=${frm}&to=${to}&threshold=${threshold}${grp ? `&grp=${grp}` : ""}`,

  departments: () => request<string[]>("/analytics/departments"),

  sectionSummary: (sectionId: number, frm: string, to: string) =>
    request<{ totals: TotalsAgg; by_course: CourseAgg[] }>(`/analytics/section?section_id=${sectionId}&frm=${frm}&to=${to}`),

  departmentSummary: (dept: string, frm: string, to: string) =>
    request<{ dept: string; totals: TotalsAgg; by_course: CourseAgg[] }>(`/analytics/department?dept=${encodeURIComponent(dept)}&frm=${frm}&to=${to}`),

  institutionSummary: (frm: string, to: string) =>
    request<{ totals: TotalsAgg; by_dept: DeptAgg[] }>(`/analytics/institution?frm=${frm}&to=${to}`),

  departmentCsvUrl: (dept: string, frm: string, to: string) =>
    `${API_URL}/analytics/department.csv?dept=${encodeURIComponent(dept)}&frm=${frm}&to=${to}`,

  institutionCsvUrl: (frm: string, to: string) =>
    `${API_URL}/analytics/institution.csv?frm=${frm}&to=${to}`,

  // ⬇⬇⬇ UPDATED: include Authorization header for FormData uploads
  importTimetable: async (file: File) => {
    const fd = new FormData();
    fd.append("csv_file", file);

    const headers = new Headers();
    const token = getToken();
    if (token) headers.set("Authorization", `Bearer ${token}`);

    const res = await fetch(`${API_URL}/timetable/import`, { method: "POST", body: fd, headers });
    if (!res.ok) throw new Error(`${res.status} ${res.statusText}: ${await res.text()}`);
    return res.json() as Promise<{
      created: { courses: number; sections: number; slots: number; today_sessions: number };
    }>;
  },

  generateSessions: (dateISO?: string) =>
    request<{ date: string; created_sessions: number }>(
      `/admin/generate_sessions${dateISO ? `?date=${dateISO}` : ""}`,
      { method: "POST" }
    ),

  // ⬇⬇⬇ UPDATED: include Authorization header for FormData uploads
  importEnrollments: async (file: File) => {
    const fd = new FormData();
    fd.append("csv_file", file);

    const headers = new Headers();
    const token = getToken();
    if (token) headers.set("Authorization", `Bearer ${token}`);

    const res = await fetch(`${API_URL}/enrollments/import`, { method: "POST", body: fd, headers });
    if (!res.ok) throw new Error(`${res.status} ${res.statusText}: ${await res.text()}`);
    return res.json() as Promise<{
      created: { students: number; sections: number; courses: number; enrollments: number },
      skipped_rows: number
    }>;
  },

  login: (username: string, password: string) =>
    request<{ access_token: string; token_type: string; role: string }>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    }),

  signup: (payload: { username: string; password: string; full_name?: string; role: "student"|"faculty"; student_roll_no?: string }) =>
    request<{ access_token: string; role: string }>("/auth/signup", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  // Typed to StudentSummary
  mySummary: (from: string, to: string) =>
    request<StudentSummary>(`/students/me/summary?from=${encodeURIComponent(from)}&to=${encodeURIComponent(to)}`),

  // Typed arrays for analytics
  sectionCoursePct: (sectionId:number, from:string, to:string, grp?: "A"|"B") =>
    request<CoursePct[]>(
      `/analytics/section/course_pct?section_id=${sectionId}&from=${from}&to=${to}${grp?`&grp=${grp}`:""}`
    ),

  sectionDailyTrend: (sectionId:number, from:string, to:string, grp?: "A"|"B") =>
    request<DailyPoint[]>(
      `/analytics/section/daily?section_id=${sectionId}&from=${from}&to=${to}${grp?`&grp=${grp}`:""}`
    ),

  addStudent: (roll_no: string, name: string, section_id: number, enroll = true) =>
    request<StudentOut>("/students", {
      method: "POST",
      body: JSON.stringify({ roll_no, name, section_id, enroll }),
    }),
};
