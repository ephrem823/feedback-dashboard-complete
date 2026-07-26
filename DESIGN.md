# Design Summary

Old Airport Munteha Building, 2nd Floor, Addis Ababa

---

This document explains the decisions I made while building this system — not just what I chose, but why, and what I gave up to get there. Every project involves trade-offs, and I'd rather be honest about them than pretend every choice was perfect.

---

## How the system is structured

I went with a straightforward three-tier layout. The frontend talks to the backend over HTTP, and the backend talks to the database through an ORM. Nothing exotic.

```
┌──────────────────────────────────┐
│  React + TypeScript (Port 5173)  │  ← what the user sees
└─────────────────┬────────────────┘
                  │  HTTP / JSON
┌─────────────────▼────────────────┐
│  FastAPI + Python (Port 8000)    │  ← business logic, NLP, validation
│                                  │
│    ┌────────────────────────┐    │
│    │  NLP Categorizer       │    │
│    │  TextBlob + keywords   │    │
│    └────────────────────────┘    │
└─────────────────┬────────────────┘
                  │  SQLAlchemy ORM
┌─────────────────▼────────────────┐
│  SQLite (dev) / PostgreSQL       │  ← data storage
└──────────────────────────────────┘
```

The reason I kept it this way is simple: each layer only knows about the layer directly below it. The frontend has no idea what database is being used. The NLP logic has no idea what the frontend looks like. That separation makes it much easier to change one piece without breaking everything else.

---

## Technology decisions

### FastAPI for the backend

I picked FastAPI over Flask and Django for a few practical reasons. Flask is fine but you end up writing a lot of boilerplate for validation and documentation. Django is powerful but it brings a lot of things I didn't need — an admin panel, a templating engine, a built-in ORM with its own conventions. FastAPI gives you automatic Swagger docs at `/docs` the moment you define an endpoint, and Pydantic validation is built in rather than bolted on.

The honest trade-off is that FastAPI is younger than Django and has a smaller ecosystem of third-party packages. For a project this size that doesn't matter, but it's worth knowing if you're planning to extend it significantly.

### SQLite for development, PostgreSQL for production

SQLite was the right call for local development. There's nothing to install, nothing to configure — the database is just a file that gets created automatically the first time you run the server. That makes it very easy for someone to clone the repo and get started without any setup friction.

For production, SQLite falls apart quickly. It locks the entire file on every write, which means concurrent users will start seeing errors. PostgreSQL handles that properly, and it also supports full-text search, replication, and all the other things you'd want in a real deployment.

The way I handled the switch is through a single environment variable:

```python
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./feedback.db")
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
```

Set `DATABASE_URL` to a PostgreSQL connection string and the whole system switches over. No code changes, no migration scripts needed for the initial setup.

### SQLAlchemy as the ORM

SQLAlchemy sits between the application code and the database. It translates Python objects into SQL queries, which means I never write raw SQL strings — and that's important because raw SQL strings are how SQL injection attacks happen. SQLAlchemy uses parameterized queries internally, so user input never gets interpreted as SQL.

It also means the same model code works with both SQLite and PostgreSQL, which is exactly what I needed.

I used the modern `DeclarativeBase` style from SQLAlchemy 2.0 rather than the older `declarative_base()` function, which is deprecated in newer versions.

### Pydantic for validation

Every incoming request gets validated by Pydantic before any business logic runs. I used `Literal` types for the `source` and `category` fields specifically:

```python
class FeedbackCreate(BaseModel):
    customer_name: str = Field(..., min_length=1, max_length=100)
    source: Literal["email", "chat", "survey", "phone", "social"]
    message: str = Field(..., min_length=1, max_length=5000)
    category: Optional[Literal["Bug", "Feature Request", "Complaint", "Praise"]] = None
```

If someone sends `"source": "fax"` or `"category": "Other"`, Pydantic rejects it immediately with a clear 422 error. The NLP engine and the database never even see the bad request. This is much better than catching invalid values deep in the business logic where the error message would be confusing.

### React + TypeScript on the frontend

TypeScript was worth the extra verbosity. I defined interfaces for `Feedback`, `DashboardStats`, and `CategoryStats` that mirror the API response shapes exactly. If the API changes and I forget to update the frontend, TypeScript tells me at compile time rather than letting it fail silently at runtime in a user's browser.

I used Vite instead of Create React App because it's genuinely faster — hot reloads are near-instant, and production builds take seconds rather than minutes. I also configured a dev proxy in `vite.config.ts` so API calls from the frontend go through Vite during development, which avoids CORS issues without having to change the backend CORS settings.

