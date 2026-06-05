import { useEffect, useState } from "react";
import { AppShell } from "./components/AppShell.jsx";
import { LoginPage } from "./pages/LoginPage.jsx";
import { ResetPasswordPage } from "./pages/ResetPasswordPage.jsx";
import { VerifyEmailPage } from "./pages/VerifyEmailPage.jsx";
import { StudioPage } from "./pages/StudioPage.jsx";
import { apiMe } from "./api/auth.js";
import { clearToken, getToken } from "./api/tokenStore.js";

export default function App() {
  const [user, setUser] = useState(null);
  const [isBooting, setIsBooting] = useState(true);

  useEffect(() => {
    async function boot() {
      if (!getToken()) {
        setIsBooting(false);
        return;
      }

      try {
        const data = await apiMe();
        setUser(data.user);
      } catch {
        clearToken();
      } finally {
        setIsBooting(false);
      }
    }

    boot();
  }, []);

  if (isBooting) {
    return <div className="boot-screen">Loading Captionly AI</div>;
  }

  const pathname = window.location.pathname;
  if (pathname === "/reset-password") {
    return <ResetPasswordPage />;
  }

  if (pathname === "/verify-email") {
    return <VerifyEmailPage />;
  }

  if (!user) {
    return <LoginPage onLogin={setUser} />;
  }

  return (
    <AppShell user={user} onLogout={() => {
      clearToken();
      setUser(null);
    }}>
      <StudioPage user={user} onUserUpdate={setUser} />
    </AppShell>
  );
}
