# Product Requirements Document (PRD)
## ContractIQ — Consumer Contract Analysis Assistant (MVP)

**Document Version:** 1.0.0  
**Status:** Baseline Specification  
**Product Category:** Educational Document-Analysis Tool (Non-Legal-Advice)  
**Primary MVP Domain:** Consumer Residential Lease Agreements (Configurable)  
**Primary MVP Jurisdiction:** US General Jurisdictional Baseline (Configurable)

---

## 1. Executive Summary & Product Vision

### 1.1 Mission Statement
**ContractIQ** is a local, privacy-first, Python-based educational document-analysis assistant designed to empower consumers to read, navigate, and comprehend standard consumer contracts. It identifies critical clauses (such as termination, fees, auto-renewal, security deposits, and liability), presents plain-language explanations grounded strictly in the source text, highlights items that warrant attention, and answers specific user questions with verbatim citations.

### 1.2 Core Disclaimer & Non-Goals
ContractIQ is an **educational reading aid**, **NOT** a lawyer, legal advisor, or automated attorney.

- **Explicit Disclaimers**: Every screen, report, and answer must display clear educational notices.
- **Strict Non-Goals**:
  - ContractIQ does **not** determine whether a contract is legally valid, binding, or enforceable.
  - ContractIQ does **not** provide legal advice, suggest whether a user should sign, or recommend legal strategies.
  - ContractIQ does **not** compute arbitrary "risk scores", "safety percentages", or letter grades (e.g., "92/100" or "Grade B+").
  - ContractIQ does **not** replace consultation with a qualified legal professional licensed in the user's specific jurisdiction.

---

## 2. Target Scope & Jurisdiction

### 2.1 MVP Contract Domain: Consumer Residential Lease Agreements
For the initial MVP, ContractIQ focuses on **Consumer Residential Lease Agreements**.
- **Rationale**: Residential leases are common, high-stakes consumer contracts featuring standardized yet frequently misunderstood clauses (e.g., early termination penalties, security deposit deductions, late fees, landlord entry rights, and automatic rollover terms).
- **Extensibility**: The clause detection engine and schema are domain-agnostic and parameter-driven, allowing future expansion into SaaS terms of service, gym memberships, or employment non-disclosure agreements via modular rule files.

### 2.2 Jurisdiction Baseline
- **Default Baseline**: General US Residential Tenancy Principles (e.g., standard 30-day notice conventions, 21-30 day deposit returns, 24-48 hour landlord entry notice).
- **Configurability**: Configured via environment variables (`CONTRACTIQ_JURISDICTION=US-GENERAL`). All checks state the governing reference assumptions without claiming definitive local statutory interpretation.

---

## 3. User Personas & Workflows

### 3.1 Primary User Persona: Alex (Tenant / Consumer)
- **Profile**: A prospective tenant who received an 8-page apartment lease and wants to understand what happens if they need to move early, how fees are assessed, what notice is required, and what questions to clarify with the landlord before signing.
- **Need**: Fast extraction of key terms, clear explanations in everyday English, and exact line-level references.

### 3.2 End-to-End User Flow

```mermaid
flowchart TD
    A[1. User Uploads Contract] --> B[2. File Validation: Format & Size Check]
    B --> C[3. Text Extraction & Structural Page/Section Mapping]
    C --> D[4. Clause Segmentation & Boundary Inspection]
    D --> E[5. Rule-Based Clause Detection & Categorization]
    E --> F[6. Attention Label Assignment & Plain-Language Grounding]
    F --> G[7. Dashboard View: Summary, Flags, Clause Explorer]
    G --> H[8. Evidence-Grounded Q&A with Clause Citations]
    G --> I[9. Immediate Document & Extracted Data Deletion]
```

1. **Upload**: User submits a `.pdf`, `.docx`, or `.txt` file via a clean web form.
2. **Validation**: Server enforces file type, MIME type, and maximum upload size (default 10 MB).
3. **Extraction & Indexing**: Document structure is parsed, preserving page numbers, section headers, and paragraph offsets.
4. **Segmentation & Inspection**: The document is segmented into identifiable clauses. The user can inspect the segmented clauses and adjust boundaries if needed.
5. **Clause Classification**: Transparent pattern and keyword rules match clauses to five core categories:
   - *Termination & Early Exit*
   - *Payment, Rent & Late Fees*
   - *Security Deposits & Deductions*
   - *Auto-Renewal & Holdover*
   - *Liability, Indemnification & Entry Rights*
6. **Attention Labeling**: Each clause is evaluated against explicit objective heuristics and assigned an attention label with reasoning and suggested questions for the counterparty.
7. **Interactive Q&A**: The user asks free-text questions. The system answers using only cited clauses or explicitly abstains if unsupported.
8. **Document Deletion**: User can permanently delete the uploaded contract and all extracted in-memory and on-disk artifacts at any time with a single click.

