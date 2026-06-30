import React, { useState, useEffect } from 'react';
import './App.css';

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

const API_URL = 'http://localhost:8000';

const App: React.FC = () => {
  const [feedbacks, setFeedbacks] = useState<Feedback[]>([]);
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(false);
  const [filterCategory, setFilterCategory] = useState<string>('');
  const [filterSource, setFilterSource] = useState<string>('');
  const [searchText, setSearchText] = useState<string>('');
  const [showForm, setShowForm] = useState(false);

  const [formData, setFormData] = useState({
    customer_name: '',
    source: 'email',
    message: '',
    category: '',
  });

  // Fetch feedbacks and stats on load
  useEffect(() => {
    fetchFeedbacks();
    fetchStats();
  }, []);

  // Fetch when filters change
  useEffect(() => {
    fetchFeedbacks();
  }, [filterCategory, filterSource, searchText]);

  const fetchFeedbacks = async () => {
    try {
      setLoading(true);
      const params = new URLSearchParams();
      if (filterCategory) params.append('category', filterCategory);
      if (filterSource) params.append('source', filterSource);
      if (searchText) params.append('search_text', searchText);

      const response = await fetch(`${API_URL}/feedbacks?${params}`);
      const data = await response.json();
      setFeedbacks(data);
    } catch (error) {
      console.error('Error fetching feedbacks:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchStats = async () => {
    try {
      const response = await fetch(`${API_URL}/stats`);
      const data = await response.json();
      setStats(data);
    } catch (error) {
      console.error('Error fetching stats:', error);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const response = await fetch(`${API_URL}/feedbacks`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          customer_name: formData.customer_name,
          source: formData.source,
          message: formData.message,
          category: formData.category || null,
        }),
      });

      if (response.ok) {
        setFormData({ customer_name: '', source: 'email', message: '', category: '' });
        setShowForm(false);
        fetchFeedbacks();
        fetchStats();
      }
    } catch (error) {
      console.error('Error submitting feedback:', error);
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await fetch(`${API_URL}/feedbacks/${id}`, { method: 'DELETE' });
      fetchFeedbacks();
      fetchStats();
    } catch (error) {
      console.error('Error deleting feedback:', error);
    }
  };

  const getCategoryColor = (category: string): string => {
    const colors: { [key: string]: string } = {
      'Bug': '#ff6b6b',
      'Feature Request': '#4ecdc4',
      'Complaint': '#ffa500',
      'Praise': '#51cf66',
    };
    return colors[category] || '#999';
  };

  return (
    <div className="container">
      <header className="header">
        <h1> Customer Feedback Intelligence Dashboard</h1>
        <p>Unified feedback analysis with NLP categorization</p>
      </header>

      {/* Statistics Cards */}
      {stats && (
        <div className="stats-container">
          <div className="stat-card">
            <h3>Total Feedbacks</h3>
            <p className="stat-value">{stats.total_feedbacks}</p>
          </div>

          {stats.category_stats.map((cat) => (
            <div key={cat.category} className="stat-card">
              <div className="category-badge" style={{ backgroundColor: getCategoryColor(cat.category) }}>
                {cat.category}
              </div>
              <p className="stat-value">{cat.count}</p>
              <p className="stat-percent">{cat.percentage}%</p>
            </div>
          ))}
        </div>
      )}

      {/* Analytics Chart */}
      {stats && stats.category_stats.length > 0 && (
        <div className="chart-container">
          <h2>Category Distribution</h2>
          <div className="pie-chart">
            {stats.category_stats.map((cat) => (
              <div
                key={cat.category}
                className="pie-slice"
                style={{
                  width: `${cat.percentage}%`,
                  backgroundColor: getCategoryColor(cat.category),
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
                  style={{ backgroundColor: getCategoryColor(cat.category) }}
                />
                <span>{cat.category} ({cat.count})</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Filters and Search */}
      <div className="filters-section">
        <button className="btn-primary" onClick={() => setShowForm(!showForm)}>
          {showForm ? '✖ Cancel' : '➕ Add New Feedback'}
        </button>

        {showForm && (
          <form className="feedback-form" onSubmit={handleSubmit}>
            <input
              type="text"
              placeholder="Customer Name"
              value={formData.customer_name}
              onChange={(e) => setFormData({ ...formData, customer_name: e.target.value })}
              required
            />
            <select
              value={formData.source}
              onChange={(e) => setFormData({ ...formData, source: e.target.value })}
            >
              <option value="email">Email</option>
              <option value="chat">Chat</option>
              <option value="survey">Survey</option>
              <option value="phone">Phone</option>
              <option value="social">Social Media</option>
            </select>
            <textarea
              placeholder="Feedback message..."
              value={formData.message}
              onChange={(e) => setFormData({ ...formData, message: e.target.value })}
              required
            />
            <select
              value={formData.category}
              onChange={(e) => setFormData({ ...formData, category: e.target.value })}
            >
              <option value="">Auto-detect Category</option>
              <option value="Bug">Bug</option>
              <option value="Feature Request">Feature Request</option>
              <option value="Complaint">Complaint</option>
              <option value="Praise">Praise</option>
            </select>
            <button type="submit" className="btn-submit">Submit Feedback</button>
          </form>
        )}

        <div className="filter-controls">
          <input
            type="text"
            placeholder=" Search feedback..."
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

      {/* Feedbacks List */}
      <div className="feedbacks-section">
        <h2> Feedback List ({feedbacks.length})</h2>
        {loading ? (
          <p>Loading...</p>
        ) : feedbacks.length === 0 ? (
          <p className="no-data">No feedbacks found</p>
        ) : (
          <div className="feedback-list">
            {feedbacks.map((fb) => (
              <div key={fb.id} className="feedback-item">
                <div className="feedback-header">
                  <h3>{fb.customer_name}</h3>
                  <span
                    className="category-badge"
                    style={{ backgroundColor: getCategoryColor(fb.category) }}
                  >
                    {fb.category}
                  </span>
                </div>
                <p className="source-info">📧 {fb.source} • {new Date(fb.created_at).toLocaleDateString()}</p>
                <p className="message">{fb.message}</p>
                <button
                  className="btn-delete"
                  onClick={() => handleDelete(fb.id)}
                >
                  🗑️ Delete
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default App;
