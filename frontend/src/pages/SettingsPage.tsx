import { CalendarDays } from "lucide-react";
import { useEffect, useState } from "react";
import { DataTable } from "../components/DataTable";
import type { DataColumn } from "../components/DataTable";
import { EmptyState } from "../components/EmptyState";
import { FilterDropdown } from "../components/FilterDropdown";
import { FormInput } from "../components/FormInput";
import { Notification } from "../components/Notification";
import { SkeletonLoader } from "../components/SkeletonLoader";
import api from "../services/api";
import type { ClearanceDeadline, HolidayItem, HolidayResponse } from "../types/clearance";
import { apiErrorMessage } from "../utils/apiError";

const holidayColumns: DataColumn<HolidayItem>[] = [
  { key: "date", header: "Date", render: (row) => row.date },
  { key: "name", header: "Holiday", render: (row) => row.name },
  { key: "local", header: "Local name", render: (row) => row.local_name || row.name },
];

export function SettingsPage() {
  const currentYear = new Date().getFullYear();
  const [period, setPeriod] = useState<ClearanceDeadline | null>(null);
  const [name, setName] = useState("2nd Semester Clearance");
  const [startDate, setStartDate] = useState(new Date().toISOString().slice(0, 10));
  const [workingDays, setWorkingDays] = useState("10");
  const [year, setYear] = useState(String(currentYear));
  const [holidayData, setHolidayData] = useState<HolidayResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [holidaysLoading, setHolidaysLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    api
      .get<{ period: ClearanceDeadline | null }>("/api/clearance/settings/", {
        signal: controller.signal,
      })
      .then((response) => {
        const current = response.data.period;
        setPeriod(current);
        if (current) {
          setName(current.name);
          setStartDate(current.start_date);
          setWorkingDays(String(current.working_days));
        }
      })
      .catch((caught) => {
        if (!controller.signal.aborted) {
          setError(apiErrorMessage(caught, "Clearance settings could not be loaded."));
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    setHolidaysLoading(true);
    api
      .get<HolidayResponse>("/api/holidays/", {
        signal: controller.signal,
        params: { year },
      })
      .then((response) => {
        setHolidayData(response.data);
      })
      .catch((caught) => {
        if (!controller.signal.aborted) {
          setHolidayData({
            year: Number(year),
            country: "PH",
            available: false,
            warning: apiErrorMessage(caught, "Public holidays could not be loaded."),
            holidays: [],
          });
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setHolidaysLoading(false);
        }
      });
    return () => controller.abort();
  }, [year]);

  async function saveDeadline(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setError("");
    setNotice("");
    try {
      const response = await api.put<{ period: ClearanceDeadline }>("/api/clearance/settings/", {
        name: name.trim(),
        start_date: startDate,
        working_days: Number(workingDays),
      });
      setPeriod(response.data.period);
      setNotice(
        `Deadline calculated for ${response.data.period.deadline_date}, skipping weekends and public holidays.`,
      );
    } catch (caught) {
      setError(apiErrorMessage(caught, "The clearance deadline could not be saved."));
    } finally {
      setSaving(false);
    }
  }

  const yearOptions = [currentYear - 1, currentYear, currentYear + 1].map((item) => ({
    value: String(item),
    label: String(item),
  }));

  if (loading) {
    return <SkeletonLoader lines={5} />;
  }

  return (
    <div className="space-y-6">
      {notice ? <Notification title="Clearance deadline" message={notice} onClose={() => setNotice("")} /> : null}
      {error ? <Notification title="Settings" message={error} onClose={() => setError("")} /> : null}

      <section className="rounded-2xl border border-line bg-card p-5 shadow-sm">
        <div className="flex items-start justify-between gap-3">
          <div>
            <h2 className="text-base font-semibold">Clearance period and deadline</h2>
            <p className="mt-1 text-sm text-muted">
              Set the start date and number of working days. Saturdays, Sundays, and Philippine
              public holidays from Nager.Date are skipped automatically.
            </p>
          </div>
          <CalendarDays size={20} className="shrink-0 text-primary" aria-hidden="true" />
        </div>

        <form className="mt-5 grid gap-4 md:grid-cols-3" onSubmit={(event) => void saveDeadline(event)}>
          <FormInput label="Period name" name="period-name" value={name} onChange={setName} />
          <FormInput
            label="Start date"
            name="start-date"
            type="date"
            value={startDate}
            onChange={setStartDate}
          />
          <FormInput
            label="Working days"
            name="working-days"
            type="number"
            value={workingDays}
            onChange={setWorkingDays}
          />
          <div className="md:col-span-3 flex flex-wrap items-center gap-4">
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-white disabled:opacity-60"
            >
              {saving ? "Calculating..." : "Calculate and save deadline"}
            </button>
            {period ? (
              <p className="text-sm text-ink">
                Active deadline: <strong>{period.deadline_date}</strong> ({period.working_days}{" "}
                working days from {period.start_date})
              </p>
            ) : (
              <p className="text-sm text-muted">No active clearance deadline saved yet.</p>
            )}
          </div>
        </form>

        {period?.warning ? (
          <p className="mt-4 rounded-xl bg-primary-pale px-4 py-3 text-sm text-ink">{period.warning}</p>
        ) : null}

        {period?.holidays_skipped && period.holidays_skipped.length > 0 ? (
          <div className="mt-4 rounded-xl bg-primary-pale px-4 py-3 text-sm">
            <p className="font-medium text-ink">Skipped public holidays in this window:</p>
            <ul className="mt-1 list-disc pl-5 text-muted">
              {period.holidays_skipped.map((holiday) => (
                <li key={holiday.date}>
                  {holiday.date} — {holiday.name}
                </li>
              ))}
            </ul>
          </div>
        ) : null}
      </section>

      <section className="space-y-4 rounded-2xl border border-line bg-card p-5 shadow-sm">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h2 className="text-base font-semibold">Philippine public holidays (Nager.Date)</h2>
            <p className="mt-1 text-sm text-muted">
              Official dates retrieved from the Nager.Date API for the selected year.
            </p>
          </div>
          <div className="w-40">
            <FilterDropdown label="Year" value={year} options={yearOptions} onChange={setYear} />
          </div>
        </div>

        {holidayData && !holidayData.available && holidayData.warning ? (
          <p className="rounded-xl bg-primary-pale px-4 py-3 text-sm text-ink">{holidayData.warning}</p>
        ) : null}

        {holidaysLoading ? (
          <SkeletonLoader lines={4} />
        ) : holidayData && holidayData.holidays.length > 0 ? (
          <DataTable
            columns={holidayColumns}
            rows={holidayData.holidays}
            getRowKey={(row) => row.date}
          />
        ) : (
          <EmptyState
            title="No holiday records shown"
            detail={holidayData?.warning || "No public holidays were returned for this year."}
          />
        )}
      </section>
    </div>
  );
}
