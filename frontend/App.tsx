import React, { useState, useEffect, useRef } from 'react';
import './App.css';

// These mirror exactly what the backend sends back — if the API shape
// ever changes, TypeScript will tell us here before anything breaks at runtime.
interface Feedback {
  id: string;
  customer_name: string;
  source: string;
  message: string;
  category: string;
  created_at: string;
}

interface CategoryStats {
  category: string;
  count: number;
  percentage: number;
}

interface DashboardStats {
  total_feedbacks: number;
  category_stats: CategoryStats[];
  sources: { [key: string]: number };
}

// Read the API URL from the environment so we can point at different
// backends without touching the code. Falls back to localhost for local dev.
const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000';

// One place to manage category colors so the table, charts, and
// stat cards all stay visually consistent with each other.
const CATEGORY_COLORS: { [key: string]: string } = {
  'Bug': '#ff6b6b',
  'Feature Request': '#4ecdc4',
  'Complaint': '#ffa500',
  'Praise': '#51cf66',
};

const SOURCE_ICONS: { [key: string]: string } = {
  email: '📧', chat: '💬', survey: '📋', phone: '📞', social: '🌐',
};

const App: React.FC = () => {
  const [feedbacks, setFeedbacks] = useState<Feedback[]>([]);
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [filterCategory, setFilterCategory] = useState('');
  const [filterSource, setFilterSource] = useState('');
  const [searchText, setSearchText] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  // We hold a ref to the search debounce timer so we can cancel it
  // if the user types another character before it fires.
  const searchDebounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const [formData, setFormData] = useState({
    customer_name: '',
    source: 'email',
    message: '',
    category: '',
  });

  // Load everything fresh when the page first opens.
  useEffect(() => {
    fetchFeedbacks();
    fetchStats();
  }, []);

  // Re-fetch immediately when the category or source filter changes.
  useEffect(() => {
    fetchFeedbacks();
  }, [filterCategory, filterSource]);

  // For the search box we wait 300ms after the user stops typing before
  // hitting the API — otherwise we'd fire a request on every single keystroke.
  useEffect(() => {
    if (searchDebounceRef.current) clearTimeout(searchDebounceRef.current);
    searchDebounceRef.current = setTimeout(() => fetchFeedbacks(), 300);
    return () => {
      if (searchDebounceRef.current) clearTimeout(searchDebounceRef.current);
    };
  }, [searchText]);

  const fetchFeedbacks = async () => {
    try {
      setLoading(true);
      setError(null);

      const params = new URLSearchParams();
      if (filterCategory) params.append('category', filterCategory);
      if (filterSource) params.append('source', filterSource);
      if (searchText) params.append('search_text', searchText);

      const res = await fetch(`${API_URL}/feedbacks?${params}`);
      if (!res.ok) throw new Error(`Could not load feedbacks (${res.status})`);
      setFeedbacks(await res.json());
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong loading feedbacks.');
    } finally {
      setLoading(false);
    }
  };

  const fetchStats = async () => {
    try {
      const res = await fetch(`${API_URL}/stats`);
      if (!res.ok) throw new Error(`Could not load stats (${res.status})`);
      setStats(await res.json());
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong loading stats.');
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      setSubmitting(true);
      setError(null);

      const res = await fetch(`${API_URL}/feedbacks`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          customer_name: formData.customer_name,
          source: formData.source,
          message: formData.message,
          // Sending null tells the backend to auto-detect the category via NLP.
          category: formData.category || null,
        }),
      });

      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body.detail ?? `Submission failed (${res.status})`);
      }

      // Clear the form and close it, then refresh the list and charts.
      setFormData({ customer_name: '', source: 'email', message: '', category: '' });
      setShowForm(false);
      fetchFeedbacks();
      fetchStats();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong submitting the feedback.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (id: string) => {
    // Ask first — accidental deletes are annoying and there's no undo.
    if (!window.confirm('Are you sure you want to delete this feedback?')) return;
    try {
      setError(null);
      const res = await fetch(`${API_URL}/feedbacks/${id}`, { method: 'DELETE' });
      // 204 means success with no body — that's the correct response for a DELETE.
      if (!res.ok && res.status !== 204) throw new Error(`Delete failed (${res.status})`);
      fetchFeedbacks();
      fetchStats();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong deleting the feedback.');
    }
  };

  const handleRecategorize = async (id: string) => {
    // Useful when you want to re-run the NLP on an old entry,
    // for example after updating the keyword lists.
    try {
      setError(null);
      const res = await fetch(`${API_URL}/feedbacks/${id}/categorize`, { method: 'POST' });
      if (!res.ok) throw new Error(`Re-categorization failed (${res.status})`);
      fetchFeedbacks();
      fetchStats();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong re-categorizing.');
    }
  };

  return (
    <div className="container">
      <header className="header">
        <h1>🧠 Customer Feedback Intelligence Dashboard</h1>
        <p>All your customer feedback in one place, automatically sorted by what it's actually about.</p>
      </header>

      {/* Show errors at the top so they're hard to miss, with an easy dismiss button. */}
      {error && (
        <div className="error-banner" role="alert">
          ⚠️ {error}
          <button className="error-close" onClick={() => setError(null)}>✕</button>
        </div>
      )}

      {/* Summary cards — one for the total, one per category, one per source. */}
      {stats && (
        <div className="stats-container">
          <div className="stat-card total">
            <h3>Total Feedbacks</h3>
            <p className="stat-value">{stats.total_feedbacks}</p>
          </div>

          {stats.category_stats.map((cat) => (
            <div
              key={cat.category}
              className="stat-card"
              style={{ borderLeftColor: CATEGORY_COLORS[cat.category] }}
            >
              <h3>{cat.category}</h3>
              <p className="stat-value" style={{ color: CATEGORY_COLORS[cat.category] }}>
                {cat.count}
              </p>
              <p className="stat-percent">{cat.percentage}%</p>
            </div>
          ))}

          {Object.entries(stats.sources).map(([src, count]) => (
            <div key={src} className="stat-card source-card">
              <h3>{SOURCE_ICONS[src] ?? '📌'} {src}</h3>
              <p className="stat-value">{count}</p>
            </div>
          ))}
        </div>
      )}

      {/* Bar chart + stacked strip — gives a quick visual sense of the breakdown. */}
      {stats && stats.category_stats.length > 0 && (
        <div className="chart-container">
          <h2>Category Distribution</h2>

          <div className="bar-chart">
            {stats.category_stats.map((cat) => (
              <div key={cat.category} className="bar-group">
                <div className="bar-label">{cat.category}</div>
                <div className="bar-track">
                  <div
                    className="bar-fill"
                    style={{
                      width: `${cat.percentage}%`,
                      backgroundColor: CATEGORY_COLORS[cat.category],
                    }}
                    title={`${cat.percentage}%`}
                  />
                  <span className="bar-value">{cat.count} ({cat.percentage}%)</span>
                </div>
              </div>
            ))}
          </div>

          {/* The stacked strip gives a proportional at-a-glance view. */}
          <div className="pie-chart" style={{ marginTop: '20px' }}>
            {stats.category_stats.map((cat) => (
              <div
                key={cat.category}
                className="pie-slice"
                style={{
                  width: `${cat.percentage}%`,
                  backgroundColor: CATEGORY_COLORS[cat.category],
                }}
                title={`${cat.category}: ${cat.percentage}%`}
              />
            ))}
          </div>

          <div className="legend">
            {stats.category_stats.map((cat) => (
              <div key={cat.category} className="legend-item">
                <span
                  className="legend-color"
                  style={{ backgroundColor: CATEGORY_COLORS[cat.category] }}
                />
                <span>{cat.category} ({cat.count})</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Filters, search, and the add-feedback form all live in this section. */}
      <div className="filters-section">
        <div className="filters-top">
          <button className="btn-primary" onClick={() => setShowForm(!showForm)}>
            {showForm ? '✖ Cancel' : '➕ Add Feedback'}
          </button>

          <div className="filter-controls">
            <input
              type="text"
              placeholder="🔍 Search feedback..."
              value={searchText}
              onChange={(e) => setSearchText(e.target.value)}
              className="search-input"
            />
            <select
              value={filterCategory}
              onChange={(e) => setFilterCategory(e.target.value)}
              className="filter-select"
            >
              <option value="">All Categories</option>
              <option value="Bug">Bug</option>
              <option value="Feature Request">Feature Request</option>
              <option value="Complaint">Complaint</option>
              <option value="Praise">Praise</option>
            </select>
            <select
              value={filterSource}
              onChange={(e) => setFilterSource(e.target.value)}
              className="filter-select"
            >
              <option value="">All Sources</option>
              <option value="email">Email</option>
              <option value="chat">Chat</option>
              <option value="survey">Survey</option>
              <option value="phone">Phone</option>
              <option value="social">Social Media</option>
            </select>
          </div>
        </div>

        {showForm && (
          <form className="feedback-form" onSubmit={handleSubmit}>
            <input
              type="text"
              placeholder="Customer Name *"
              value={formData.customer_name}
              onChange={(e) => setFormData({ ...formData, customer_name: e.target.value })}
              required
            />
            <select
              value={formData.source}
              onChange={(e) => setFormData({ ...formData, source: e.target.value })}
            >
              <option value="email">📧 Email</option>
              <option value="chat">💬 Chat</option>
              <option value="survey">📋 Survey</option>
              <option value="phone">📞 Phone</option>
              <option value="social">🌐 Social Media</option>
            </select>
            <select
              value={formData.category}
              onChange={(e) => setFormData({ ...formData, category: e.target.value })}
            >
              <option value="">🤖 Auto-detect Category</option>
              <option value="Bug">🐛 Bug</option>
              <option value="Feature Request">✨ Feature Request</option>
              <option value="Complaint">😠 Complaint</option>
              <option value="Praise">🌟 Praise</option>
            </select>
            <textarea
              placeholder="Write the feedback message here... leave the category on Auto-detect and the NLP engine will figure it out."
              value={formData.message}
              onChange={(e) => setFormData({ ...formData, message: e.target.value })}
              required
            />
            <button type="submit" className="btn-submit" disabled={submitting}>
              {submitting ? 'Saving...' : '✔ Submit Feedback'}
            </button>
          </form>
        )}
      </div>

      {/* The main feedback table. Each row has a re-categorize and a delete button. */}
      <div className="feedbacks-section">
        <h2>📋 Feedback List ({feedbacks.length})</h2>

        {loading ? (
          <div className="loading-spinner">Loading...</div>
        ) : feedbacks.length === 0 ? (
          <p className="no-data">Nothing here yet — try adjusting your filters or add some feedback.</p>
        ) : (
          <table className="feedback-table">
            <thead>
              <tr>
                <th>Customer</th>
                <th>Source</th>
                <th>Message</th>
                <th>Category</th>
                <th>Date</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {feedbacks.map((fb) => (
                <tr key={fb.id}>
                  <td className="td-name">{fb.customer_name}</td>
                  <td>
                    <span className="source-badge">
                      {SOURCE_ICONS[fb.source] ?? '📌'} {fb.source}
                    </span>
                  </td>
                  <td className="td-message">{fb.message}</td>
                  <td>
                    <span
                      className="category-badge"
                      style={{ backgroundColor: CATEGORY_COLORS[fb.category] ?? '#999' }}
                    >
                      {fb.category}
                    </span>
                  </td>
                  <td className="td-date">
                    {new Date(fb.created_at).toLocaleDateString()}
                  </td>
                  <td className="td-actions">
                    <button
                      className="btn-recat"
                      onClick={() => handleRecategorize(fb.id)}
                      title="Re-run NLP on this message"
                    >
                      🔄
                    </button>
                    <button
                      className="btn-delete"
                      onClick={() => handleDelete(fb.id)}
                      title="Delete this feedback"
                    >
                      🗑️
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
};

export default App;
