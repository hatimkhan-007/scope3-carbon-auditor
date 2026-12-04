const API_BASE_URL = (import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000").replace(/\/$/, "");

export class ApiError extends Error {
  status;

  constructor(status, message) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function extractMessage(response) {
  try {
    const body = await response.json();
    if (body && typeof body === "object" && "detail" in body) {
      const detail = body.detail;
      if (typeof detail === "string") return detail;
    }
  } catch {
    // Body was not JSON; fall back to the status text below.
  }
  return response.statusText || `Request failed with status ${response.status}`;
}

export async function request(
  path,
  options = {},
) {
  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method: options.method ?? "GET",
      headers: options.body !== undefined ? { "Content-Type": "application/json" } : undefined,
      body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
      signal: options.signal,
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    throw new ApiError(0, "Cannot reach the OmniScope API. Check that the backend is running.");
  }
  if (!response.ok) {
    throw new ApiError(response.status, await extractMessage(response));
  }
  return await response.json();
}

export const apiGet = (path, signal) => request(path, { signal });
