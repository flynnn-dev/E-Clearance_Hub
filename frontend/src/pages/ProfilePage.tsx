import { useAuth } from "../features/auth/AuthProvider";
import { officeLabel } from "../utils/officeLabel";

export function ProfilePage() {
  const { user } = useAuth();
  if (!user) {
    return null;
  }

  return (
    <section className="max-w-3xl rounded-2xl border border-line bg-card p-6 shadow-sm">
      <h2 className="text-lg font-semibold">Profile</h2>
      <p className="mt-1 text-sm leading-6 text-muted">
        These details come from your sign-in account. Password changes are not available on this screen yet.
      </p>
      <dl className="mt-6 grid gap-4 text-sm sm:grid-cols-2">
        <div>
          <dt className="text-muted">Full name</dt>
          <dd className="font-medium">{user.full_name}</dd>
        </div>
        <div>
          <dt className="text-muted">Username</dt>
          <dd className="font-medium">{user.username}</dd>
        </div>
        <div>
          <dt className="text-muted">Email</dt>
          <dd className="font-medium">{user.email}</dd>
        </div>
        <div>
          <dt className="text-muted">Role</dt>
          <dd className="font-medium">{user.role}</dd>
        </div>
        <div>
          <dt className="text-muted">Office</dt>
          <dd className="font-medium">{officeLabel(user)}</dd>
        </div>
        <div>
          <dt className="text-muted">Student ID</dt>
          <dd className="font-medium">{user.student_record?.student_id ?? "Not linked"}</dd>
        </div>
      </dl>
    </section>
  );
}
