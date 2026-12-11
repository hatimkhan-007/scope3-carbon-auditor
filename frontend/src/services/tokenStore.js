/**
 * Holds the session tokens.
 * - The short-lived access token lives only in memory.
 * - The refresh token lives in sessionStorage so a page reload keeps the user signed in, and
 *   it disappears when the tab closes. See docs/AUTHENTICATION_AND_SECURITY.md for the trade-off.
 */
const REFRESH_KEY = "omniscope.refresh_token";

let accessToken = null;

function readRefresh() {
  try {
    return sessionStorage.getItem(REFRESH_KEY);
  } catch {
    return null;
  }
}

export const tokenStore = {
  getAccess: () => accessToken,
  getRefresh: readRefresh,
  set({ access_token, refresh_token }) {
    accessToken = access_token;
    try {
      sessionStorage.setItem(REFRESH_KEY, refresh_token);
    } catch {
      // Storage unavailable (private mode): the session lasts until the page is closed.
    }
  },
  clear() {
    accessToken = null;
    try {
      sessionStorage.removeItem(REFRESH_KEY);
    } catch {
      // nothing to clear
    }
  },
};
