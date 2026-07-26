# Diagrams

Old Airport Munteha Building, 2nd Floor, Addis Ababa

---

These diagrams show how the different pieces of the system connect and talk to each other. I've included both Mermaid diagrams (which render automatically on GitHub) and a plain ASCII version at the end for environments that don't support Mermaid.

---

## 1. Overall system data flow

This is the big picture — where feedback comes from, how it moves through the system, and where it ends up.

```mermaid
graph TD
    U["👤 Customer"]

    subgraph Sources["Where feedback comes from"]
        S1["📧 Email"]
        S2["💬 Chat"]
        S3["📋 Survey"]
        S4["📞 Phone"]
        S5["🌐 Social Media"]
    end

    subgraph Frontend["React Dashboard  —  localhost:5173"]
        F2["Feedback submission form"]
        F3["Filter & search controls"]
        F4["Charts and stats cards"]
    end

    subgraph Backend["FastAPI  —  localhost:8000"]
        VAL["Pydantic validates the request"]
        NLP["NLP engine reads the message\nand picks a category"]
        B1["POST /feedbacks"]
        B2["GET /feedbacks"]
        B3["GET /stats"]
        B4["DELETE /feedbacks/{id}"]
        B5["POST /feedbacks/{id}/categorize"]
    end

    subgraph DB["Database  —  SQLite or PostgreSQL"]
        T["feedbacks table"]
    end

    U --> S1 & S2 & S3 & S4 & S5
    S1 & S2 & S3 & S4 & S5 --> F2

    F2 -->|"submits"| B1
    F3 -->|"filters"| B2
    F4 -->|"loads charts"| B3

    B1 --> VAL
    VAL -->|"no category given"| NLP
    NLP -->|"returns category"| B1
    VAL -->|"category already provided"| B1

    B1 -->|"INSERT"| T
    B2 -->|"SELECT + filter"| T
    B3 -->|"GROUP BY category/source"| T
    B4 -->|"DELETE"| T
    B5 --> NLP

    T -->|"rows"| B2
    T -->|"counts"| B3
    B1 -->|"201 + saved record"| F2
    B2 -->|"feedback list"| F3
    B3 -->|"stats JSON"| F4
```

---

## 2. What happens when someone submits a feedback

This walks through the exact sequence of events from the moment a user clicks Submit to the moment the new row appears in the table.

```mermaid
sequenceDiagram
    actor User
    participant Frontend
    participant FastAPI
    participant NLP as NLP Categorizer
    participant DB as Database

    User->>Frontend: Fills in the form and clicks Submit
    Frontend->>FastAPI: POST /feedbacks  {category: null}

    FastAPI->>FastAPI: Pydantic checks the request
    Note over FastAPI: Makes sure source is valid, message isn't empty,<br/>name isn't too long, etc.

    alt No category was provided
        FastAPI->>NLP: categorize("The app keeps crashing...")
        NLP->>NLP: Count keyword matches per category
        NLP->>NLP: Check overall sentiment with TextBlob
        NLP->>NLP: Boost scores based on tone
        NLP-->>FastAPI: "Bug"
    else Category was already provided
        Note over FastAPI: Skip NLP, use what was given
    end

    FastAPI->>DB: INSERT INTO feedbacks (...)
    DB-->>FastAPI: Saved — here's the UUID

    FastAPI-->>Frontend: 201 Created  {id, category: "Bug", ...}
    Frontend->>Frontend: Adds new row to the table, refreshes charts
    Frontend-->>User: Sees the new entry appear instantly
```

---

## 3. How the NLP categorizer makes its decision

The categorizer doesn't use a trained ML model — it's a scoring system. Here's exactly how it works.

