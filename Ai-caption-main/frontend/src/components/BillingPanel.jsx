import { Crown, ShieldCheck, XCircle } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { apiCreatePaymentOrder, apiPlans, apiVerifyPayment } from "../api/captions.js";
import { ActivePlanBanner } from "./ActivePlanBanner.jsx";
import { PaymentHistory } from "./PaymentHistory.jsx";
import { PricingCard } from "./PricingCard.jsx";

function loadRazorpayScript() {
  return new Promise((resolve) => {
    if (window.Razorpay) {
      resolve(true);
      return;
    }

    const script = document.createElement("script");
    script.src = "https://checkout.razorpay.com/v1/checkout.js";
    script.onload = () => resolve(true);
    script.onerror = () => resolve(false);
    document.body.appendChild(script);
  });
}

const planCopy = {
  free: {
    name: "Captionly Free",
    description: "For testing Captionly before upgrading.",
    features: ["5 free captions", "AI-powered generation", "Basic history", "Community support"],
  },
  weekly: {
    name: "Captionly Go",
    description: "A focused weekly boost for regular posting.",
    features: ["15 premium captions", "AI-powered generation", "Priority processing", "Premium support"],
  },
  monthly: {
    name: "Captionly Pro",
    description: "Best for creators, agencies, and active brands.",
    features: ["Unlimited captions", "AI-powered generation", "Priority processing", "Premium support"],
  },

};

function normalizePlans(plans) {
  const fallbackPlans = [
    { id: "free", name: "Captionly Free", price: 0, duration: "Lifetime", caption_limit: 5 },
    { id: "weekly", name: "Captionly Go", price: 99, duration: "7 days", caption_limit: 15 },
    { id: "monthly", name: "Captionly Pro", price: 299, duration: "30 days", caption_limit: null },
  ];

  return (plans.length ? plans : fallbackPlans).map((plan) => ({
    ...plan,
    ...(planCopy[plan.id] || {}),
  }));
}

export function BillingPanel({ user, onUserUpdate, payments = [], onCancel, onPaymentsRefresh }) {
  const [plans, setPlans] = useState([]);
  const [razorpayKey, setRazorpayKey] = useState("");
  const [isPaying, setIsPaying] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const usage = user?.usage || {};
  const visiblePlans = useMemo(() => normalizePlans(plans), [plans]);
  const activePlan = usage.is_premium 
  ? (usage.plan === 'weekly' ? 'Weekly 20' : 'Unlimited') 
  : "free";

  useEffect(() => {
    async function loadPlans() {
      const data = await apiPlans();
      setPlans(data.plans || []);
      setRazorpayKey(data.razorpay_key_id || "");
    }

    loadPlans().catch((err) => setError(err.message));
  }, []);

  async function buyPlan(planId) {
    setError("");
    setSuccess("");
    setIsPaying(planId);

    try {
      const loaded = await loadRazorpayScript();
      if (!loaded) {
        throw new Error("Razorpay checkout could not load.");
      }

      const order = await apiCreatePaymentOrder(planId);
      const checkout = new window.Razorpay({
        key: order.key || razorpayKey,
        amount: order.amount,
        currency: order.currency,
        name: "Captionly AI",
        description: order.name,
        order_id: order.order_id,
        prefill: {
          name: user.username,
          email: user.email,
        },
        handler: async (response) => {
          const data = await apiVerifyPayment(response);
          onUserUpdate(data.user);
          await onPaymentsRefresh?.();
          setSuccess("Payment successful. Your active plan has been refreshed.");
          setIsPaying("");
        },
        modal: {
          ondismiss: () => setIsPaying(""),
        },
        theme: {
          color: "#2563eb",
        },
      });

      checkout.open();
    } catch (err) {
      setError(err.message);
      setIsPaying("");
    }
  }

  async function handleCancel() {
    setError("");
    setSuccess("");
    try {
      await onCancel?.();
      setSuccess("Subscription cancelled. You are back on the Free plan.");
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <section className="billing-page">
      <div className="billing-hero">
        <span className="billing-eyebrow">
          <Crown size={16} />
          Captionly Pro
        </span>
        <h2>Choose the plan that fits your content workflow</h2>
        <p>Simple pricing, premium caption generation, and a clean billing experience.</p>
      </div>

      

      {!usage.is_premium && (
        <div className="free-usage-banner">
          <ShieldCheck size={18} />
          <span>{usage.free_remaining ?? 0} free generations remaining</span>
        </div>
      )}

      <div className="pricing-grid">
        {visiblePlans.map((plan) => (
          <PricingCard
            key={plan.id}
            plan={plan}
            active={usage.is_premium ? usage.plan === plan.id : plan.id === 'free'}
            popular={plan.id === "monthly"}
            paying={isPaying}
            onUpgrade={buyPlan}
          />
        ))}
      </div>

      {success && <div className="billing-toast success">{success}</div>}
      {error && <div className="billing-toast error">{error}</div>}

      <section className="subscription-management">
        <div className="billing-section-heading">
          <div>
            <span>Subscription</span>
            <h3>Manage Plan</h3>
          </div>
          <span className={`active-plan-chip ${usage.is_premium ? "is-live" : ""}`}>
            {usage.is_premium ? "Active Plan" : "Free Plan"}
          </span>
        </div>

        <div className="subscription-details">
          <div>
            <span>Current plan</span>
            <strong>{usage.is_premium ? (usage.plan === 'weekly' ? 'Captionly Go' : 'Captionly Pro') : "Captionly Free"}</strong>
          </div>
          <div>
            <span>Expiry date</span>
            <strong>{usage.premium_until ? new Date(usage.premium_until).toLocaleDateString("en-IN") : "-"}</strong>
          </div>
          <button className="cancel-subscription-button" type="button" disabled={!usage.is_premium} onClick={handleCancel}>
            <XCircle size={18} />
            Cancel Subscription
          </button>
        </div>
      </section>

      <PaymentHistory payments={payments} />
    </section>
  );
}
