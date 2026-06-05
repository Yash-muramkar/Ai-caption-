import { Eye, EyeOff, Lock, Mail, Sparkles } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { apiForgotPassword, apiGoogleLogin, apiLogin, apiSignup } from "../api/auth.js";

const googleClientId = import.meta.env.VITE_GOOGLE_CLIENT_ID;

function loadGoogleIdentityScript() {
  return new Promise((resolve, reject) => {
    if (window.google?.accounts?.id) {
      resolve();
      return;
    }

    const existingScript = document.querySelector("script[src='https://accounts.google.com/gsi/client']");
    if (existingScript) {
      existingScript.addEventListener("load", resolve, { once: true });
      existingScript.addEventListener("error", reject, { once: true });
      return;
    }

    const script = document.createElement("script");
    script.src = "https://accounts.google.com/gsi/client";
    script.async = true;
    script.defer = true;
    script.onload = resolve;
    script.onerror = reject;
    document.head.appendChild(script);
  });
}

export function LoginPage({ onLogin }) {
  const [mode, setMode] = useState("login");
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const googleButtonRef = useRef(null);

  useEffect(() => {
    let isMounted = true;

    async function setupGoogleLogin() {
      if (!googleClientId || !googleButtonRef.current) {
        return;
      }

      try {
        await loadGoogleIdentityScript();
        if (!isMounted || !googleButtonRef.current) {
          return;
        }

        window.google.accounts.id.initialize({
          client_id: googleClientId,
          callback: async (response) => {
            setIsLoading(true);
            setError("");
            setNotice("");
            try {
              const data = await apiGoogleLogin(response.credential);
              onLogin(data.user);
            } catch (err) {
              setError(err.message);
            } finally {
              setIsLoading(false);
            }
          },
        });

        googleButtonRef.current.innerHTML = "";
        window.google.accounts.id.renderButton(googleButtonRef.current, {
          theme: "outline",
          size: "large",
          type: "standard",
          text: mode === "signup" ? "signup_with" : "continue_with",
          width: googleButtonRef.current.offsetWidth || 336,
        });
      } catch {
        if (isMounted) {
          setError("Google login could not load. Check your internet connection.");
        }
      }
    }

    setupGoogleLogin();

    return () => {
      isMounted = false;
    };
  }, [mode, onLogin]);

  async function submitAuth(event) {
    event.preventDefault();
    setIsLoading(true);
    setError("");
    setNotice("");

    try {
      const data = mode === "signup"
        ? await apiSignup(username, email, password)
        : await apiLogin(username, password);
      if (mode === "signup") {
        if (data?.verify_url) {
          window.location.href = data.verify_url;
          return;
        }
        setNotice(data.message || "Verification code sent to your email.");
        setUsername("");
        setEmail("");
        setPassword("");
        return;
      }
      onLogin(data.user);
    } catch (err) {
      setError(err.message);
    } finally {
      setIsLoading(false);
    }
  }

  async function forgotPassword() {
    setError("");
    setNotice("");
    try {
      const data = await apiForgotPassword(email || username);
      if (data?.reset_url) {
        window.location.href = data.reset_url;
        return;
      }
      setNotice("A reset link has been sent to the registered email address.");
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <main className="login-screen">
      <form className="login-card" onSubmit={submitAuth}>
        <div className="login-mark">
          <Sparkles size={24} />
        </div>
        <h1>Captionly AI</h1>
        <p>{mode === "signup" ? "Create an account and get 5 free captions." : "Login with your Captionly account."}</p>

        <div className="auth-tabs">
          <button type="button" className={mode === "login" ? "active" : ""} onClick={() => setMode("login")}>
            Login
          </button>
          <button type="button" className={mode === "signup" ? "active" : ""} onClick={() => setMode("signup")}>
            Sign up
          </button>
        </div>

        <label>
          Username or email
          <input value={username} onChange={(event) => setUsername(event.target.value)} autoComplete="username" required />
        </label>

        {mode === "signup" && (
          <label>
            Email
            <input type="email" value={email} onChange={(event) => setEmail(event.target.value)} autoComplete="email" required />
          </label>
        )}

        <label>
          Password
          <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
            <input
              type={showPassword ? "text" : "password"}
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              autoComplete={mode === "signup" ? "new-password" : "current-password"}
              required
              style={{ flex: 1 }}
            />
            <button
              type="button"
              className="text-button"
              style={{ whiteSpace: "nowrap" }}
              onClick={() => setShowPassword((value) => !value)}
              aria-label={showPassword ? "Hide password" : "Show password"}
            >
              {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
            </button>
          </div>
        </label>

        {mode === "login" && (
          <button
            type="button"
            className="text-button"
            onClick={forgotPassword}
            style={{ marginTop: "8px" }}
          >
            Forgot password
          </button>
        )}

        {error && <div className="error-box">{error}</div>}
        {notice && <div className="success-box">{notice}</div>}

        <button className="primary-button" type="submit" disabled={isLoading}>
          <Lock size={18} />
          {isLoading ? "Please wait" : mode === "signup" ? "Create account" : "Login"}
        </button>

        <div className="divider">or</div>

        <div className="google-login-slot">
          {googleClientId ? (
            <div ref={googleButtonRef} />
          ) : (
            <div className="config-box">Set VITE_GOOGLE_CLIENT_ID to enable Google login.</div>
          )}
        </div>
      </form>
    </main>
  );
}
