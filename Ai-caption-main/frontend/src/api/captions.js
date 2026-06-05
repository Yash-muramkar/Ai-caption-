import { apiRequest } from "./client.js";

export function apiGenerateCaption(file, options = {}) {
  const formData = new FormData();
  formData.append("media", file);
  Object.entries(options).forEach(([key, value]) => formData.append(key, value));

  return apiRequest("/api/generate-caption/", {
    method: "POST",
    body: formData,
  });
}

export function apiHistory(filters = {}) {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([key, value]) => {
    if (value) params.set(key, value);
  });
  return apiRequest(`/api/history/${params.toString() ? `?${params}` : ""}`);
}

export function apiDeleteCaption(id) {
  return apiRequest(`/api/history/${id}/`, { method: "DELETE" });
}

export function apiCaptionOptions() {
  return apiRequest("/api/caption-options/");
}

export function apiAiTool(tool, payload) {
  return apiRequest(`/api/ai/${tool}/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function apiPlans() {
  return apiRequest("/api/plans/");
}

export function apiCreatePaymentOrder(plan) {
  return apiRequest("/api/payments/create-order/", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ plan }),
  });
}

export function apiVerifyPayment(payload) {
  return apiRequest("/api/payments/verify/", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });
}

export function apiPaymentHistory() {
  return apiRequest("/api/payments/history/");
}

export function apiSubscription() {
  return apiRequest("/api/subscription/");
}

export function apiCancelSubscription() {
  return apiRequest("/api/subscription/", { method: "DELETE" });
}

export function apiAnalytics() {
  return apiRequest("/api/analytics/");
}

export function apiReferrals() {
  return apiRequest("/api/referrals/");
}

export function apiApiKeys() {
  return apiRequest("/api/api-keys/");
}

export function apiCreateApiKey(name) {
  return apiRequest("/api/api-keys/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name }),
  });
}
