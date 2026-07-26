# Customer Feedback Intelligence Dashboard

Built by: [Your Name]
Old Airport Munteha Building, 2nd Floor, Addis Ababa

---

I built this because managing customer feedback across email, chat, surveys, phone calls, and social media is genuinely painful. Messages pile up, nobody agrees on what counts as a bug versus a complaint, and important patterns get buried. This project solves that by pulling everything into one place and letting a small NLP engine do the sorting automatically.

When someone submits feedback, the system reads the message, figures out whether it's a Bug, Feature Request, Complaint, or Praise, and stores it with that label — no manual tagging needed. The dashboard then shows you the breakdown visually so you can actually see what your customers are saying at a glance.

---

## What's inside

```
feedback-dashboard/
├── backend/
│   ├── main.py              — all the API endpoints live here
│   ├── database.py          — database models and connection setup
│   ├── schemas.py           — request/response shapes (Pydantic)
│   ├── nlp_categorizer.py   — the NLP logic that reads and labels messages
│   ├── requirements.txt     — Python packages needed
│   └── feedback.db          — SQLite file, created automatically on first run
├── frontend/
│   ├── App.tsx              — the whole React app in one component
│   ├── App.css              — all the styling
│   ├── main.tsx             — React entry point
│   ├── index.html           — HTML shell
│   ├── vite.config.ts       — Vite config with dev proxy
│   ├── .env                 — where you set the API URL
│   └── package.json
├── README.md                — you're reading it
├── DESIGN.md                — why I made the choices I made
└── DIAGRAMS.md              — data flow and architecture diagrams
```

---

## Tech choices at a glance

| What | How |
|------|-----|
| Backend | FastAPI (Python 3.9+) |
| Database | SQLite for dev, PostgreSQL for production |
| ORM | SQLAlchemy 2.0 |
| Input validation | Pydantic v2 |
| NLP | TextBlob + NLTK |
| API server | Uvicorn |
| Frontend | React 18 + TypeScript |
| Build tool | Vite |
| Styling | Plain CSS with variables |

---

## Running it locally

You'll need Python 3.9+ and Node.js 16+ installed. That's it.

### Start the backend

```bash
cd feedback-dashboard/backend

# Set up a virtual environment so packages don't pollute your system
python3 -m venv venv
source venv/bin/activate        # on Windows: venv\Scripts\activate

# Install everything
pip install -r requirements.txt

# Download the NLTK language data TextBlob needs (only have to do this once)
python3 -c "import nltk; nltk.download('punkt'); nltk.download('averaged_perceptron_tagger')"

# Start the server
python3 main.py
```

The backend starts at **http://localhost:8000**. You can poke around the auto-generated API docs at **http://localhost:8000/docs** — it's a full interactive Swagger UI where you can test every endpoint without writing any code.

### Start the frontend

Open a second terminal tab and run:

```bash
cd feedback-dashboard/frontend
npm install
npm run dev
```

The dashboard opens at **http://localhost:5173**. Both servers need to be running at the same time.

### Try it out

1. Hit **➕ Add Feedback** in the top left
2. Type a customer name, pick a source (email, chat, etc.), and write a message
3. Leave the category dropdown on **Auto-detect** — the NLP engine will figure it out
4. Click **Submit Feedback**
5. Watch the table and charts update immediately

If you want to override the auto-detection, just pick a category manually before submitting.

---

## Environment variables

The frontend reads the backend URL from `frontend/.env`:

```
VITE_API_URL=http://localhost:8000
```

The backend reads the database connection from the environment. If you don't set anything, it defaults to SQLite (a local file). For PostgreSQL:

```bash
export DATABASE_URL=postgresql://user:password@localhost/feedback_db
python3 main.py
```

No code changes needed — SQLAlchemy handles the rest.

### Building for production

```bash
cd frontend
npm run build
# Compiled output lands in frontend/dist/
```

---

## API reference

Everything lives under `http://localhost:8000`. The full interactive docs are at `/docs`.

