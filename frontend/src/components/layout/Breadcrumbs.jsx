import { ChevronRight } from "lucide-react";
import { Link, useLocation } from "react-router-dom";
import { NAV_ITEMS } from "@/routes/navigation";

export function Breadcrumbs() {
  const { pathname } = useLocation();
  const current = NAV_ITEMS.find(
    (item) => pathname === item.path || pathname.startsWith(`${item.path}/`),
  );
  if (!current) return null;

  return (
    <nav aria-label="Breadcrumb" className="mb-4 text-sm text-muted-foreground">
      <ol className="flex items-center gap-1.5">
        <li>
          <Link to="/overview" className="hover:text-foreground">
            OmniScope
          </Link>
        </li>
        <ChevronRight className="size-3.5" aria-hidden="true" />
        <li aria-current="page" className="font-medium text-foreground">
          {current.label}
        </li>
      </ol>
    </nav>
  );
}
