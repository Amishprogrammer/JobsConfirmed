import { apiFetch } from "./APIFetcher";

export async function logoutUser(BACKEND_API_URL) {
  try {
      const response = await apiFetch(`${BACKEND_API_URL}/api/auth/logout`, {
        method: "POST",
        credentials: "include",
      });
      if (response.ok) {
        localStorage.removeItem("user");
        localStorage.removeItem("role");
        localStorage.removeItem("token");
        localStorage.removeItem("college_id");
        localStorage.removeItem("user_permissions");
        window.location.href = "/";
      } else {
        console.error("Logout failed");
      }
    } catch (err) {
      console.error("Error logging out:", err);
    }
}