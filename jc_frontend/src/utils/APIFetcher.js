import { logoutUser } from "./LogoutHandler";

const BACKEND_API_URL = import.meta.env.VITE_BACKEND_URI;

export async function apiFetch(url, options = {}) {
  try {
    const response = await fetch(url, options);

    const clone = response.clone();

    let data = {};
    try {
      data = await clone.json();
    } catch (e) {
        // Not a JSON response
        console.error("Error parsing JSON:", e);
    }

    // Check forced logout
    if (
      data?.message ===
      "You have been logged out due to account changes. Please login again."
    ) {
      logoutUser(BACKEND_API_URL);
      // logoutUser navigates away (window.location.href = "/"). Return a
      // never-resolving promise so callers awaiting res.json()/res.ok never
      // dereference undefined before the redirect fires.
      return new Promise(() => {});
    }

    // Return actual response so caller can do response.json()
    return response;

  } catch (err) {
    console.error("Network error:", err);
    throw err;
  }
}