```mermaid
flowchart TD
    A["Incoming message text"] --> B["Lowercase everything"]

    B --> C["Count Bug keyword matches\ncrash, error, broken, glitch, freeze..."]
    B --> D["Count Feature Request matches\nfeature, add, implement, would like..."]
    B --> E["Count Complaint matches\nangry, terrible, slow, disappointed..."]
    B --> F["Count Praise matches\nlove, great, amazing, thank, perfect..."]
    B --> G["Run TextBlob sentiment\nreturns a score from −1.0 to +1.0"]

    G -->|"score above 0.5\n(clearly positive)"| H["Praise score gets +2"]
    G -->|"score below −0.5\n(clearly negative)"| I["Complaint score gets +2"]
    G -->|"score between −0.5 and 0.5\n(neutral or mixed)"| J["No change"]

    C & D & E & F & H & I & J --> K["Compare all four scores"]

    K -->|"everything is zero\n(message was too vague)"| L["Default to Complaint"]
    K -->|"one category scored highest"| M["Return that category"]
```

---

## 4. The database schema

There's only one table. Keeping it simple means no joins, fast queries, and nothing to overthink.

```mermaid
erDiagram
    FEEDBACKS {
        string   id           PK  "UUID v4 — auto-generated"
        string   customer_name    "required, max 100 characters"
        string   source           "email | chat | survey | phone | social"
        string   message          "the actual feedback text, max 5000 chars"
        string   category         "Bug | Feature Request | Complaint | Praise"
        datetime created_at       "set automatically in UTC"
    }
```

---

## 5. All the API endpoints at a glance

```mermaid
graph LR
    subgraph core["Core feedback operations"]
        E1["POST /feedbacks\nSave new feedback, auto-categorize if needed"]
        E2["GET /feedbacks\nList with optional filters and pagination"]
        E3["GET /feedbacks/{id}\nFetch one specific entry"]
        E4["DELETE /feedbacks/{id}\nRemove an entry — returns 204"]
    end

    subgraph analytics["Analytics and NLP"]
        E5["GET /stats\nCategory and source breakdowns for the charts"]
        E6["POST /feedbacks/{id}/categorize\nRe-run NLP on an existing entry"]
    end

    subgraph system["System"]
        E7["GET /\nHealth check"]
        E8["GET /docs\nInteractive Swagger UI — test everything here"]
    end
```

---

## 6. How the frontend state flows

Everything lives in one component. Here's how user actions trigger data refreshes.

```mermaid
graph TD
    App["App.tsx — holds all state"]

    App -->|"stats"| Cards["Stats cards\n(total, per category, per source)"]
    App -->|"stats"| Chart["Bar chart + stacked strip"]
    App -->|"showForm"| Form["Feedback form\n→ POST /feedbacks on submit"]
    App -->|"filter states"| Filters["Category / source dropdowns\n+ search box with 300ms debounce"]
    App -->|"feedbacks"| Table["Feedback table\n(🔄 re-categorize, 🗑️ delete per row)"]

    Form -->|"on success"| R1["fetchFeedbacks()"]
    Form -->|"on success"| R2["fetchStats()"]
    Filters -->|"dropdown change — immediate"| R1
    Filters -->|"search text — debounced"| R1
    Table -->|"delete or re-categorize"| R1
    Table -->|"delete or re-categorize"| R2
```

---

## 7. Plain text data flow — works everywhere

For anyone reading this in an environment that doesn't render Mermaid.

```
Customer types feedback into the form
        │
        │  POST /feedbacks
        │  { customer_name, source, message, category: null }
        ▼
FastAPI receives the request
        │
        ├── Pydantic checks: is source valid? is message too long? etc.
        │
        ├── Was a category provided?
        │       YES ──→ use it, skip NLP
        │       NO  ──→ run NLP categorizer
        │                   │
        │                   ├── score keywords for each category
        │                   │     Bug: 1  Feature: 0  Complaint: 0  Praise: 0
        │                   │
        │                   ├── check sentiment with TextBlob
        │                   │     polarity: -0.3  →  no boost applied
        │                   │
        │                   └── winner: "Bug"
        │
        ├── INSERT INTO feedbacks (uuid, name, source, message, "Bug", utc_now)
        │
        └── return 201 { id, customer_name, source, message, category: "Bug", created_at }
                │
                ▼
        React frontend receives the response
                │
                ├── adds new row to the feedback table
                └── calls GET /stats to refresh the charts
```
