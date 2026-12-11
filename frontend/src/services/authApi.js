import { apiGet, apiPost, apiPostForm } from "@/services/apiClient";

export const signIn = (email, password) =>
  apiPostForm("/api/v1/auth/token", { username: email, password }, { auth: false });

export const signOut = (refreshToken) =>
  apiPost("/api/v1/auth/logout", { refresh_token: refreshToken });

export const fetchCurrentUser = () => apiGet("/api/v1/auth/me");

export const changePassword = (currentPassword, newPassword) =>
  apiPost("/api/v1/auth/change-password", { current_password: currentPassword, new_password: newPassword });
