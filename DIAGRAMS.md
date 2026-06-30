# Architecture Diagrams

## System Data Flow

```mermaid
graph TB
    subgraph Frontend["Frontend (React + TypeScript)"]
        UI["Dashboard UI<br/>(Form, List, Charts)"]
        State["State Management<br/>(Hooks)"]
        Filter["Filter Logic<br/>(Category, Source, Search)"]
    end
    
    subgraph Backend["Backend (FastAPI + Python)"]
        API["REST API<br/>(CRUD Endpoints)"]
        Validation["Validation Layer<br/>(Pydantic)"]
        NLP["NLP Categorizer<br/>(TextBlob)"]
        Logic["Business Logic<br/>(Statistics, Filtering)"]
    end
    
    subgraph Database["Data Layer"]
        DB["SQLite/PostgreSQL<br/>(Feedback Table)"]
    end
    
    User["👤 User"] -->|Input Feedback| UI
    UI -->|HTTP Request| API
    API -->|Validate| Validation
    Validation -->|Categorize| NLP
    NLP -->|Store| Logic
    Logic -->|INSERT/SELECT| DB
    DB -->|Return Data| Logic
    Logic -->|JSON Response| API
    API -->|Display| UI
    UI -->|Render| State
    State -->|Filter/Update| Filter
    Filter -->|GET Request| API
```

## Feedback Creation Flow

```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant Backend
    participant NLP
    participant Database
    
    User->>Frontend: Submit feedback form
    Frontend->>Backend: POST /feedbacks {message, category: null}
    
    Backend->>Backend: Validate input (Pydantic)
    
    alt Category not provided
        Backend->>NLP: analyze_message()
        NLP->>NLP: Keyword matching
        NLP->>NLP: Sentiment analysis
        NLP-->>Backend: Suggested category
    end
    
    Backend->>Database: INSERT feedback record
    Database-->>Backend: Success + ID
    
    Backend-->>Frontend: 201 Created {feedback data}
    Frontend->>Frontend: Update state
    Frontend->>User: Show in list + notification
```

## Categorization Algorithm

```mermaid
flowchart TD
    A["Input Message"] -->|Tokenize| B["Convert to Lowercase"]
    B -->|Score| C["Count Bug Keywords"]
    B -->|Score| D["Count Feature Keywords"]
    B -->|Score| E["Count Complaint Keywords"]
    B -->|Score| F["Count Praise Keywords"]
    
    B -->|Analyze| G["TextBlob Sentiment"]
    G -->|Polarity > 0.5| H["Boost Praise Score"]
    G -->|Polarity < -0.5| I["Boost Complaint Score"]
    
    C -->|Get Max| J["Compare Scores"]
    D -->|Get Max| J
    E -->|Get Max| J
    F -->|Get Max| J
    H -->|Get Max| J
    I -->|Get Max| J
    
    J -->|Return| K["Bug | Feature | Complaint | Praise"]
```

## Database Schema Relationship

```mermaid
erDiagram
    FEEDBACKS ||--|| STATISTICS : generates
    FEEDBACKS ||--|| SOURCES : grouped-by
    
    FEEDBACKS {
        string id PK "UUID Primary Key"
        string customer_name "Not Null"
        string source "Not Null (email, chat...)"
        string message "Not Null, Searchable"
        string category "Not Null (Bug, Feature...)"
        datetime created_at "Indexed"
    }
    
    STATISTICS {
        string category "Unique"
        int total_count
        float percentage
    }
    
    SOURCES {
        string name "Unique"
        int count
    }
```

## Component Hierarchy (Frontend)

