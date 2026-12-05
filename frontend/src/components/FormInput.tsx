import { Eye, EyeOff } from "lucide-react";
import { useState } from "react";

type FormInputProps = {
  label: string;
  name: string;
  type?: string;
  value: string;
  onChange: (value: string) => void;
  autoComplete?: string;
};

const fieldClass =
  "mt-1 w-full rounded-xl border border-line bg-card px-3 py-2 text-sm text-ink outline-none focus:border-primary";

export function FormInput({
  label,
  name,
  type = "text",
  value,
  onChange,
  autoComplete,
}: FormInputProps) {
  const [visible, setVisible] = useState(false);
  const isPassword = type === "password";
  return (
    <label className="block text-sm font-medium text-ink" htmlFor={name}>
      {label}
      <span className="relative mt-1 block">
        <input
          id={name}
          name={name}
          type={isPassword && visible ? "text" : type}
          value={value}
          autoComplete={autoComplete}
          className={`${fieldClass} mt-0 ${isPassword ? "pr-10" : ""}`}
          onChange={(event) => onChange(event.target.value)}
        />
        {isPassword ? (
          <button
            type="button"
            className="absolute top-1/2 right-2 -translate-y-1/2 text-muted"
            aria-label={visible ? "Hide password" : "Show password"}
            onClick={() => setVisible((current) => !current)}
          >
            {visible ? <EyeOff size={16} /> : <Eye size={16} />}
          </button>
        ) : null}
      </span>
    </label>
  );
}

export { fieldClass };
