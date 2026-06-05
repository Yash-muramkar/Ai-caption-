import { useState } from "react";
import { apiResendVerification, apiVerifyEmail } from "../api/auth.js";

export function VerifyEmailPage() {
  const params = new URLSearchParams(window.location.search);
  const email = params.get("email") || "";

  const [otp, setOtp] = useState("");
  const [status, setStatus] = useState(email ? "idle" : "error");
  const [message, setMessage] = useState(
    email ? "Enter the 6-digit code sent to your email." : "Email is missing from the verification link."
  );
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function submitVerification(event) {
    event.preventDefault();
    setIsSubmitting(true);
    setMessage("");
    try {
      await apiVerifyEmail(otp);
      setStatus("success");
      setMessage("Your email has been verified. Please login now.");
    } catch (err) {
      setStatus("error");
      setMessage(err.message || "Invalid or expired verification code.");
    } finally {
      setIsSubmitting(false);
    }
  }

  async function resendVerification() {
    setMessage("");
    try {
      const data = await apiResendVerification(email);
      setStatus("idle");
      setMessage(data.message || "A new verification code was sent.");
    } catch (err) {
      setStatus("error");
      setMessage(err.message || "Could not resend verification code.");
    }
  }

  return (
    <main className="login-screen">
      <section className="login-card">
        <div style={{ display: "grid", gap: "16px" }}>
          <h1>Email Verification</h1>
          <p>{message}</p>

          {status !== "success" && email && (
            <form onSubmit={submitVerification} style={{ display: "grid", gap: "16px" }}>
              <label>
                Verification code
                <input
                  type="text"
                  value={otp}
                  onChange={(event) => setOtp(event.target.value)}
                  autoComplete="one-time-code"
                  inputMode="numeric"
                  pattern="\d{6}"
                  placeholder="123456"
                  required
                />
              </label>

              <button className="primary-button" type="submit" disabled={isSubmitting || !otp.trim()}>
                {isSubmitting ? "Verifying..." : "Verify email"}
              </button>

              <button type="button" className="text-button" onClick={resendVerification}>
                Resend code
              </button>
            </form>
          )}

          {status === "success" && (
            <a href="/" className="primary-button">Go to Login</a>
          )}

          {!email && (
            <a href="/" className="text-button">Return to login</a>
          )}
        </div>
      </section>
    </main>
  );
}
