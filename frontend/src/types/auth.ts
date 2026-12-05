export type Role = "ADMIN" | "STAFF" | "STUDENT";

export type OfficeStaff = {
  id: number;
  username: string;
  full_name: string;
};

export type Office = {
  id: number;
  office_name: string;
  office_code: string;
  description: string;
  staff?: OfficeStaff[];
};

export type StudentLink = {
  id: number;
  student_id: string;
  full_name: string;
};

export type AuthUser = {
  id: number;
  username: string;
  email: string;
  first_name: string;
  last_name: string;
  full_name: string;
  role: Role;
  office: Office | null;
  student_record: StudentLink | null;
  is_active: boolean;
};

export type LoginResponse = {
  token: string;
  user: AuthUser;
};
