import type { ReactNode } from "react";

type ModalProps = {
  title: string;
  children: ReactNode;
  onClose: () => void;
};

export function Modal({ title, children, onClose }: ModalProps) {
  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-black/60 px-4 py-6">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="dialog-title"
        className="flex max-h-[90vh] w-full max-w-lg flex-col overflow-hidden rounded-2xl border border-line bg-[#052e2b] shadow-lg"
      >
        <div className="brand-gradient h-1 shrink-0" />
        <div className="overflow-y-auto p-6">
        <div className="flex items-start justify-between gap-4">
          <h2 id="dialog-title" className="text-lg font-semibold">
            {title}
          </h2>
          <button type="button" className="text-sm font-medium text-muted" onClick={onClose}>
            Close
          </button>
        </div>
        <div className="mt-4">{children}</div>
        </div>
      </div>
    </div>
  );
}
