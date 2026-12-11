import { humanize } from "@/utils/format";

/** Grouped permission checkboxes. `catalog` is the list from GET /permissions. */
export function PermissionPicker({ catalog, selected, onChange, disabled = false }) {
  const groups = catalog.reduce((acc, permission) => {
    (acc[permission.module] ??= []).push(permission);
    return acc;
  }, {});

  const toggle = (code) =>
    onChange(selected.includes(code) ? selected.filter((c) => c !== code) : [...selected, code]);

  return (
    <div className="space-y-4">
      {Object.entries(groups).map(([module, permissions]) => (
        <fieldset key={module}>
          <legend className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
            {humanize(module)}
          </legend>
          <div className="space-y-1.5">
            {permissions.map((permission) => (
              <label key={permission.code} className="flex items-start gap-2 text-sm">
                <input
                  type="checkbox"
                  className="mt-1"
                  checked={selected.includes(permission.code)}
                  onChange={() => toggle(permission.code)}
                  disabled={disabled}
                />
                <span>
                  <span className="font-medium">{permission.code}</span>
                  <span className="block text-xs text-muted-foreground">{permission.description}</span>
                </span>
              </label>
            ))}
          </div>
        </fieldset>
      ))}
    </div>
  );
}
