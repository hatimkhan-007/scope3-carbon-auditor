import { useQueryClient } from "@tanstack/react-query";
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { refreshSession, setUnauthorizedHandler } from "@/services/apiClient";
import { fetchCurrentUser, signIn, signOut } from "@/services/authApi";
import { tokenStore } from "@/services/tokenStore";

const AuthContext = createContext(null);

/**
 * status: "loading" while restoring a session, then "authenticated" or "anonymous".
 * user is the /auth/me payload: id, email, full_name, tenant, roles, permissions.
 */
export function AuthProvider({ children }) {
  const queryClient = useQueryClient();
  const [state, setState] = useState({ status: "loading", user: null });

  const becomeAnonymous = useCallback(() => {
    queryClient.clear();
    setState({ status: "anonymous", user: null });
  }, [queryClient]);

  useEffect(() => {
    setUnauthorizedHandler(becomeAnonymous);
    return () => setUnauthorizedHandler(() => {});
  }, [becomeAnonymous]);

  // Restore a session after a page reload using the refresh token kept for this tab.
  useEffect(() => {
    let cancelled = false;
    (async () => {
      if (!tokenStore.getRefresh()) return setState({ status: "anonymous", user: null });
      try {
        if (!(await refreshSession())) throw new Error("no session");
        const user = await fetchCurrentUser();
        if (!cancelled) setState({ status: "authenticated", user });
      } catch {
        tokenStore.clear();
        if (!cancelled) setState({ status: "anonymous", user: null });
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const login = useCallback(async (email, password) => {
    const tokens = await signIn(email, password);
    tokenStore.set(tokens);
    const user = await fetchCurrentUser();
    queryClient.clear();
    setState({ status: "authenticated", user });
    return user;
  }, [queryClient]);

  const logout = useCallback(async () => {
    const refreshToken = tokenStore.getRefresh();
    tokenStore.clear();
    becomeAnonymous();
    if (refreshToken) {
      try {
        await signOut(refreshToken);
      } catch {
        // The local session is already gone; a server-side failure must not trap the user.
      }
    }
  }, [becomeAnonymous]);

  /** Re-read the signed-in user, for example after the organization name changes. */
  const reloadUser = useCallback(async () => {
    const user = await fetchCurrentUser();
    setState({ status: "authenticated", user });
  }, []);

  const value = useMemo(() => {
    const permissions = new Set(state.user?.permissions ?? []);
    return { ...state, login, logout, reloadUser, can: (permission) => permissions.has(permission) };
  }, [state, login, logout, reloadUser]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside an AuthProvider");
  return context;
}
