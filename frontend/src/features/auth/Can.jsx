import { useAuth } from "@/features/auth/AuthContext";

/** Renders children only when the signed-in user holds the permission. UI convenience only:
 *  the backend enforces every permission regardless of what the interface shows. */
export function Can({ permission, children, fallback = null }) {
  const { can } = useAuth();
  return can(permission) ? children : fallback;
}
