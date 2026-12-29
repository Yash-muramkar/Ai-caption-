import { BadgeIndianRupee, Check, Loader2, Sparkles } from "lucide-react";

export function PricingCard({ plan, active, popular, paying, onUpgrade }) {
  const isFree = plan.price === 0;
  const features = plan.features || [];
  
  return (
    <article className={`pricing-card ${active ? "is-active" : ""} ${popular ? "is-popular" : ""}`}>
      {popular && <span className="popular-badge">Most Popular</span>}
      <div className="pricing-card-top">
        <div>
          <h3>{plan.name}</h3>
          <p>{plan.description}</p>
        </div>
        <div className="plan-icon">
          <Sparkles size={18} />
        </div>
      </div>

      <div className="plan-price">
        <strong>{isFree ? "Free" : `₹${plan.price}`}</strong>
        <span>{plan.duration}</span>
      </div>

      <ul className="feature-list">
        {features.map((feature) => (
          <li key={feature}>
            <Check size={16} />
            <span>{feature}</span>
          </li>         
        ))}
      </ul>

      <button
        className={`pricing-cta ${isFree || active ? "is-muted" : ""}`}
        type="button"
        disabled={isFree || active || !!paying}
        onClick={() => onUpgrade(plan.id)}
      >
        {paying === plan.id ? (
          <>
            <Loader2 className="spin" size={18} />
            Processing
          </>
        ) : isFree || active ? (
          "Current Plan"
        ) : (
          <>
            <BadgeIndianRupee size={18} />
            Upgrade Now
          </>
        )}
      </button>
    </article>
  );
}
