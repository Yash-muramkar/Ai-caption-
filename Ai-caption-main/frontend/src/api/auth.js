import { apiRequest } from "./client.js";
import { setTokens } from "./tokenStore.js";

export async function apiSignup(username, email, password) {
  const data = await apiRequest("/api/auth/signup/", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ username, email, password }),
  });

  if (data.access && data.refresh) {
    setTokens(data.access, data.refresh);
  }
  return data;
}

export async function apiLogin(username, password) {
  const data = await apiRequest("/api/auth/login/", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ username, password }),
  });

  setTokens(data.access, data.refresh);
  return data;
}

export function apiMe() {
  return apiRequest("/api/auth/me/");
}

export async function apiGoogleLogin(idToken) {
  const data = await apiRequest("/api/auth/google/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ id_token: idToken }),
  });
  setTokens(data.access, data.refresh);
  return data;
}

export function apiForgotPassword(email) {
  return apiRequest("/api/auth/forgot-password/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email }),
  });
   
}

export function apiResetPassword(token, password) {
  return apiRequest("/api/auth/reset-password/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ token, password }),
  });
}

export function apiVerifyEmail(token) {
  return apiRequest("/api/auth/verify-email/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ token }),
  });
}

export function apiResendVerification(email) {
  return apiRequest("/api/auth/resend-verification/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email }),
  });
}
