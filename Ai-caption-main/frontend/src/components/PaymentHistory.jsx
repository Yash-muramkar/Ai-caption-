import { CreditCard, ReceiptText } from "lucide-react";

function formatDate(value) {
  if (!value) return "-";
  return new Date(value).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

export function PaymentHistory({ payments = [] }) {
  return (
    <section className="payment-history-card">
      <div className="billing-section-heading">
        <div>
          <span>Billing records</span>
          <h3>Payment History</h3>
        </div>
        <ReceiptText size={20} />
      </div>

      {payments.length === 0 ? (
        <div className="empty-payment-state">
          <CreditCard size={22} />
          <span>No payments yet.</span>
        </div>
      ) : (
        <div className="payment-table-wrap">
          <table className="payment-table">
            <thead>
              <tr>
                <th>Plan</th>
                <th>Amount</th>
                <th>Status</th>
                <th>Date</th>
              </tr>
            </thead>
            <tbody>
              {payments.slice(0, 8).map((payment) => (
                <tr key={payment.id}>
                  <td>{payment.plan === 'monthly' ? 'Captionly Pro' : payment.plan === 'weekly' ? 'Captionly Go' : 'Captionly Free'}</td>
                  <td>₹{payment.amount}</td>
                  <td>
                    <span className="payment-status">{payment.status}</span>
                  </td>
                  <td>{formatDate(payment.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
