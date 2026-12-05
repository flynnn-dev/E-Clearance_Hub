type NotificationProps = {
  title: string;
  message: string;
  onClose: () => void;
};

export function Notification({ title, message, onClose }: NotificationProps) {
  return (
    <div role="status" className="rounded-xl border border-line bg-card p-4 shadow-sm">
      <div className="flex items-start justify-between gap-3">
        <p className="text-sm font-semibold text-ink">{title}</p>
        <button type="button" className="text-xs font-medium text-muted" onClick={onClose}>
          Dismiss
        </button>
      </div>
      <p className="mt-1 text-sm leading-6 text-muted">{message}</p>
    </div>
  );
}
