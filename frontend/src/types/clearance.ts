import type { ClearanceStatus } from "../components/StatusBadge";

export type OfficeDecision = {
  id: number;
  office_code: string;
  office_name: string;
  status: ClearanceStatus;
  hold_reason: string;
  updated_at: string;
};

export type ClearanceEvent = {
  id: number;
  office_code: string;
  office_name: string;
  previous_status: ClearanceStatus;
  new_status: ClearanceStatus;
  hold_reason: string;
  actor_name: string;
  created_at: string;
};

export type SkippedHoliday = {
  date: string;
  name: string;
};

export type ClearanceDeadline = {
  id: number;
  name: string;
  start_date: string;
  working_days: number;
  deadline_date: string;
  holidays_available: boolean;
  warning: string;
  updated_at: string;
  holidays_skipped?: SkippedHoliday[];
};

export type HolidayItem = {
  date: string;
  local_name: string;
  name: string;
};

export type HolidayResponse = {
  year: number;
  country: string;
  available: boolean;
  warning: string;
  holidays: HolidayItem[];
};

export type StudentAffairsEntry = {
  id: number;
  student_id: string;
  full_name: string;
  requirement_type: string;
  description: string;
  status: ClearanceStatus;
  created_by: string;
  created_at: string;
};

export type ClearanceStudent = {
  student: {
    id: number;
    student_id: string;
    full_name: string;
    program: string;
    year_level: string;
    source: "SAMPLE" | "REGISTRAR";
  };
  overall_status: ClearanceStatus;
  offices: OfficeDecision[];
  history?: ClearanceEvent[];
  deadline?: ClearanceDeadline | null;
};

export type ClearanceSummary = {
  cleared: number;
  hold: number;
  pending: number;
};

export type ClearanceList = {
  count: number;
  page: number;
  page_size: number;
  summary: ClearanceSummary;
  results: ClearanceStudent[];
};

export type ClearanceSlip = {
  student_id: string;
  full_name: string;
  program: string;
  year_level: string;
  overall_status: ClearanceStatus;
  issued_at: string;
  offices: { office_code: string; office_name: string; status: ClearanceStatus }[];
  qr_text: string;
};

export type SlipVerification = {
  student_id: string;
  full_name: string;
  program: string;
  overall_status: ClearanceStatus;
  issued_at: string;
};
