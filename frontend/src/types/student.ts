export type StudentRecord = {
  id: number;
  student_id: string;
  full_name: string;
  program: string;
  year_level: string;
  email: string;
  enrollment_status: string;
  source: "SAMPLE" | "REGISTRAR";
};

export type StudentListResponse = {
  count: number;
  page: number;
  page_size: number;
  results: StudentRecord[];
};

export type StudentFilters = {
  programs: string[];
  year_levels: string[];
  enrollment_statuses: string[];
};