---

## 4. Functional Specifications

### 4.1 Document Ingestion & Extraction
- **Supported Formats**:
  - **Text-based PDF** (`pypdf` / `pdfplumber`): Extracts text with page-level metadata. Detects if a PDF is scanned/empty and returns a helpful message explaining that scanned OCR is not supported in the local MVP.
  - **Microsoft Word** (`python-docx`): Parses paragraphs, headings, and lists while tracking paragraph hierarchy.
  - **Plain Text / Markdown** (`.txt`): Normalizes whitespace and line breaks while preserving structural indents.
- **Data Security**: Uploaded files are stored in a dedicated, isolated temporary directory keyed by session ID (`UUID4`). No public web access.

### 4.2 Clause Segmentation & Boundary Editor
- **Segmentation Strategy**:
  - Level 1: Numbered section breaks (e.g., `Section 1.`, `1.1`, `ARTICLE IV`).
  - Level 2: Title / Heading patterns in uppercase or bold (e.g., `EARLY TERMINATION`, `SECURITY DEPOSIT`).
  - Level 3: Double newline paragraph boundaries with minimum word thresholds.
- **Traceability**: Each clause object maintains:
  - `clause_id`: Unique identifier (e.g., `clause-004`).
  - `section_title`: Inferred or parsed title.
  - `page_number`: 1-based page number (where applicable).
  - `text`: Verbatim, untampered text.
  - `char_start` / `char_end`: Offset positions in source document.
- **Boundary Inspection UI**: Users can view the full segmented clause list, review the text boundaries, and split or merge clauses to correct parsing errors.

### 4.3 Clause Identification & Attention Rules Engine

#### Categories & Target Behaviors
| Category ID | Category Name | Typical Keywords & Patterns | Example Attention Trigger |
| :--- | :--- | :--- | :--- |
| `CAT_TERM` | **Termination & Early Exit** | `terminate`, `default`, `notice to vacate`, `early surrender`, `forfeit` | Notice < 30 days or asymmetric cancellation penalty |
| `CAT_PAY` | **Payment & Late Fees** | `rent due`, `grace period`, `late fee`, `interest rate`, `returned check` | Late fee > 10% of monthly rent, or zero grace period |
| `CAT_DEP` | **Security Deposits** | `security deposit`, `deduction`, `wear and tear`, `refund`, `holding` | Vague deduction clauses or return window > 30 days |
| `CAT_RENEW`| **Auto-Renewal & Holdover** | `automatic renewal`, `month-to-month`, `extended term`, `holdover rent` | Auto-renewal requiring 60+ days notice, or double holdover rent |
| `CAT_LIAB` | **Liability & Entry Rights** | `indemnify`, `hold harmless`, `landlord access`, `inspection`, `liability` | Landlord access with < 24-hr notice or blanket tenant indemnification |

#### Attention Labels
Rather than a subjective risk score or arbitrary grade, ContractIQ uses four distinct, transparent attention labels:

1. 🔴 **Review carefully**:
   - *Condition*: The clause triggers one or more defined strict-attention heuristics (e.g., waiver of statutory notice, unusual penalty, non-standard indemnification).
2. 🟡 **Worth checking**:
   - *Condition*: The clause contains conditions that are common but require user operational awareness (e.g., strict 5-day grace period, requirement for certified mail).
3. 🟢 **No issue detected by these checks**:
   - *Condition*: The clause matches standard expectations under baseline heuristics with no trigger patterns fired.
4. ⚪ **Uncertain / needs manual review**:
   - *Condition*: The clause mentions category topics but phrasing is ambiguous or boundary extraction is incomplete.

#### Output Card Contents for Every Detected Clause:
1. **Clause Category & Title**
2. **Original Text** (verbatim, formatted, with exact Page/Section location)
3. **Attention Label Badge**
4. **Trigger Reasoning** (e.g., *"Late fee is \$150 or 15%, which exceeds typical consumer benchmarks"*).
5. **Detection Method** (e.g., *"Rule `RULE-PAY-03` [Keyword: 'late fee' + Percentage Regex]"*).
6. **Questions to Ask the Counterparty** (Actionable questions the consumer can ask to clarify ambiguities).

---

### 4.4 Evidence-Grounded Question Answering (Q&A)

- **Grounding Architecture**:
  - Retrieval: Local BM25 / TF-IDF ranker indexing all segmented clauses of the uploaded document.
  - Relevance Scoring: Top matching clauses are scored for semantic and lexical relevance.
  - Synthesis / Evidence Extraction: Formulates answers directly derived from the top-ranked clauses.
  - **Mandatory Citation**: Every substantive statement must cite the supporting clause ID and page/section number (e.g., `[Clause 3, Page 2]`).
