import { Leaf } from "lucide-react";
import { NavLink } from "react-router-dom";
import { NAV_ITEMS } from "@/routes/navigation";
import { cn } from "@/lib/utils";

export function Sidebar({ onNavigate }) {
  return (
    <div className="flex h-full flex-col bg-sidebar">
      <div className="flex h-16 items-center gap-2 border-b border-border px-5">
        <span className="flex size-8 items-center justify-center rounded-md bg-primary text-primary-foreground">
          <Leaf className="size-4" aria-hidden="true" />
        </span>
        <div className="leading-tight">
          <p className="text-sm font-semibold">OmniScope AI</p>
          <p className="text-xs text-muted-foreground">Scope 3 platform</p>
        </div>
      </div>
      <nav aria-label="Main navigation" className="flex-1 overflow-y-auto p-3">
        <ul className="space-y-0.5">
          {NAV_ITEMS.map(({ key, label, path, icon: Icon }) => (
            <li key={key}>
              <NavLink
                to={path}
                onClick={onNavigate}
                className={({ isActive }) =>
                  cn(
                    "flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors",
                    isActive ? "bg-primary-soft text-primary" : "text-foreground/80 hover:bg-muted",
                  )
                }
              >
                <Icon className="size-4" aria-hidden="true" />
                {label}
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
    </div>
  );
}
