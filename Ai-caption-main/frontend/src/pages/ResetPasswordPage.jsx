import { useEffect, useState } from "react";
import { apiResetPassword } from "../api/auth.js";

export function ResetPasswordPage() {
  const [token, setToken] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [isLoading, setIsLoading] = useState(false);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    setToken(params.get("token") || "");
  }, []);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setNotice("");

    if (!token) {
      setError("Reset token is missing. Please use the link from your email.");
      return;
    }

    if (password.length < 8) {
      setError("Password must be at least 8 characters.");
      return;
    }

    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    setIsLoading(true);
    try {
      await apiResetPassword(token, password);
      setNotice("Your password has been updated. You can now login with the new password.");
      setPassword("");
      setConfirmPassword("");
    } catch (err) {
      setError(err.message || "Unable to reset password. Please try again.");
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <main className="login-screen">
      <form className="login-card" onSubmit={handleSubmit}>
        <div className="login-mark">🔐</div>
        <h1>Reset your password</h1>
        <p>Enter a new password to complete the reset process.</p>

        {!token && <div className="error-box">Reset token is missing or invalid. Please use the link from your email.</div>}

        <label>
          New password
          <input
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            autoComplete="new-password"
            required
          />
        </label>

        <label>
          Confirm password
          <input
            type="password"
            value={confirmPassword}
            onChange={(event) => setConfirmPassword(event.target.value)}
            autoComplete="new-password"
            required
          />
        </label>

        {error && <div className="error-box">{error}</div>}
        {notice && <div className="success-box">{notice}</div>}

        <button className="primary-button" type="submit" disabled={isLoading || !token}>
          {isLoading ? "Please wait" : "Save new password"}
        </button>

        {notice && (
          <button
            className="text-button"
            type="button"
            onClick={() => { window.location.href = "/"; }}
          >
            Back to login
          </button>
        )}
      </form>
    </main>
  );
}