- **Strict Abstention Rule**:
  - If the user asks a question not addressed in the contract (e.g., *"Can I paint the walls?"* when no alteration clause exists), the system returns:  
    > *"This question cannot be determined from the provided document text. The contract does not mention [topic]."*
  - The model/engine **never** invents terms, deadlines, or assumptions.
- **Untrusted Input Defense**:
  - Document text is treated strictly as untrusted data.
  - Prompts and parsing pipelines isolate text to prevent prompt injection or override instructions embedded in uploaded documents.

---

### 4.5 Privacy, Security & Data Lifecycle

- **Local Processing**:
  - The default mode runs entirely on the host machine without external API dependencies.
  - Zero telemetry or transmission of user contract text to external servers.
- **Document Deletion & Session Cleanup**:
  - **Manual Immediate Purge**: A prominent "Delete Document & Extracted Data" button allows the user to instantly purge all stored files, in-memory structures, and index tables.
  - **Automatic Session Purge**: Periodic cleanup removes temporary session files older than a configurable TTL (default: 60 minutes).
- **Sanitized Logging**:
  - Application logs log transaction events, timestamps, file sizes, and processing latencies.
  - **Strict Log Invariant**: No raw contract text, PII, names, or addresses are ever written to stdout or log files.

---

## 5. System Architecture & Technical Stack

```
ContractIQ/
├── app/
│   ├── __init__.py
│   ├── main.py                  # FastAPI app factory and lifecycle
│   ├── config.py                # Environment configuration (pydantic-settings)
│   ├── core/
│   │   ├── exceptions.py        # Typed domain exceptions
│   │   ├── logging.py           # Sanitized privacy-preserving logger
│   │   └── security.py          # Session tokens, file path sanitization
│   ├── parsers/
│   │   ├── base.py              # Abstract DocumentParser interface
│   │   ├── pdf_parser.py        # Text PDF extractor with page mapping
│   │   ├── docx_parser.py       # DOCX extractor with paragraph mapping
│   │   ├── txt_parser.py        # Plaintext extractor with structure detection
│   │   └── validator.py         # MIME & size validation
│   ├── engine/
│   │   ├── models.py            # Pydantic schemas (Clause, AttentionResult, etc.)
│   │   ├── segmenter.py         # Clause boundary detection & split/merge logic
│   │   ├── classifier.py        # Category matching engine (rules + heuristics)
│   │   ├── attention_rules.py   # Heuristic rules & benchmark assertions
│   │   ├── explainer.py         # Plain-language grounded explanation generator
│   │   └── qa_engine.py         # Grounded Q&A with BM25 retrieval & citation
│   ├── storage/
│   │   └── session_store.py     # Local temporary session file & state manager
│   ├── templates/               # Server-rendered Jinja2 HTML templates
│   │   ├── base.html            # Shared layout, navigation, and disclaimer
│   │   ├── index.html           # Upload form & educational onboarding
│   │   ├── review.html          # Main analysis dashboard (clauses, flags, Q&A)
│   │   ├── editor.html          # Clause boundary inspection & adjustment
│   │   └── error.html           # User-friendly error display
│   └── static/                  # CSS styles and minimal vanilla JS
│       ├── css/style.css        # Clean, modern, accessible typography & UI
│       └── js/app.js            # Minimal optional JS (tabs, modal, delete confirm)
├── tests/
│   ├── test_parsers.py          # Text extraction tests
│   ├── test_segmenter.py        # Boundary detection tests
│   ├── test_rules.py            # Clause classification & attention tests
│   ├── test_qa.py               # Citation & abstention verification tests
│   └── evaluate.py              # Quantitative evaluation harness
├── sample_contracts/
│   ├── sample_residential_lease.txt
│   ├── sample_residential_lease.docx
│   └── sample_residential_lease.pdf
├── docs/
│   ├── PRD.md
│   └── ARCHITECTURE.md
├── requirements.txt             # Python dependencies
├── .env.example                 # Example configuration
└── README.md                    # Setup, usage, privacy, and limitations
```

### 5.1 Technology Choices
- **Backend**: Python 3.10+, FastAPI (high performance, async-ready, clear routing, robust validation).
- **Templating**: Jinja2 (server-side rendering ensures fast page loads and works completely without client-side heavy frameworks).
- **Frontend**: Standard HTML5 and modern Semantic CSS (flexbox, grid, CSS custom properties, accessible WCAG 2.1 AA compliant color contrast). Minimal vanilla JavaScript for tab navigation and confirmation dialogs.
- **Parsing Libraries**: `pypdf`, `python-docx` for reliable local document parsing.
- **Information Retrieval & QA**: In-memory BM25 retrieval (`rank-bm25` / lightweight scikit-learn cosine similarity) ensuring 100% offline functionality without external API tokens.

