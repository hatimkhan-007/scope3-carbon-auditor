import { Bell, Building2, ChevronDown, Menu, User } from "lucide-react";
import { GlobalSearch } from "@/components/layout/GlobalSearch";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuLabel,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";

function InfoMenu({ trigger, title, message }) {
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>{trigger}</DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="max-w-72">
        <DropdownMenuLabel>{title}</DropdownMenuLabel>
        <p className="px-2.5 pb-2 text-sm text-muted-foreground">{message}</p>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}

export function Topbar({ onMenuClick }) {
  return (
    <header className="flex h-16 items-center gap-3 border-b border-border bg-card px-4 lg:px-6">
      <Button
        variant="ghost"
        size="icon"
        className="lg:hidden"
        aria-label="Open navigation"
        onClick={onMenuClick}
      >
        <Menu />
      </Button>
      <InfoMenu
        title="Organization"
        message="Organization switching becomes available once authentication and tenants are implemented (Phase 3)."
        trigger={
          <Button
            variant="outline"
            className="hidden sm:inline-flex"
            aria-label="Organization selector"
          >
            <Building2 /> No organization <ChevronDown />
          </Button>
        }
      />
      <GlobalSearch />
      <div className="ml-auto flex items-center gap-1">
        <InfoMenu
          title="Notifications"
          message="No notifications. The notification feed is connected in a later phase."
          trigger={
            <Button variant="ghost" size="icon" aria-label="Notifications">
              <Bell />
            </Button>
          }
        />
        <InfoMenu
          title="Not signed in"
          message="User profile and sign-out are available once authentication is implemented (Phase 3)."
          trigger={
            <Button variant="ghost" size="icon" aria-label="User profile">
              <User />
            </Button>
          }
        />
      </div>
    </header>
  );
}
