import { BadgeIndianRupee, CheckCircle, Crown } from "lucide-react";
import { useEffect, useState } from "react";
import { apiCreatePaymentOrder, apiPlans, apiVerifyPayment } from "../api/captions.js";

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

export function BillingPanel({ user, onUserUpdate, payments = [], onCancel }) {
  const [plans, setPlans] = useState([]);
  const [razorpayKey, setRazorpayKey] = useState("");
  const [isPaying, setIsPaying] = useState("");
  const [error, setError] = useState("");

  const usage = user?.usage || {};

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

  return (
    <section className="panel billing-panel">
      <div className="panel-header">
        <h2>Plans</h2>
        <Crown size={18} />
      </div>

      <div className="usage-card">
        <strong>{usage.is_premium ? "Unlimited active" : `${usage.free_remaining ?? 0} free left`}</strong>
        <span>{usage.is_premium ? `Valid till ${new Date(usage.premium_until).toLocaleDateString()}` : "Free users get 5 caption generations."}</span>
      </div>

      <div className="plan-list">
        {plans.map((plan) => (
          <article className="plan-card" key={plan.id}>
            <div>
              <h3>{plan.name}</h3>
              <p>{plan.duration}</p>
            </div>
            <strong>{plan.price === 0 ? "Free" : `INR ${plan.price}`}</strong>
            <span>{plan.caption_limit ? `${plan.caption_limit} captions` : "Unlimited captions"}</span>
            {plan.price === 0 ? (
              <div className="included-label">
                <CheckCircle size={15} />
                Included
              </div>
            ) : (
              <button className="small-primary-button" type="button" disabled={!!isPaying} onClick={() => buyPlan(plan.id)}>
                <BadgeIndianRupee size={16} />
                {isPaying === plan.id ? "Opening" : "Buy"}
              </button>
            )}
          </article>
        ))}
      </div>

      {usage.is_premium && (
        <button className="secondary-button billing-action" type="button" onClick={onCancel}>
          Cancel subscription
        </button>
      )}

      <div className="mini-table">
        <strong>Payment history</strong>
        {payments.length === 0 && <span className="muted">No payments yet.</span>}
        {payments.slice(0, 5).map((payment) => (
          <div key={payment.id}>
            <span>{payment.plan}</span>
            <span>INR {payment.amount}</span>
            <span>{payment.status}</span>
          </div>
        ))}
      </div>

      {error && <div className="error-box compact">{error}</div>}
    </section>
  );
}
