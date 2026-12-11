import { Navigate, Outlet, useLocation } from "react-router-dom";
import { LoadingState } from "@/components/common/states";
import { useAuth } from "@/features/auth/AuthContext";

/** Renders child routes only for signed-in users; everyone else is sent to the sign-in page. */
export function ProtectedRoute() {
  const { status } = useAuth();
  const location = useLocation();

  if (status === "loading") {
    return (
      <div className="flex h-full items-center justify-center">
        <LoadingState label="Restoring your session" rows={2} />
      </div>
    );
  }
  if (status === "anonymous") {
    return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />;
  }
  return <Outlet />;
}
