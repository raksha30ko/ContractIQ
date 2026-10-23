# Product Requirements Document (PRD)
## ContractIQ — Consumer Contract Analysis Assistant (Final-Year Project Release)

**Document Version:** 2.0.0  
**Status:** Comprehensive Final-Year Project Specification  
**Product Category:** Educational Document-Analysis Tool (Non-Legal-Advice)  
**Primary Domain:** Consumer Residential Lease Agreements (Configurable)  
**Primary Jurisdiction:** US General Jurisdictional Baseline (Configurable)  
**Supported Languages:** English (Primary), Spanish (`es` Machine-Translated with Verbatim English Side-by-Side)

---

## 1. Executive Summary & Product Vision

### 1.1 Mission Statement
**ContractIQ** is a local, privacy-first, Python-based educational contract-reading assistant that helps consumers read, navigate, understand, and compare standard residential lease agreements. It identifies critical clauses across eight essential residential lease categories, presents plain-language explanations strictly grounded in the source text, highlights terms that warrant attention, answers questions with verifiable evidence citations, compares lease versions side-by-side, and provides multilingual accessibility for Spanish-speaking consumers.

### 1.2 Core Disclaimer & Non-Goals
ContractIQ is an **educational reading aid**, **NOT** a lawyer, legal advisor, or automated attorney.

- **Explicit Disclaimers**: Every screen, report, translation, and answer must display clear educational notices.
- **Strict Non-Goals**:
  - ContractIQ does **not** determine whether a contract is legally valid, binding, or enforceable.
  - ContractIQ does **not** decide whether a contract is "safe to sign" or "legally risky".
  - ContractIQ does **not** provide legal advice, suggest whether a user should sign, or recommend legal strategies.
  - ContractIQ does **not** compute arbitrary "risk scores", "safety percentages", or letter grades (e.g., "92/100" or "Grade B+").
  - ContractIQ does **not** replace consultation with a qualified legal professional licensed in the user's specific jurisdiction.

---

## 2. Target Scope & Jurisdiction

### 2.1 Contract Domain: Consumer Residential Lease Agreements
ContractIQ focuses on **Consumer Residential Lease Agreements**:
- **Eight Dedicated Consumer Categories**:
  1. *Rent, Payment, and Late Fees*
  2. *Security Deposits and Deductions*
  3. *Auto-Renewal and Holdover*
  4. *Termination and Early Exit*
  5. *Repairs and Maintenance*
  6. *Landlord Entry Rights*
  7. *Liability and Indemnification*
  8. *Pets and General Community Rules*
  9. *General Terms (Recitals, boilerplate, governing law)*

### 2.2 Jurisdiction Baseline
- **Default Baseline**: General US Residential Tenancy Principles (e.g., standard 30-day notice conventions, 21-30 day deposit returns, 24-48 hour landlord entry notice).
- **Configurability**: Configured via environment variables (`CONTRACTIQ_JURISDICTION=US-GENERAL`). All checks state the governing reference assumptions without claiming definitive local statutory interpretation.

---

## 3. Core Functional Capabilities

### 3.1 Contract Ingestion & Optional Local OCR
- Supports **text-based PDF**, **DOCX**, and **TXT** with magic-byte and file size verification (default max 10MB).
- Preserves page numbers, section titles, and source character offsets.
- **Optional Local OCR Module**: Scanned or image-only PDFs are detected. If Tesseract-OCR and pytesseract are available locally, OCR extraction is performed with confidence scoring; if unavailable or confidence is low, ContractIQ provides clear diagnostic instructions rather than silently failing.
- Verbatim contract text is always preserved for verification.

