import { Search } from "lucide-react";

type SearchInputProps = {
  value: string;
  onChange: (value: string) => void;
  placeholder: string;
};

export function SearchInput({ value, onChange, placeholder }: SearchInputProps) {
  return (
    <label className="block text-sm font-medium text-ink">
      Search
      <span className="relative mt-1 block">
        <Search
          className="pointer-events-none absolute top-1/2 left-3 -translate-y-1/2 text-muted"
          size={16}
          aria-hidden="true"
        />
        <input
          value={value}
          placeholder={placeholder}
          className="h-10 w-full rounded-lg border border-line bg-card pr-3 pl-9 text-sm font-normal outline-none focus:border-primary"
          onChange={(event) => onChange(event.target.value)}
        />
      </span>
    </label>
  );
}
