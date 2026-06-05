import { clearToken, getRefreshToken, getToken, setTokens } from "./tokenStore.js";

const apiBaseUrl = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");

function apiUrl(path) {
  return `${apiBaseUrl}${path}`;
}

async function parseResponse(response) {
  const contentType = response.headers.get("content-type") || "";
  return contentType.includes("application/json") ? response.json() : {};
}

async function refreshAccessToken() {
  const refresh = getRefreshToken();
  if (!refresh) {
    return false;
  }
  const response = await fetch(apiUrl("/api/auth/refresh/"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh }),
  });
  const data = await parseResponse(response);
  if (!response.ok) {
    clearToken();
    return false;
  }
  setTokens(data.access, data.refresh);
  return true;
}

export async function apiRequest(path, options = {}, retry = true) {
  const headers = new Headers(options.headers || {});
  const token = getToken();

  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  let response;
  try {
    response = await fetch(apiUrl(path), {
      ...options,
      headers,
    });
  } catch (error) {
    console.error("Network error:", error);
    throw new Error(`Network error: ${error.message}`);
  }

  let data = await parseResponse(response);

  if (response.status === 401 && retry && await refreshAccessToken()) {
    return apiRequest(path, options, false);
  }

  if (!response.ok) {
    const errorMsg = data?.error || data?.message || response.statusText || "Request failed";
    throw new Error(errorMsg);
  }

  return data;
}
