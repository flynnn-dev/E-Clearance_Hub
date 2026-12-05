import { Search } from "lucide-react";

type SearchInputProps = {
  value: string;
  onChange: (value: string) => void;
  placeholder: string;
};

export function SearchInput({ value, onChange, placeholder }: SearchInputProps) {
  return (
    <label className="relative block text-sm text-ink">
      <span className="sr-only">Search</span>
      <Search
        className="pointer-events-none absolute top-1/2 left-3 -translate-y-1/2 text-muted"
        size={16}
        aria-hidden="true"
      />
      <input
        value={value}
        placeholder={placeholder}
        className="w-full rounded-lg border border-line bg-card py-2 pr-3 pl-9 text-sm outline-none focus:border-primary"
        onChange={(event) => onChange(event.target.value)}
      />
    </label>
  );
}
