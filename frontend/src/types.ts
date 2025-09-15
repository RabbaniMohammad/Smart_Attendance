// frontend/src/types.ts
export type SectionOut = {
  id: number;
  name: string;
  dept: string;
};

export type SessionOut = {
  id: number;
  course_id: number;
  section_id: number;
  slot_id: number;
  date: string; // YYYY-MM-DD
  grp: string;
};

export type RosterItemOut = {
  student_id: number;
  roll_no: string;
  name: string;
  mark_id?: number | null;
  status?: "P" | "A" | "OD" | null;
};

export type BulkUpdate = {
  student_id: number;
  status: "P" | "A" | "OD";
};

export type BulkMarkRequest = {
  mark_all_present: boolean;
  updates: BulkUpdate[];
};

export type BulkMarkResult = {
  created: number;
  updated: number;
};


export type StudentOut = { id: number; roll_no: string; name: string };

export type StudentCourseSummary = {
  course_id: number;
  course_code: string;
  course_name: string;
  present: number;
  absent: number;
  od: number;
  attendance_pct: number;
};

export type StudentSummary = {
  student_id: number;
  roll_no: string;
  name: string;
  from_date: string;
  to_date: string;
  totals: { present: number; absent: number; od: number; attendance_pct: number };
  by_course: StudentCourseSummary[];
};

export type DefaulterItem = {
  student_id: number;
  roll_no: string;
  name: string;
  present: number;
  absent: number;
  od: number;
  attendance_pct: number;
};

export type CourseAgg = {
  course_id: number;
  course_code: string;
  course_name: string;
  present: number;
  absent: number;
  od: number;
  attendance_pct: number;
};
export type DeptAgg = {
  dept: string;
  present: number;
  absent: number;
  od: number;
  attendance_pct: number;
};
export type TotalsAgg = {
  present: number;
  absent: number;
  od: number;
  attendance_pct: number;
};