### 3.2 Transparent Attention Rules System
- Replaces black-box risk scores with transparent, per-clause attention labels:
  - 🔴 **Review carefully**: Factual trigger of strict heuristics (e.g., early exit fee ≥ 2 months rent, late fee > 7% or daily fees, entry with < 24 hrs notice, deposit return > 30 days, tenant responsible for structural repairs).
  - 🟡 **Worth checking**: Provisions requiring active consumer awareness (short grace period, mandatory cleaning deduction, non-refundable pet fee, mandatory renter's insurance).
  - 🟢 **No issue detected**: Standard tenancy terms that align with customary benchmarks.
  - ⚪ **Uncertain / needs manual review**: Low categorization confidence (< 40%) or ambiguous terminology (e.g. "reasonable late fee" or discretionary repair turnaround).
- Grounded supporting evidence snippets extracted verbatim.
- Distinct separation of factual plain-language summaries from recommended counterparty questions to ask before signing.

### 3.3 Evidence-Grounded Q&A with Strict Abstention
- BM25Okapi lexical retrieval with token stemming, hyphen normalization, and legal boilerplate stopword filtering.
- Returns factual answers with verbatim citations pointing to exact Clause IDs, pages, and section headers.
- **Verifiable Abstention**: When a topic is unmentioned (e.g. pets, satellite dish, wall painting in silent leases), strictly returns:
  `"This question cannot be determined from the provided document text."` with 0 citations.

### 3.4 Lease Version Comparison
- Upload or compare two versions of a lease (e.g. Original vs. Renewal Proposal).
- Bipartite similarity matching aligns clauses by section title and text similarity.
- Classifies clauses as **Added**, **Removed**, **Changed**, **Unchanged**, or **Uncertain match**.
- Side-by-side **word-level diffs** with clear deletions (`<del>`) and additions (`<ins>`).
- Factual parameter change tracking (e.g., "The notice period changed from 30 days to 60 days") without subjective risk claims.
- Interactive remapping controls to correct or decouple uncertain alignments.

### 3.5 Multilingual Accessibility (Spanish `es`)
- Native Spanish localization toggle across single review, version comparison, and Q&A.
- Side-by-side display: Original verbatim English contract text remains intact on one side; Spanish explanation, attention badges, and counterparty questions are presented on the other.
- Machine-translation disclaimer badge: `Traducción automática - Solo para fines educativos / Machine Translated - For Educational Context Only`.
- Cross-lingual Q&A: Spanish questions (e.g., "¿Cuál es el recargo por demora?") are mapped to English contract terms, returning grounded Spanish answers citing the original English clause.

### 3.6 Privacy, Security, & Retention
- 100% local processing; zero external API calls or third-party cloud dependencies.
- No model training on user-uploaded documents.
- Sanitized logging that strips raw contract text and personal identifiers.
- One-click immediate deletion of document sessions and comparison pairs.
- Automatic TTL purge (60 minutes) for abandoned temporary sessions.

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

### 4.6 Lease Version Comparison

- **Functional Purpose**: Enable consumers to compare two versions of a residential lease (e.g. original lease vs renewal proposal, or landlord draft vs tenant counteroffer) to understand exactly what terms have changed.
- **Bipartite Clause Alignment**:
  - Computes composite similarity based on normalized section titles, token-level text similarity (`difflib.SequenceMatcher`), and clause category.
  - Aligns clauses into pairs or identifies unilateral additions and omissions.
- **Status Classification**:
  - **Added**: Provisions newly present in Version B.
  - **Removed**: Provisions present in Version A that were omitted in Version B.
  - **Changed**: Corresponding clauses where wording, terms, or parameters differ.
  - **Unchanged**: Provisions with identical or near-identical text (similarity >= 98%).
  - **Uncertain match / needs verification**: Explicitly flagged when text similarity is moderate (35% - 60%) or section titles conflict. Users can inspect and manually correct or decouple the pairing.
- **Side-by-Side Word-Level Diffing**:
  - Renders old and new text in parallel columns with word-level insertions (`<ins class="diff-add">`) and deletions (`<del class="diff-del">`).
- **Factual Change Descriptions**:
  - Extracts and contrasts numerical parameters (monthly rent, flat late fees, percentage charges, daily penalties, grace period days, notice to vacate days, deposit return timelines, and landlord entry notice hours).
  - Describes changes strictly factually (e.g., *"Notice requirement changed from 30 days to 60 days."*).
  - Strictly avoids subjective conclusions such as "illegal", "unenforceable", or "high legal risk".
- **Attention Check Comparison**:
  - Evaluates ContractIQ's transparent attention rules on both versions and reports the shift (e.g., *"Attention check changed from 'No issue detected' to 'Review carefully' due to late fee exceeding 7%."*).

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
   - Measure: Character retention and error detection across PDF, DOCX, and TXT on sample contracts.
2. **Clause Boundary Segmentation**:
   - Measure: Boundary Precision, Recall, and F1 comparing segmented boundaries against manual gold-standard spans.
3. **Clause Category Identification**:
   - Measure: Per-category Precision, Recall, and F1 across all 5 core categories (`CAT_TERM`, `CAT_PAY`, `CAT_DEP`, `CAT_RENEW`, `CAT_LIAB`) and General terms.
4. **Evidence Snippet Retrieval**:
   - Measure: % of flagged clauses where exact triggering text evidence was captured.
5. **Citation Faithfulness & Grounded QA**:
   - Measure: % of Q&A answers that contain accurate factual answers and verifiable citations matching the referenced clause content.
6. **Abstention Accuracy**:
   - Measure: True Abstention Rate on unanswerable/out-of-scope questions (strict abstention with zero citations when unsupported).

### 6.2 Evaluation Split Protocol & Benchmark Dataset
- Gold-standard contracts are evaluated on a **whole-contract level** (no intra-contract clause leakage between development tuning and testing).
- Synthetic benchmark test set: 5 distinct whole residential lease contracts:
  1. *Suburban Standard Lease*: Standard headings and clean, non-flagging terms.
  2. *Metro High-Rise Lease*: Strict numbered format with severe fees and waivers.
  3. *University Flat Agreement*: Roman numerals and non-standard clause ordering (termination first).
  4. *Garden Villa Tenancy*: Missing clauses (completely silent on auto-renewal and early termination).
  5. *Coastal Cottages Rental*: Multi-topic combined clauses (rent + deposit, termination + access).
- Benchmark metrics are computed dynamically rather than hard-coded, reporting true precision, recall, and false positive/negative counts.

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