```mermaid
graph TD
    App["App (Root)"]
    
    App -->|Renders| Header["Header<br/>(Title, Description)"]
    App -->|Renders| Stats["StatsContainer<br/>(Cards)"]
    App -->|Renders| Chart["ChartContainer<br/>(Pie Chart)"]
    App -->|Renders| Filters["FiltersSection"]
    App -->|Renders| List["FeedbackList"]
    
    Stats -->|Maps| StatCard["StatCard<br/>(Reusable)"]
    
    Filters -->|Contains| SearchInput["Search Input"]
    Filters -->|Contains| CategoryFilter["Category Filter"]
    Filters -->|Contains| SourceFilter["Source Filter"]
    Filters -->|Contains| FeedbackForm["Feedback Form"]
    
    List -->|Maps| FeedbackItem["FeedbackItem<br/>(Reusable)"]
    
    FeedbackForm -->|Handles| Submit["Form Submission"]
    Submit -->|Calls| API["POST /feedbacks"]
```

## API Endpoint Structure

```mermaid
graph LR
    subgraph "CRUD Operations"
        POST[/"POST /feedbacks"/]
        GET_ALL[/"GET /feedbacks"/]
        GET_ONE[/"GET /feedbacks/{id}"/]
        DELETE[/"DELETE /feedbacks/{id}"/]
    end
    
    subgraph "Analytics"
        STATS[/"GET /stats"/]
        RECATEGORIZE[/"POST /feedbacks/{id}/categorize"/]
    end
    
    subgraph "System"
        HEALTH[/"GET /"/]
        DOCS[/"GET /docs"/]
    end
    
    HEALTH -.-> DOCS
```

## Deployment Architecture (Production)

```mermaid
graph TB
    subgraph "Client"
        WEB["Web Browser"]
        MOBILE["Mobile App"]
    end
    
    subgraph "CDN/Frontend"
        STATIC["Static Assets<br/>(Vercel/Netlify)"]
    end
    
    subgraph "API Gateway"
        LB["Load Balancer<br/>(NGINX/HAProxy)"]
    end
    
    subgraph "Application Tier"
        API1["FastAPI<br/>Instance 1"]
        API2["FastAPI<br/>Instance 2"]
        API3["FastAPI<br/>Instance 3"]
    end
    
    subgraph "Cache"
        REDIS["Redis<br/>(Stats Cache)"]
    end
    
    subgraph "Database"
        MASTER["PostgreSQL<br/>Master"]
        REPLICA["PostgreSQL<br/>Replica"]
    end
    
    subgraph "Monitoring"
        LOGS["ELK Stack"]
        METRICS["Prometheus"]
    end
    
    WEB -->|HTTPS| STATIC
    WEB -->|HTTPS| LB
    MOBILE -->|HTTPS| LB
    
    LB -->|Round Robin| API1
    LB -->|Round Robin| API2
    LB -->|Round Robin| API3
    
    API1 -->|Read/Write| MASTER
    API2 -->|Read/Write| MASTER
    API3 -->|Read/Write| MASTER
    
    API1 -->|Read| REPLICA
    API2 -->|Read| REPLICA
    API3 -->|Read| REPLICA
    
    API1 -->|Cache| REDIS
    API2 -->|Cache| REDIS
    API3 -->|Cache| REDIS
    
    MASTER -->|Replicate| REPLICA
    
    API1 -->|Send| LOGS
    API2 -->|Send| LOGS
    API3 -->|Send| LOGS
    
    METRICS -.->|Scrape| API1
    METRICS -.->|Scrape| API2
    METRICS -.->|Scrape| API3
```

## State Management Flow (Frontend)

```mermaid
graph TD
    A["Initial State<br/>(empty feedbacks)"] -->|useEffect| B["Fetch Feedbacks"]
    B -->|setState| C["Feedbacks in State"]
    C -->|Render| D["Display List"]
    
    E["User Input<br/>(Filter/Search)"] -->|onChange| F["Update Filter State"]
    F -->|Dependency[] trigger| G["Fetch Filtered Feedbacks"]
    G -->|setState| C
    
    H["User Submit<br/>(New Feedback)"] -->|onClick| I["POST /feedbacks"]
    I -->|Success| J["Clear Form State"]
    J -->|Fetch Updated| B
```



This documentation includes:
-  System architecture diagram
-  Feedback creation sequence
-  NLP categorization algorithm
-  Database schema relationships
-  Frontend component hierarchy
-  API structure
-  Production deployment architecture
-  State management flow

