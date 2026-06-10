import { CheckCircle2, Crown, CalendarDays } from "lucide-react";

function formatDate(value) {
  if (!value) return "Not available";
  return new Date(value).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

export function ActivePlanBanner({ usage }) {
  if (!usage?.is_premium) return null;

  return (
    <section className="active-plan-banner">
      <div className="active-plan-icon">
        <Crown size={22} />
      </div>
      <div>
        <span className="active-plan-badge">
          <CheckCircle2 size={15} />
          Active Plan
        </span>
        <h3>
          {usage.plan === 'weekly' ? 'Captionly Go Active' : 'Captionly Pro Active'}
        </h3>      
        <p>
          <CalendarDays size={16} />
          Valid till: {formatDate(usage.premium_until)}
        </p>
      </div>
    </section>
  );
}
