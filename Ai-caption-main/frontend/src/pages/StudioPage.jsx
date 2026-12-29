import { BarChart3, Hash, KeyRound, Link, Megaphone, Send, UserRound, WandSparkles } from "lucide-react";
 
import {
  apiAiTool,
  apiAnalytics,
  apiApiKeys,
  apiCancelSubscription,
  apiCaptionOptions,
  apiCreateApiKey,
  apiDeleteCaption,
  apiGenerateCaption,
  apiHistory,
  apiPaymentHistory,
  apiReferrals,
} from "../api/captions.js";
import { BillingPanel } from "../components/BillingPanel.jsx";
import { CaptionResult } from "../components/CaptionResult.jsx";
import { FileDropzone } from "../components/FileDropzone.jsx";
import { HistoryPanel } from "../components/HistoryPanel.jsx";
import { MediaPreview } from "../components/MediaPreview.jsx";
import { useObjectUrl } from "../hooks/useObjectUrl.js";


import { useEffect, useMemo, useRef, useState } from "react";

const defaultOptions = {
  tone: "friendly",
  length: "medium",
  platform: "instagram",
  language: "English",
  emoji_level: 2,
};

export function StudioPage({ user, onUserUpdate }) {
  const [activeTab, setActiveTab] = useState("studio");
  const [file, setFile] = useState(null);
  const [caption, setCaption] = useState("");
  const [history, setHistory] = useState([]);
  const [filters, setFilters] = useState({ q: "", platform: "" });
  const [options, setOptions] = useState(defaultOptions);
  const [availableOptions, setAvailableOptions] = useState(null);
  const [payments, setPayments] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [referrals, setReferrals] = useState(null);
  const [apiKeys, setApiKeys] = useState([]);
  const [newApiKey, setNewApiKey] = useState("");
  const [toolTopic, setToolTopic] = useState("");
  const [toolResults, setToolResults] = useState({});
  const [error, setError] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const previewUrl = useObjectUrl(file);
  
  const [timer, setTimer] = useState(0);
  const [timerActive, setTimerActive] = useState(false);
  const timerRef = useRef(null);




  const [totalCaptions, setTotalCaptions] = useState(0);


  const [showUpgradePopup, setShowUpgradePopup] = useState(false);
  const [upgradeMessage, setUpgradeMessage] = useState("");
  const tabs = useMemo(() => [
    ["studio", "Studio"],
    ["dashboard", "Dashboard"],
    ["tools", "AI Tools"],
    ["billing", "Billing"],
    ["developers", "API"],
    ...(user.is_staff ? [["admin", "Admin"]] : []),
  ], [user.is_staff]);

  useEffect(() => {
    apiCaptionOptions().then(setAvailableOptions).catch(() => setAvailableOptions(null));
    refreshHistory();
    refreshPayments();
    apiReferrals().then(setReferrals).catch(() => {});
    apiApiKeys().then((data) => setApiKeys(data.keys || [])).catch(() => {});
    if (user.is_staff) {
      apiAnalytics().then(setAnalytics).catch(() => {});
    }
  }, []);

  useEffect(() => {
    const timer = setTimeout(refreshHistory, 250);
    return () => clearTimeout(timer);
  }, [filters.q, filters.platform]);

  async function refreshHistory() {
    try {
      const data = await apiHistory(filters);
      setHistory(data.captions || []);
      setTotalCaptions(data.total || 0);
    } catch {
      setHistory([]);
    }
  }

  async function refreshPayments() {
    try {
      const data = await apiPaymentHistory();
      setPayments(data.payments || []);
    } catch {
      setPayments([]);
    }
  }

  function handleFileChange(nextFile) {
    setError("");
    if (!nextFile.type.startsWith("image/") && !nextFile.type.startsWith("video/")) {
      setError("Please select an image or video file.");
      return;
    }
    if (nextFile.size > 25 * 1024 * 1024) {
      setError("File must be 25 MB or smaller.");
      return;
    }
    setFile(nextFile);
    setCaption("");
  }

  async function generateCaption() {
    if (!file) {
      setError("Please select a file first.");
      return;
    }
    setIsLoading(true);
    setError("");
    setTimer(0);
    setTimerActive(true);
    timerRef.current = setInterval(() => {
        setTimer(prev => prev + 1);
    }, 1000);
    try {
      const data = await apiGenerateCaption(file, options);
      setCaption(data.caption || "");
      if (data.usage) onUserUpdate({ ...user, usage: data.usage });
      await refreshHistory();
    } catch (err) {
      const errorMsg = err.message || "";
      console.log("Caption generation error:", errorMsg);
      setError(errorMsg);
      if (err?.status === 402 || errorMsg.includes("limit") || errorMsg.includes("Upgrade")) {
      setUpgradeMessage(errorMsg);
      setShowUpgradePopup(true);

      }
    } finally {
      setIsLoading(false);
      clearInterval(timerRef.current);
      setTimerActive(false);
    }
  }

  async function deleteCaption(id) {
    await apiDeleteCaption(id);
    await refreshHistory();
  }

  async function runTool(tool) {
    setError("");
    try {
      const data = await apiAiTool(tool, { topic: toolTopic || caption || "Captionly AI launch", ...options });
      setToolResults((current) => ({ ...current, [tool]: data.result }));
    } catch (err) {
      setError(err.message);
    }
  }

  async function createApiKey() {
    const data = await apiCreateApiKey("Production key");
    setNewApiKey(data.api_key);
    const keys = await apiApiKeys();
    setApiKeys(keys.keys || []);
  }

  async function cancelSubscription() {
    const data = await apiCancelSubscription();
    onUserUpdate({ ...user, usage: data.subscription });
  }

  return (
    <div className="dashboard-layout">
      <nav className="tabbar">
        {tabs.map(([id, label]) => (
          <button key={id} type="button" className={activeTab === id ? "active" : ""} onClick={() => setActiveTab(id)}>
            {label}
          </button>
        ))}
      </nav>

      {activeTab === "studio" && (
        <div className="studio-grid">
          <div className="left-column">
            <FileDropzone file={file} onFileChange={handleFileChange} onClear={() => { setFile(null); setCaption(""); setError(""); }} />
            <HistoryPanel items={history} filters={filters} onFiltersChange={setFilters} onDelete={deleteCaption} />
          </div>

          <section className="panel workspace-panel">
            <div className="panel-header">
              <h2>Caption Studio</h2>
              <WandSparkles size={18} />
            </div>
            <div className="control-grid">
              <Select label="Tone" value={options.tone} items={availableOptions?.tones || ["friendly"]} onChange={(tone) => setOptions({ ...options, tone })} />
              <Select label="Length" value={options.length} items={availableOptions?.lengths || ["medium"]} onChange={(length) => setOptions({ ...options, length })} />
              <Select label="Platform" value={options.platform} items={availableOptions?.platforms || ["instagram"]} onChange={(platform) => setOptions({ ...options, platform })} />
              <Select label="Language" value={options.language} items={availableOptions?.languages || ["English"]} onChange={(language) => setOptions({ ...options, language })} />
              <label>
                Emoji level
                <input type="range" min="0" max="5" value={options.emoji_level} onChange={(event) => setOptions({ ...options, emoji_level: event.target.value })} />
              </label>
            </div>
            <MediaPreview file={file} url={previewUrl} />
            <CaptionResult caption={caption} onCaptionChange={setCaption} />
            {showUpgradePopup && (
                <div style={{position:"fixed",top:0,left:0,width:"100%",height:"100%",background:"rgba(0,0,0,0.5)",zIndex:9999,display:"flex",alignItems:"center",justifyContent:"center"}}>
                    <div style={{background:"white",borderRadius:"16px",padding:"32px",maxWidth:"400px",textAlign:"center",boxShadow:"0 20px 60px rgba(0,0,0,0.3)"}}>
                        <div style={{fontSize:"48px",marginBottom:"12px"}}>⚡</div>
                        <h3 style={{marginBottom:"8px",fontSize:"20px"}}>Limit Reached!</h3>
                        <p style={{color:"#666",marginBottom:"24px"}}>{upgradeMessage}</p>
                        <button 
                            style={{background:"#2563eb",color:"white",border:"none",borderRadius:"8px",padding:"12px 24px",fontSize:"16px",cursor:"pointer",width:"100%",marginBottom:"8px"}}
                            onClick={() => { setShowUpgradePopup(false); setActiveTab("billing"); }}>
                            Upgrade Now 🚀
                        </button>
                        <button 
                            style={{background:"transparent",border:"1px solid #ddd",borderRadius:"8px",padding:"10px 24px",fontSize:"14px",cursor:"pointer",width:"100%",color:"#666"}}
                            onClick={() => setShowUpgradePopup(false)}>
                            Maybe Later
                        </button>
                    </div>
                </div>
              )}
            {error && <div className="error-box">{error}</div>}
            {isLoading && (
    <div style={{textAlign:"center", fontSize:"14px", color:"#666", marginBottom:"8px"}}>
        ⏱️ Generating... {timer}s
    </div>
)}
            <button className="primary-button" type="button" disabled={!file || isLoading} onClick={generateCaption}>
              <WandSparkles size={19} />
              {isLoading ? "Generating caption" : "Generate caption"}
            </button>
          </section>
        </div>
      )}

      {activeTab === "dashboard" && (
        <section className="metrics-grid">
          <Metric icon={<UserRound />} label="Plan" value={
  user.usage?.plan === 'monthly' ? 'Captionly Pro' :
  user.usage?.plan === 'weekly' ? 'Captionly Go' :
  'Captionly Free'
} />
          <Metric icon={<WandSparkles />} label="Remaining captions" value={
  user.usage?.is_premium && user.usage?.plan === 'monthly' 
    ? 'Unlimited' 
    : user.usage?.free_remaining ?? 0
} />
          <Metric icon={<Hash />} label="Saved captions" value={totalCaptions} />
          <Metric icon={<Link />} label="Referral code" value={referrals?.code || user.usage?.referral_code || "-"} />
        </section>
      )}

      {activeTab === "tools" && (
        <section className="panel tools-panel">
          <div className="panel-header"><h2>AI Growth Tools</h2><Megaphone size={18} /></div>
          <textarea value={toolTopic} onChange={(event) => setToolTopic(event.target.value)} placeholder="Describe your brand, offer, product, or post idea." />
          <div className="tool-buttons">
            {["hashtags", "bio", "hook", "cta"].map((tool) => (
              <button className="secondary-button" key={tool} type="button" onClick={() => runTool(tool)}>{tool}</button>
            ))}
          </div>
          {Object.entries(toolResults).map(([tool, result]) => (
            <article className="history-item" key={tool}><strong>{tool}</strong><p>{result}</p></article>
          ))}
          {error && <div className="error-box compact">{error}</div>}
        </section>
      )}

      {activeTab === "billing" && <BillingPanel user={user} onUserUpdate={onUserUpdate} payments={payments} onCancel={cancelSubscription} onPaymentsRefresh={refreshPayments} />}

      {activeTab === "developers" && (
        <section className="panel tools-panel">
          <div className="panel-header"><h2>Public API Access</h2><KeyRound size={18} /></div>
          <button className="primary-button inline" type="button" onClick={createApiKey}>Create API key</button>
          {newApiKey && <div className="success-box api-key-box">{newApiKey}</div>}
          <div className="mini-table">
            {apiKeys.map((key) => <div key={key.id}><span>{key.name}</span><span>{key.prefix}</span><span>{key.last_used_at ? "Used" : "New"}</span></div>)}
          </div>
          
        </section>
      )}

      {activeTab === "admin" && analytics && (
        <section className="metrics-grid">
          <Metric icon={<BarChart3 />} label="Revenue" value={`INR ${analytics.revenue.total}`} />
          <Metric icon={<UserRound />} label="Users" value={analytics.users.total} />
          <Metric icon={<WandSparkles />} label="Captions" value={analytics.captions.total} />
          <Metric icon={<Send />} label="Payments" value={analytics.revenue.payments} />
        </section>
      )}
    </div>
  );
}

function Select({ label, value, items, onChange }) {
  return (
    <label>
      {label}
      <select value={value} onChange={(event) => onChange(event.target.value)}>
        {items.map((item) => <option value={item} key={item}>{item}</option>)}
      </select>
    </label>
  );
}

function Metric({ icon, label, value }) {
  return (
    <article className="metric-card">
      <div>{icon}</div>
      <span>{label}</span>
      <strong>{value}</strong>
    </article>
  );
}
