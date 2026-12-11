import { Bell, Building2, ChevronDown, LogOut, Menu, User } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { GlobalSearch } from "@/components/layout/GlobalSearch";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { useAuth } from "@/features/auth/AuthContext";
import { humanize } from "@/utils/format";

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
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const signOut = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  return (
    <header className="flex h-16 items-center gap-3 border-b border-border bg-card px-4 lg:px-6">
      <Button variant="ghost" size="icon" className="lg:hidden" aria-label="Open navigation" onClick={onMenuClick}>
        <Menu />
      </Button>
      <InfoMenu
        title="Organization"
        message="You are signed in to this organization. Switching between several organizations is not supported yet."
        trigger={
          <Button variant="outline" className="hidden sm:inline-flex" aria-label="Organization selector">
            <Building2 /> {user?.tenant.name ?? "Organization"} <ChevronDown />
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
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" size="icon" aria-label="User profile">
              <User />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end">
            <DropdownMenuLabel>{user?.full_name}</DropdownMenuLabel>
            <p className="px-2.5 text-sm text-muted-foreground">{user?.email}</p>
            <p className="px-2.5 pb-2 text-xs text-muted-foreground">
              {user?.roles.map((role) => humanize(role)).join(", ")}
            </p>
            <DropdownMenuSeparator />
            <DropdownMenuItem onSelect={signOut}>
              <LogOut className="size-4" aria-hidden="true" /> Sign out
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
    </header>
  );
}
