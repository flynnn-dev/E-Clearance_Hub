import type { AuthUser } from "../types/auth";

export function officeLabel(account: AuthUser): string {
  if (account.office) {
    return account.office.office_name;
  }
  if (account.role === "ADMIN") {
    return "All offices";
  }
  return "Personal account";
}
