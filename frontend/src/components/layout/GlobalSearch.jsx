import { Search } from "lucide-react";
import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Input } from "@/components/ui/input";
import { NAV_ITEMS } from "@/routes/navigation";

/** Searches application modules. Record-level search is added with the data modules. */
export function GlobalSearch() {
  const [query, setQuery] = useState("");
  const navigate = useNavigate();

  const results = useMemo(() => {
    const term = query.trim().toLowerCase();
    if (!term) return [];
    return NAV_ITEMS.filter((item) =>
      `${item.label} ${item.description}`.toLowerCase().includes(term),
    ).slice(0, 6);
  }, [query]);

  const go = (path) => {
    setQuery("");
    navigate(path);
  };

  const onKeyDown = (event) => {
    if (event.key === "Enter" && results[0]) go(results[0].path);
    if (event.key === "Escape") setQuery("");
  };

  return (
    <div className="relative hidden w-full max-w-sm md:block">
      <Search
        className="pointer-events-none absolute left-3 top-2.5 size-4 text-muted-foreground"
        aria-hidden="true"
      />
      <Input
        aria-label="Search modules"
        placeholder="Search modules"
        className="pl-9"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
        onKeyDown={onKeyDown}
      />
      {query.trim() ? (
        <ul
          role="listbox"
          aria-label="Search results"
          className="absolute z-40 mt-1 w-full rounded-md border border-border bg-card p-1 shadow-overlay"
        >
          {results.length === 0 ? (
            <li className="px-3 py-2 text-sm text-muted-foreground">No matching modules</li>
          ) : (
            results.map((item) => (
              <li key={item.key} role="option" aria-selected="false">
                <button
                  type="button"
                  className="flex w-full items-center gap-2 rounded px-3 py-2 text-left text-sm hover:bg-muted"
                  onClick={() => go(item.path)}
                >
                  <item.icon className="size-4 text-primary" aria-hidden="true" />
                  {item.label}
                </button>
              </li>
            ))
          )}
        </ul>
      ) : null}
    </div>
  );
}