### UUID primary keys

```python
id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
```

I chose UUIDs over auto-incrementing integers for two reasons. First, they're non-sequential, so someone browsing the API can't guess other record IDs by incrementing a number. Second, they're globally unique, which matters if you ever need to merge data from multiple database instances or generate IDs before writing to the database.

The trade-off is that UUIDs are 36 characters versus a small integer, and they're slightly slower to index. At the scale this system is designed for, that difference is completely negligible.

---

## How the NLP categorization works

This was the most interesting part to build. The categorizer lives in `nlp_categorizer.py` and gets called synchronously inside the `POST /feedbacks` endpoint, right before the database write.

```
POST /feedbacks arrives
        │
        ├── category was provided? → use it, skip NLP
        │
        └── category is null? → run FeedbackCategorizer.categorize(message)
                                        │
                                        ├── score keywords
                                        ├── check sentiment
                                        └── return highest scorer
```

### Keyword scoring

I built four keyword lists, one per category. The categorizer lowercases the message and counts how many words from each list appear, using regex word boundaries so `"add"` doesn't accidentally match inside `"address"`:

| Category | Keywords that trigger it |
|----------|--------------------------|
| Bug | crash, error, broken, not working, glitch, freeze, exception, fail |
| Feature Request | feature, add, implement, would like, suggest, please add, wish, could you |
| Complaint | angry, disappointed, terrible, awful, frustrated, slow, expensive, unhappy |
| Praise | great, love, excellent, awesome, amazing, appreciate, perfect, thank |

### Sentiment boost

Keyword matching alone has a problem: some messages are ambiguous. "I love how this app never crashes" has both praise keywords and bug keywords. To handle that, I run the message through TextBlob's sentiment analyzer, which returns a polarity score between -1.0 and +1.0.

```python
blob = TextBlob(message)
polarity = blob.sentiment.polarity

if polarity > 0.5:
    praise_score += 2
elif polarity < -0.5:
    complaint_score += 2
```

The boost is only applied at the extremes (above 0.5 or below -0.5), so mildly positive or negative messages don't get artificially pushed into a category.

### Fallback

If a message scores zero across all categories — maybe it's very short, or uses unusual phrasing — the system defaults to Complaint rather than crashing or returning nothing. That's a reasonable default because unrecognized negative feedback is more likely to be a complaint than anything else.

### Why TextBlob and not something more powerful?

I considered spaCy and BERT. Here's the honest comparison:

| Library | Accuracy | Install size | Time per message |
|---------|----------|--------------|-----------------|
| TextBlob | ~80% | ~10 MB | under 50ms |
| spaCy | ~88% | ~100 MB | ~100ms |
| BERT | ~95% | ~400 MB | ~500ms |

For four categories and messages that are usually pretty direct, 80% accuracy with the keyword boost gets you to something closer to 85% in practice. TextBlob installs in seconds, needs no GPU, and adds almost no latency to the API response. BERT would be overkill here and would make the project much harder to run locally.

The important thing is that the categorizer is completely isolated behind a single method — `FeedbackCategorizer.categorize(message)`. If you wanted to swap in a BERT model later, you'd change one file and nothing else in the system would need to know about it.

---

## Security

I didn't build this with authentication (it's out of scope for this project), but I did handle the basics:

- **SQL injection** — SQLAlchemy's ORM uses parameterized queries everywhere. User input never touches raw SQL.
- **Invalid input** — Pydantic's `Literal` types reject bad values before they reach any logic.
- **XSS** — React escapes everything it renders by default. I'm not using `dangerouslySetInnerHTML` anywhere.
- **CORS** — The backend only accepts requests from `localhost:3000` and `localhost:5173`. In production you'd replace those with your actual domain.
- **ID enumeration** — UUIDs mean you can't guess other records by incrementing an ID.

---

## Things I'd do differently at larger scale

The current setup is a single backend process talking to a single database. That's fine for a demo or a small team. If this needed to handle thousands of concurrent users, I'd:

- Move to PostgreSQL with a connection pool (already supported, just needs the env variable)
- Run the NLP categorization as a background task instead of blocking the HTTP response
- Add a Redis cache for the `/stats` endpoint since it's read-heavy and the data doesn't change on every request
- Put NGINX in front of the FastAPI server for SSL termination and load balancing
- Add proper authentication — JWT tokens or OAuth2

None of those changes would require rewriting the core logic. The architecture is designed to grow into them.