| Method | Path | What it does |
|--------|------|--------------|
| GET | `/` | Health check — just returns "operational" |
| POST | `/feedbacks` | Submit a new feedback entry |
| GET | `/feedbacks` | List feedbacks, with optional filters |
| GET | `/feedbacks/{id}` | Fetch one specific feedback by ID |
| DELETE | `/feedbacks/{id}` | Remove a feedback entry |
| POST | `/feedbacks/{id}/categorize` | Re-run NLP on an existing entry |
| GET | `/stats` | Get category and source breakdowns |

### Submitting feedback

```json
POST /feedbacks

{
  "customer_name": "John Doe",
  "source": "email",
  "message": "The app keeps crashing on startup after the latest update.",
  "category": null
}
```

`source` has to be one of: `email`, `chat`, `survey`, `phone`, `social`

`category` is optional. Pass `null` and the NLP engine picks it. If you pass a value, it must be one of: `Bug`, `Feature Request`, `Complaint`, `Praise`

The response comes back like this:

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "customer_name": "John Doe",
  "source": "email",
  "message": "The app keeps crashing on startup after the latest update.",
  "category": "Bug",
  "created_at": "2026-06-19T10:00:00Z"
}
```

### Filtering the list

```
GET /feedbacks?category=Bug&source=email&search_text=crash&skip=0&limit=50
```

All parameters are optional. Mix and match however you need.

| Parameter | What it does |
|-----------|--------------|
| `category` | Only return feedbacks with this category |
| `source` | Only return feedbacks from this source |
| `search_text` | Search inside the message text |
| `skip` | How many records to skip (for pagination) |
| `limit` | How many to return, max 100 |

### Stats endpoint

```
GET /stats
```

Returns something like:

```json
{
  "total_feedbacks": 100,
  "category_stats": [
    { "category": "Bug", "count": 25, "percentage": 25.0 },
    { "category": "Feature Request", "count": 30, "percentage": 30.0 },
    { "category": "Complaint", "count": 20, "percentage": 20.0 },
    { "category": "Praise", "count": 25, "percentage": 25.0 }
  ],
  "sources": {
    "email": 40,
    "chat": 35,
    "survey": 15,
    "phone": 10
  }
}
```

---

## Data model

Every feedback record looks like this:

```json
{
  "id": "uuid-v4-string",
  "customer_name": "John Doe",
  "source": "email",
  "message": "The app keeps crashing on startup after the latest update.",
  "category": "Bug",
  "created_at": "2026-06-19T10:00:00Z"
}
```

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID string | Auto-generated, never repeats |
| `customer_name` | string | 1 to 100 characters |
| `source` | string | One of: email, chat, survey, phone, social |
| `message` | string | The actual feedback text, up to 5000 characters |
| `category` | string | Bug, Feature Request, Complaint, or Praise |
| `created_at` | ISO datetime | Set automatically in UTC |

---

## How the NLP categorization works

When you submit feedback without a category, the backend runs the message through a two-step process:

**Step 1 — Keyword matching.** The categorizer checks the message against four keyword lists, one per category. It counts how many matches it finds in each.

**Step 2 — Sentiment boost.** TextBlob reads the overall tone of the message and gives a polarity score between -1 (very negative) and +1 (very positive). If the score is strongly positive, it bumps up the Praise count. If it's strongly negative, it bumps up Complaint.

**Step 3 — Pick the winner.** Whichever category scored highest wins. If everything scores zero (the message is too vague or unusual), it defaults to Complaint.

Some examples of how it plays out:

| Message | What the system assigns |
|---------|------------------------|
| "The app crashes on startup" | Bug |
| "Please add dark mode support" | Feature Request |
| "I'm very disappointed with the slow performance" | Complaint |
| "I love this app, it's amazing!" | Praise |

You can also re-run the NLP on any existing entry using the 🔄 button in the dashboard, or by calling `POST /feedbacks/{id}/categorize` directly.
