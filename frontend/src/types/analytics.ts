import type { ClearanceStatus } from "../components/StatusBadge";

export type OfficeStat = {
  office_code: string;
  office_name: string;
  cleared: number;
  pending: number;
  hold: number;
  total: number;
  completion_rate: number;
};

export type AttentionRow = {
  student_id: string;
  full_name: string;
  office_name: string;
  status: ClearanceStatus;
  hold_reason: string;
  updated_at: string;
};

export type AnalyticsActivity = {
  id: number;
  student_id: string;
  full_name: string;
  office_name: string;
  action: string;
  previous_status: ClearanceStatus;
  new_status: ClearanceStatus;
  created_at: string;
};

export type AnalyticsResponse = {
  summary: {
    students: number;
    cleared: number;
    pending: number;
    hold: number;
    completion_rate: number;
    offices: number;
  };
  offices: OfficeStat[];
  trend: { date: string; cleared: number }[];
  activities: {
    count: number;
    page: number;
    page_size: number;
    results: AnalyticsActivity[];
  };
  attention: {
    hold: AttentionRow[];
    pending: AttentionRow[];
    cleared: AttentionRow[];
  };
  filters: {
    programs: string[];
    year_levels: string[];
    years: number[];
    periods: { id: number; name: string; start_date: string; deadline_date: string; year: number }[];
  };
};