---

## 6. Evaluation Plan & Benchmarking Suite

ContractIQ includes an explicit, reproducible evaluation suite (`tests/evaluate.py`) with honest reporting of limitations and performance:

### 6.1 Evaluation Dimensions & Metrics
1. **Text Extraction Fidelity**:
   - Measure: Character error rate / exact string retention across PDF, DOCX, and TXT on sample contracts.
2. **Clause Boundary Segmentation**:
   - Measure: Boundary Precision, Recall, and F1 comparing segmented boundaries against manual gold-standard spans.
3. **Clause Category Identification**:
   - Measure: Per-category Precision, Recall, and F1 across the 5 core categories (`CAT_TERM`, `CAT_PAY`, `CAT_DEP`, `CAT_RENEW`, `CAT_LIAB`).
4. **Citation Faithfulness**:
   - Measure: % of Q&A answers that contain accurate, verifiable citations matching the referenced clause content.
5. **Abstention Accuracy**:
   - Measure: True Abstention Rate on unanswerable/out-of-scope questions (target > 95% abstention, < 5% hallucination).

### 6.2 Evaluation Split Protocol
- Gold-standard contracts are evaluated on a **whole-contract level** (no intra-contract clause leakage between development tuning and testing).
- Synthetic benchmark test set: 5 distinct residential lease contracts with manually annotated ground-truth labels and 30 targeted test questions (20 answerable, 10 unanswerable).

---

## 7. Interactive Walkthrough & Demo Specification

The application will include a pre-packaged synthetic contract (`sample_residential_lease`) representing a realistic 4-page apartment lease with fictional landlord and tenant parties.

### 7.1 Demo Steps:
1. **Landing & Upload**: User visits `http://127.0.0.1:8000`, reviews the clear educational disclaimer, and clicks "Load Demo Contract" or uploads `sample_residential_lease.pdf`.
2. **Analysis Overview**: Dashboard renders categorized breakdown:
   - Total clauses analyzed (e.g., 18).
   - Flagged count (e.g., 3 clauses marked *Review carefully*, 2 marked *Worth checking*).
3. **Inspecting Flagged Clauses**:
   - User opens the **Termination & Early Exit** card: sees early surrender fee of 3 months' rent flagged with *Review carefully*, rule reference, and suggested negotiation questions.
   - User opens the **Auto-Renewal** card: sees automatic 12-month rollover with a 60-day notice requirement flagged.
4. **Inspecting Raw Source**:
   - User clicks "Inspect Source Text" to verify exact page and paragraph grounding.
5. **Interactive Q&A Session**:
   - Question 1 (Answerable): *"What is the late fee and when is rent due?"*  
     -> Output: Exact fee (\$75 after the 3rd of the month), citing `[Clause 3, Page 1]`.
   - Question 2 (Unanswerable): *"Am I allowed to have a golden retriever dog?"*  
     -> Output: *"This question cannot be determined from the provided document text. The contract does not mention pets or animal restrictions."*
6. **Deletion & Data Purge**:
   - User clicks "Delete Document". System purges the file and session state, confirming total removal.

---

## 8. Implementation Phases & Milestones

- **Phase 1: Foundation & Data Layer**
  - Project configuration, directory setup, requirements, sanitized logging.
  - Document parsers (`pdf_parser.py`, `docx_parser.py`, `txt_parser.py`) and upload validation.
  - Synthetic benchmark contract creation.
- **Phase 2: Core Analytical Engine**
  - Clause segmentation engine (`segmenter.py`).
  - Rule-based category classifier (`classifier.py`).
  - Attention rules and heuristic benchmark triggers (`attention_rules.py`).
  - Grounded explainer and counterparty question generator (`explainer.py`).
- **Phase 3: Grounded Q&A Engine & Privacy Lifecycle**
  - Clause retrieval and citation generator (`qa_engine.py`).
  - Session manager with instant purge and TTL expiration (`session_store.py`).
- **Phase 4: Web Interface & User Experience**
  - FastAPI application routes and dependency injection.
  - Server-rendered Jinja2 templates (`base.html`, `index.html`, `review.html`, `editor.html`).
  - Accessible CSS styles, responsive card layouts, and minimal vanilla JS.
- **Phase 5: Evaluation Suite & Verification**
  - Unit and integration tests (`tests/`).
  - Quantitative benchmark runner (`evaluate.py`).
  - Documentation (`README.md`, setup instructions, architecture notes).
