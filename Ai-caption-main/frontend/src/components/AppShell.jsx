import { LogOut, Moon, Sparkles, Sun } from "lucide-react";
import { useEffect, useState } from "react";

export function AppShell({ children, user, onLogout }) {
  const [darkMode, setDarkMode] = useState(localStorage.getItem("captionly_theme") === "dark");

  useEffect(() => {
    document.documentElement.dataset.theme = darkMode ? "dark" : "light";
    localStorage.setItem("captionly_theme", darkMode ? "dark" : "light");
  }, [darkMode]);

  return (
    <main className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark">
            <Sparkles size={22} />
          </div>
          <div>
            <h1>Captionly AI</h1>
            <p>Chit Codes Technologies LLP</p>
          </div>
        </div>

        <div className="user-box">
          <span>{user.username}</span>
          <button className="icon-button" type="button" onClick={() => setDarkMode((value) => !value)} title="Toggle dark mode">
            {darkMode ? <Sun size={18} /> : <Moon size={18} />}
          </button>
          <button className="icon-button" type="button" onClick={onLogout} title="Logout">
            <LogOut size={18} />
          </button>
        </div>
      </header>

      {children}
    </main>
  );
}
