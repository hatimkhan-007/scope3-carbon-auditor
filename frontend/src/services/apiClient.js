import { tokenStore } from "@/services/tokenStore";

const API_BASE_URL = (import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(status, message, { code = "error", details = null, retryAfter = null } = {}) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
    this.retryAfter = retryAfter;
  }
}

async function toApiError(response) {
  let message = response.statusText || `Request failed with status ${response.status}`;
  let code = "error";
  let details = null;
  try {
    const body = await response.json();
    if (body?.error) {
      message = body.error.message ?? message;
      code = body.error.code ?? code;
      details = body.error.details ?? null;
    } else if (typeof body?.detail === "string") {
      message = body.detail;
    }
  } catch {
    // Body was not JSON; keep the status text.
  }
  return new ApiError(response.status, message, { code, details, retryAfter: response.headers.get("Retry-After") });
}

async function send(path, { method = "GET", body, form, signal, token }) {
  const headers = {};
  let payload;
  if (form) {
    headers["Content-Type"] = "application/x-www-form-urlencoded";
    payload = new URLSearchParams(form).toString();
  } else if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    payload = JSON.stringify(body);
  }
  if (token) headers.Authorization = `Bearer ${token}`;
  try {
    return await fetch(`${API_BASE_URL}${path}`, { method, headers, body: payload, signal });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    throw new ApiError(0, "Cannot reach the OmniScope API. Check that the backend is running.", { code: "network_error" });
  }
}

// -- session refresh ---------------------------------------------------------------------------

let refreshInFlight = null;
let unauthorizedHandler = () => {};

/** Called when a session can no longer be renewed (the app then shows the sign-in page). */
export function setUnauthorizedHandler(handler) {
  unauthorizedHandler = handler;
}

/**
 * Exchange the stored refresh token for new tokens. Refresh tokens are single use, so
 * concurrent callers (several failed requests, or React StrictMode) share one network call.
 */
export function refreshSession() {
  if (refreshInFlight) return refreshInFlight;
  const refreshToken = tokenStore.getRefresh();
  if (!refreshToken) return Promise.resolve(false);
  refreshInFlight = (async () => {
    try {
      const response = await send("/api/v1/auth/refresh", { method: "POST", body: { refresh_token: refreshToken } });
      if (!response.ok) {
        tokenStore.clear();
        return false;
      }
      tokenStore.set(await response.json());
      return true;
    } catch {
      return false; // network problem: keep the stored token so a later attempt can succeed
    } finally {
      refreshInFlight = null;
    }
  })();
  return refreshInFlight;
}

// -- public API --------------------------------------------------------------------------------

export async function request(path, options = {}) {
  const { auth = true, ...rest } = options;
  let response = await send(path, { ...rest, token: auth ? tokenStore.getAccess() : null });

  if (response.status === 401 && auth && tokenStore.getRefresh()) {
    if (await refreshSession()) {
      response = await send(path, { ...rest, token: tokenStore.getAccess() });
    }
  }
  if (response.status === 401 && auth) {
    tokenStore.clear();
    unauthorizedHandler();
  }
  if (!response.ok) throw await toApiError(response);
  if (response.status === 204) return null;
  return response.json();
}

export const apiGet = (path, signal) => request(path, { signal });
export const apiPost = (path, body) => request(path, { method: "POST", body });
export const apiPatch = (path, body) => request(path, { method: "PATCH", body });
export const apiPut = (path, body) => request(path, { method: "PUT", body });
export const apiPostForm = (path, form, options = {}) => request(path, { method: "POST", form, ...options });
