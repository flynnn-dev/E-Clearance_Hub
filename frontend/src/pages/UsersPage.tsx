import { useEffect, useMemo, useState } from "react";
import type { FormEvent } from "react";
import { DataTable } from "../components/DataTable";
import type { DataColumn } from "../components/DataTable";
import { EmptyState } from "../components/EmptyState";
import { fieldClass, FormInput } from "../components/FormInput";
import { FilterDropdown } from "../components/FilterDropdown";
import { Modal } from "../components/Modal";
import { Notification } from "../components/Notification";
import { Pagination } from "../components/Pagination";
import { SearchInput } from "../components/SearchInput";
import { SkeletonLoader } from "../components/SkeletonLoader";
import { useAuth } from "../features/auth/AuthProvider";
import api from "../services/api";
import type { AuthUser, Office, Role } from "../types/auth";
import { apiErrorMessage } from "../utils/apiError";
import { officeLabel } from "../utils/officeLabel";

const pageSize = 3;

const emptyForm = {
  username: "",
  email: "",
  password: "",
  first_name: "",
  last_name: "",
  role: "STAFF" as Role,
  office_code: "LIBRARY",
  student_id: "",
};

export function UsersPage() {
  const { user } = useAuth();
  const [accounts, setAccounts] = useState<AuthUser[]>([]);
  const [offices, setOffices] = useState<Office[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");
  const [roleFilter, setRoleFilter] = useState("ALL");
  const [page, setPage] = useState(1);
  const [formOpen, setFormOpen] = useState(false);
  const [form, setForm] = useState(emptyForm);
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState("");
  const [assignment, setAssignment] = useState<AuthUser | null>(null);
  const [assignmentRole, setAssignmentRole] = useState<Role>("STAFF");
  const [assignmentOffice, setAssignmentOffice] = useState("LIBRARY");
  const [assignmentStudentId, setAssignmentStudentId] = useState("");
  const [assignmentError, setAssignmentError] = useState("");
  const [assigning, setAssigning] = useState(false);

  function loadAccounts(controller?: AbortController) {
    return api
      .get<AuthUser[]>("/api/users/", { signal: controller?.signal })
      .then((response) => setAccounts(response.data));
  }

  useEffect(() => {
    const controller = new AbortController();
    Promise.all([
      loadAccounts(controller),
      api.get<Office[]>("/api/offices/", { signal: controller.signal }).then((response) => {
        setOffices(response.data);
      }),
    ])
      .catch((caught) => {
        if (!controller.signal.aborted) {
          setError(apiErrorMessage(caught, "Accounts could not be loaded."));
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });
    return () => controller.abort();
  }, []);

  const filtered = useMemo(() => {
    const needle = query.trim().toLowerCase();
    return accounts.filter((account) => {
      const matchesRole = roleFilter === "ALL" || account.role === roleFilter;
      const haystack = `${account.username} ${account.full_name} ${account.email}`.toLowerCase();
      return matchesRole && (needle.length === 0 || haystack.includes(needle));
    });
  }, [accounts, query, roleFilter]);

  const pageCount = Math.max(1, Math.ceil(filtered.length / pageSize));
  const currentPage = Math.min(page, pageCount);
  const visible = filtered.slice((currentPage - 1) * pageSize, currentPage * pageSize);

  async function handleCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setFormError("");
    setSaving(true);
    try {
      await api.post("/api/users/", {
        username: form.username.trim(),
        email: form.email.trim(),
        password: form.password,
        first_name: form.first_name.trim(),
        last_name: form.last_name.trim(),
        role: form.role,
        office_code: form.role === "STAFF" ? form.office_code : null,
        student_id: form.role === "STUDENT" ? form.student_id.trim() : "",
      });
      setForm(emptyForm);
      setFormOpen(false);
      setNotice("Account created.");
      await loadAccounts();
    } catch (caught) {
      setFormError(apiErrorMessage(caught, "The account could not be created."));
    } finally {
      setSaving(false);
    }
  }

  function openAssignment(account: AuthUser) {
    setAssignment(account);
    setAssignmentRole(account.role);
    setAssignmentOffice(account.office?.office_code ?? "LIBRARY");
    setAssignmentStudentId(account.student_record?.student_id ?? "");
    setAssignmentError("");
  }

  async function handleAssignment(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!assignment) {
      return;
    }
    setAssigning(true);
    setAssignmentError("");
    try {
      await api.patch(`/api/users/${assignment.id}/`, {
        role: assignmentRole,
        office_code: assignmentRole === "STAFF" ? assignmentOffice : null,
        student_id: assignmentRole === "STUDENT" ? assignmentStudentId.trim() : "",
      });
      setAssignment(null);
      setNotice("Role assignment saved.");
      await loadAccounts();
    } catch (caught) {
      setAssignmentError(apiErrorMessage(caught, "The assignment could not be saved."));
    } finally {
      setAssigning(false);
    }
  }

  const columns: DataColumn<AuthUser>[] = [
    { key: "username", header: "Username", render: (row) => row.username },
    { key: "name", header: "Name", render: (row) => row.full_name },
    { key: "role", header: "Role", render: (row) => row.role },
    { key: "office", header: "Office", render: (row) => officeLabel(row) },
    {
      key: "student",
      header: "Student ID",
      render: (row) => row.student_record?.student_id ?? "—",
    },
    {
      key: "action",
      header: "Assignment",
      render: (row) =>
        user && row.id === user.id ? (
          "Current account"
        ) : (
          <button type="button" className="font-semibold text-primary" onClick={() => openAssignment(row)}>
            Change
          </button>
        ),
    },
  ];

  if (loading) {
    return <SkeletonLoader lines={6} />;
  }
  if (error) {
    return <EmptyState title="User management unavailable" detail={error} />;
  }

  return (
    <div className="space-y-4">
      {notice ? (
        <Notification title="Saved" message={notice} onClose={() => setNotice("")} />
      ) : null}
      <div className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
        <div className="grid flex-1 gap-3 sm:grid-cols-2">
          <SearchInput
            value={query}
            placeholder="Search name or username"
            onChange={(value) => {
              setQuery(value);
              setPage(1);
            }}
          />
          <FilterDropdown
            label="Role"
            value={roleFilter}
            options={[
              { value: "ALL", label: "All roles" },
              { value: "ADMIN", label: "Administrator" },
              { value: "STAFF", label: "Staff" },
              { value: "STUDENT", label: "Student" },
            ]}
            onChange={(value) => {
              setRoleFilter(value);
              setPage(1);
            }}
          />
        </div>
        <button
          type="button"
          className="rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-white"
          onClick={() => setFormOpen(true)}
        >
          Create account
        </button>
      </div>

      <section className="rounded-2xl border border-line bg-card shadow-sm">
        {visible.length === 0 ? (
          <EmptyState
            title="No matching accounts"
            detail="Try another name or role. The four demonstration accounts are still in the database."
          />
        ) : (
          <DataTable columns={columns} rows={visible} getRowKey={(row) => row.id} />
        )}
      </section>
      <Pagination page={currentPage} pageCount={pageCount} onPageChange={setPage} />

      {formOpen ? (
        <Modal title="Create an account" onClose={() => setFormOpen(false)}>
          <form className="grid gap-4" onSubmit={handleCreate}>
            <FormInput
              label="Username"
              name="new-username"
              value={form.username}
              autoComplete="off"
              onChange={(value) => setForm({ ...form, username: value })}
            />
            <FormInput
              label="Email"
              name="new-email"
              type="email"
              value={form.email}
              autoComplete="off"
              onChange={(value) => setForm({ ...form, email: value })}
            />
            <FormInput
              label="First name"
              name="new-first-name"
              value={form.first_name}
              onChange={(value) => setForm({ ...form, first_name: value })}
            />
            <FormInput
              label="Last name"
              name="new-last-name"
              value={form.last_name}
              onChange={(value) => setForm({ ...form, last_name: value })}
            />
            <FormInput
              label="Temporary password"
              name="new-password"
              type="password"
              value={form.password}
              autoComplete="new-password"
              onChange={(value) => setForm({ ...form, password: value })}
            />
            <label className="block text-sm font-medium" htmlFor="new-role">
              Role
              <select
                id="new-role"
                className={fieldClass}
                value={form.role}
                onChange={(event) => setForm({ ...form, role: event.target.value as Role })}
              >
                <option value="STAFF">STAFF</option>
                <option value="STUDENT">STUDENT</option>
                <option value="ADMIN">ADMIN</option>
              </select>
            </label>
            {form.role !== "STUDENT" ? (
              <label className="block text-sm font-medium" htmlFor="new-office">
                Office
                <select
                  id="new-office"
                  className={fieldClass}
                  value={form.office_code}
                  onChange={(event) => setForm({ ...form, office_code: event.target.value })}
                >
                  {offices.map((office) => (
                    <option key={office.id} value={office.office_code}>
                      {office.office_name}
                    </option>
                  ))}
                </select>
              </label>
            ) : null}
            {form.role === "STUDENT" ? (
              <FormInput
                label="Student ID"
                name="new-student-id"
                value={form.student_id}
                autoComplete="off"
                onChange={(value) => setForm({ ...form, student_id: value })}
              />
            ) : null}
            {formError ? (
              <p className="text-sm font-medium text-hold" role="alert">
                {formError}
              </p>
            ) : null}
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-white disabled:opacity-60"
            >
              {saving ? "Saving" : "Create account"}
            </button>
          </form>
        </Modal>
      ) : null}

      {assignment ? (
        <Modal title={`Assign ${assignment.username}`} onClose={() => setAssignment(null)}>
          <form className="grid gap-4" onSubmit={handleAssignment}>
            <label className="block text-sm font-medium" htmlFor="assign-role">
              Role
              <select
                id="assign-role"
                className={fieldClass}
                value={assignmentRole}
                onChange={(event) => setAssignmentRole(event.target.value as Role)}
              >
                <option value="STAFF">STAFF</option>
                <option value="STUDENT">STUDENT</option>
                <option value="ADMIN">ADMIN</option>
              </select>
            </label>
            {assignmentRole === "STAFF" ? (
              <label className="block text-sm font-medium" htmlFor="assign-office">
                Office
                <select
                  id="assign-office"
                  className={fieldClass}
                  value={assignmentOffice}
                  onChange={(event) => setAssignmentOffice(event.target.value)}
                >
                  {offices.map((office) => (
                    <option key={office.id} value={office.office_code}>
                      {office.office_name}
                    </option>
                  ))}
                </select>
              </label>
            ) : null}
            {assignmentRole === "STUDENT" ? (
              <FormInput
                label="Student ID"
                name="assign-student-id"
                value={assignmentStudentId}
                autoComplete="off"
                onChange={setAssignmentStudentId}
              />
            ) : null}
            {assignmentError ? (
              <p className="text-sm font-medium text-hold" role="alert">
                {assignmentError}
              </p>
            ) : null}
            <button
              type="submit"
              disabled={assigning}
              className="rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-white disabled:opacity-60"
            >
              {assigning ? "Saving" : "Save assignment"}
            </button>
          </form>
        </Modal>
      ) : null}
    </div>
  );
}
