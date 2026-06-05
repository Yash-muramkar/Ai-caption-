import { Clock, Copy, Search, Trash2 } from "lucide-react";

export function HistoryPanel({ items, filters, onFiltersChange, onDelete }) {
  return (
    <section className="panel history-panel">
      <div className="panel-header">
        <h2>History</h2>
        <Clock size={18} />
      </div>

      <div className="filter-grid">
        <label>
          <Search size={15} />
          <input value={filters.q} onChange={(event) => onFiltersChange({ ...filters, q: event.target.value })} placeholder="Search captions" />
        </label>
        <select value={filters.platform} onChange={(event) => onFiltersChange({ ...filters, platform: event.target.value })}>
          <option value="">All platforms</option>
          <option value="instagram">Instagram</option>
          <option value="linkedin">LinkedIn</option>
          <option value="twitter">X/Twitter</option>
          <option value="facebook">Facebook</option>
          <option value="youtube">YouTube</option>
          <option value="tiktok">TikTok</option>
        </select>
      </div>

      <div className="history-list">
        {items.length === 0 && <p className="muted">No captions yet.</p>}
        {items.map((item) => (
          <article className="history-item" key={item.id}>
            <p>{item.caption}</p>
            <button
              className="text-button"
              type="button"
              onClick={() => navigator.clipboard.writeText(item.caption)}
            >
              <Copy size={15} />
              Copy
            </button>
            <button className="text-button danger" type="button" onClick={() => onDelete(item.id)}>
              <Trash2 size={15} />
              Delete
            </button>
          </article>
        ))}
      </div>
    </section>
  );
}
