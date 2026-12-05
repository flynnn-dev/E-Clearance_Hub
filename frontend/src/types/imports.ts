export type ImportSourceType = "LIBRARY_XML" | "ACCOUNTING_CSV" | "REGISTRAR_API";
export type ImportStatus = "SUCCESS" | "PARTIAL" | "FAILED" | "REJECTED";

export type ImportLogItem = {
  id: number;
  file_name: string;
  source_type: ImportSourceType;
  status: ImportStatus;
  processed_records: number;
  rejected_records: number;
  processed_at: string;
  error_message: string;
  uploaded_by: string;
};

export type ImportHistoryResponse = {
  count: number;
  page: number;
  page_size: number;
  results: ImportLogItem[];
};

export type RejectedRecordItem = {
  id: number;
  import_log_id: number | null;
  source_file: string;
  source_type: ImportSourceType;
  record_data: string;
  rejection_reason: string;
  created_at: string;
};

export type RejectedRecordsResponse = {
  count: number;
  page: number;
  page_size: number;
  results: RejectedRecordItem[];
};

export type ImportRunResponse = {
  import_log: ImportLogItem;
  rejected: RejectedRecordItem[];
};

export type ImportSummaryResponse = {
  recent_imports: ImportLogItem[];
  library?: {
    records: number;
    unreturned_books: number;
    unpaid_fines: string;
    students_with_fines: number;
  };
  accounting?: {
    records: number;
    students_with_balance: number;
    total_outstanding_balance: string;
  };
};
