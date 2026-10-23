# ContractIQ 📜
### Consumer Contract Analysis & Version Comparison Assistant (MVP)

> **Educational Reading Aid Notice**: ContractIQ is an automated document-analysis tool built strictly for informational and educational purposes. It is **NOT** a lawyer, not a law firm, and not a legal advice service. It does **not** determine whether a contract is legal, enforceable, safe to sign, or legally risky. It does not provide legal advice, draft contract amendments, or replace consultation with a licensed attorney in your jurisdiction.

---

## 1. Overview & Product Vision

**ContractIQ** is a local, privacy-first Python web application that empowers consumers to read, comprehend, compare, and localize standard residential lease agreements. Built as a comprehensive final-year document-analysis assistant, it provides objective reading aids for consumers under a configurable US baseline jurisdiction (`US-GENERAL`).

ContractIQ enables consumers to:
1. **Analyze Single Contracts**:
   - Upload contracts in **text-based PDF**, **DOCX**, or **TXT** format (with optional local OCR for scanned PDFs).
   - Inspect extracted text and adjust **clause boundaries** (split or merge clauses).
   - Categorize clauses into 8 dedicated residential tenancy categories + General terms:
     - **Rent, Payment, and Late Fees**
     - **Security Deposits and Deductions**
     - **Auto-Renewal and Holdover**
     - **Termination and Early Exit**
     - **Repairs and Maintenance**
     - **Landlord Entry Rights**
     - **Liability and Indemnification**
     - **Pets and General Community Rules**
     - **General Terms (Recitals, boilerplate, governing law)**
   - Review transparent, per-clause **attention labels** (*Review carefully*, *Worth checking*, *No issue detected*, *Uncertain / needs manual review*) with explicit rule citations and supporting evidence snippets—**without arbitrary legal risk scores or letter grades**.
   - Read concise plain-language summaries strictly grounded in the contract text and view actionable questions to ask the counterparty before signing.
   - Ask free-text questions and receive **evidence-grounded answers citing exact clause locations**, or explicit **abstention** when the document does not contain the answer.
2. **Compare Lease Versions**:
   - Upload or select two versions of a lease (e.g. Original Lease vs. Revised Renewal Proposal).
   - Automatically align clauses by section title and text similarity.
   - Categorize provisions as **Added**, **Removed**, **Changed**, **Unchanged**, or **Uncertain match**.
   - Display side-by-side **word-level diffs** with clear deletions (`<del>`) and additions (`<ins>`).
   - Factually describe changes in numbers, deadlines, fees, and notice windows without subjective legal conclusions.
   - Flag **uncertain clause matches** and allow users to inspect and remap pairings.
3. **Multilingual Accessibility (Spanish `es`)**:
   - Switch language between English and Spanish seamlessly in the web interface (`?lang=es`).
   - Verbatim contract text is always preserved in its original English for legal fidelity.
   - Plain explanations, attention labels, reasons, and suggested questions are presented in natural Spanish.
   - Cross-lingual Q&A: Inquire in Spanish (e.g. *"¿Cuál es el recargo por demora?"*) to retrieve grounded answers with verbatim English citations.
   - Explicit disclaimer badge: `Traducción automática - Solo para fines educativos / Machine Translated - For Educational Context Only`.
4. **Optional Local OCR Support**:
   - Detects scanned image-only PDFs.
   - Integrates with local Tesseract OCR engine when installed (`pytesseract`).
   - Computes text confidence and quality scores, providing clear status rather than corrupting analysis.
5. **Protect Privacy & Data Security**:
   - Zero external API dependencies (no third-party LLMs or telemetry).
   - 100% on-device processing during local development (`http://127.0.0.1:8000`).
   - Ephemeral cloud storage on Render: uploaded contracts reside temporarily in isolated session folders (`temp_storage/`) on Render's hosted servers, protected by automatic 60-minute TTL expiry and immediate one-click deletion.
   - Strictly sanitized logging that excludes raw contract text and personal information.

---

## 2. Technology Constraints & Architecture

- **Backend**: Python 3.10+ with **FastAPI** ([`app/main.py`](file:///c:/projects/ContractIQ/app/main.py)).
- **Templating**: Server-rendered HTML using **Jinja2** ([`app/templates/`](file:///c:/projects/ContractIQ/app/templates/)).
- **User Interface**: Clean, accessible semantic **HTML5 and CSS** ([`app/static/css/style.css`](file:///c:/projects/ContractIQ/app/static/css/style.css)). Minimal vanilla JavaScript for file upload drag-and-drop and filter tabs. **Zero Streamlit**.
- **Document Extractors**:
  - `pypdf` for text-based PDFs (detects scanned-image PDFs and provides clear guidance that OCR is excluded from the MVP).
  - `python-docx` for Microsoft Word documents.
  - Native Python UTF-8 parser for plain text.
- **Search & Retrieval**: In-memory **BM25Okapi** with token stemming and legal boilerplate filtering for grounded Q&A citations.
- **Diff & Alignment Engine**: Token-level sequence matching via Python's `difflib` for word-level side-by-side diffs.
- **Privacy & Storage**: Isolated temporary directories per session (`./temp_storage/<uuid>/`), instant one-click deletion, automatic 60-minute TTL cleanup, zero model training, and strictly sanitized logs.

---

## 3. Project Structure

```
ContractIQ/
├── app/
│   ├── __init__.py
│   ├── main.py                  # FastAPI web server, routes, and error handling
│   ├── config.py                # Environment configuration (pydantic-settings)
│   ├── core/
│   │   ├── exceptions.py        # Typed application exceptions
│   │   ├── logging.py           # Sanitized privacy-preserving logger
│   │   └── security.py          # Session UUID generation & filename sanitization
│   ├── parsers/
│   │   ├── __init__.py          # Parser dispatcher
│   │   ├── base.py              # ExtractedDocument and PageSpan data models
│   │   ├── pdf_parser.py        # PDF text extractor with page tracking
│   │   ├── docx_parser.py       # DOCX extractor with virtual page tracking
│   │   ├── txt_parser.py        # Plaintext extractor with multi-encoding support
│   │   └── validator.py         # Extension, size, and magic-byte validation
│   ├── engine/
│   │   ├── models.py            # Pydantic schemas (Clause, ClauseAlignment, etc.)
│   │   ├── segmenter.py         # Section boundary detection, split & merge logic
│   │   ├── classifier.py        # Category matching engine (regex + keywords)
│   │   ├── attention_rules.py   # Objective benchmark heuristics & attention triggers
│   │   ├── explainer.py         # Grounded plain-language explanations & questions
│   │   ├── qa_engine.py         # Grounded BM25 Q&A with mandatory citations
│   │   ├── comparator.py        # Clause alignment, word-level diff, factual change summaries
│   │   └── pipeline.py          # End-to-end ingestion and review pipeline
│   ├── storage/
│   │   └── session_store.py     # Local temporary session storage and purge manager
│   ├── templates/               # Jinja2 HTML templates
│   │   ├── base.html            # Shared layout with mandatory disclaimer banner
│   │   ├── index.html           # Single contract upload form & educational overview
│   │   ├── review.html          # Single contract review dashboard (clauses, Q&A)
│   │   ├── compare.html         # Dual-file upload form for lease version comparison
│   │   ├── comparison_view.html # Side-by-side comparison dashboard with diffs & remap
│   │   ├── editor.html          # Boundary inspector and split/merge editor
│   │   ├── privacy.html         # Privacy, retention, and security policy
│   │   └── error.html           # User-friendly error displays
│   └── static/
│       ├── css/style.css        # Accessible semantic styling, diff colors & badges
│       └── js/app.js            # Minimal vanilla JS for upload & filter tabs
├── sample_contracts/            # Fictional synthetic demo contracts
│   ├── sample_residential_lease.txt
│   ├── sample_residential_lease.docx
│   ├── sample_residential_lease.pdf
│   ├── sample_lease_v1_original.txt
│   └── sample_lease_v2_renewal.txt
├── docs/
│   └── PRD.md                   # Full Product Requirements Document
├── tests/
│   ├── test_parsers.py          # Document parsing & validation tests
│   ├── test_segmenter.py        # Clause boundary segmentation tests
│   ├── test_rules.py            # Classification & attention rules tests
│   ├── test_qa.py               # Grounded citation & abstention tests
│   ├── test_comparator.py       # Version comparison, diffs & remapping tests
│   ├── test_evidence_uncertainty.py # Evidence extraction & uncertainty tests
│   ├── test_api.py              # FastAPI endpoints & full demo workflows
│   └── evaluate.py              # Quantitative whole-contract evaluation harness
├── requirements.txt             # Project dependencies
├── render.yaml                  # Render Native Python Web Service Blueprint
├── .gitignore                   # Git ignore for venv, env, caches, and temp storage
├── .env.example                 # Example environment variables
├── pytest.ini                   # Pytest configuration
└── README.md                    # Project documentation
```

---

## 4. Installation & Quickstart

### Prerequisites
- Python 3.10, 3.11, 3.12, or 3.13.

### 1. Clone or Open the Repository
```bash
cd c:\projects\ContractIQ
```

### 2. Activate Virtual Environment
```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Start the Application (Local Development)
```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
Open your browser and navigate to: **[http://127.0.0.1:8000](http://127.0.0.1:8000)**

### 5. Production & Cloud Deployment (Render Native Python)
ContractIQ is configured for seamless deployment on [Render](https://render.com) as a **native Python web service** (no Docker required).

**Render Web Service Settings:**
- **Runtime**: `Python`
- **Build Command**: `pip install -r requirements.txt`
- **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Health Check Path**: `/`
- **Environment Variables**:
  - `APP_ENV`: `production`
  - `SESSION_TTL_SECONDS`: `3600`
  - `CONTRACTIQ_JURISDICTION`: `US-GENERAL`
  - `PYTHON_VERSION`: `3.11.9`

A preconfigured `render.yaml` Blueprint is included in the repository root for one-click deployment. For comprehensive deployment instructions, ephemeral storage details, and Linux VPS setups, refer to the full [Deployment Guide](docs/DEPLOYMENT.md).

---

## 5. Walkthrough Demos

### Demo 1: Single Contract Analysis & Grounded Q&A
1. Navigate to **[http://127.0.0.1:8000](http://127.0.0.1:8000)**.
2. Click **"✨ Try Demo Residential Lease"** (loads pre-packaged synthetic lease).
3. **Review Flag Counts**: See exact counts of clauses flagged for review (no arbitrary risk scores).
4. **Inspect Flagged Clauses**:
   - Section 3 (Late Fees): Flagged 🔴 *Review carefully* (`RULE-PAY-01`, `RULE-PAY-03`) with supporting evidence tags (`$150.00`, `$10.00 per day`).
   - Section 5 (Automatic Renewal): Flagged 🔴 *Review carefully* (`RULE-RENEW-01`, `RULE-RENEW-02`) with tags (`consecutive twelve (12) month`, `sixty (60) calendar days`).
5. **Ask In-Scope Question**:
   - Ask: *"What is the late fee and returned check fee?"*
   - Returns exact terms with citation pointing directly to **Clause clause-004 (Page 1)**.
6. **Test Strict Abstention**:
   - Ask: *"Can the tenant have a golden retriever dog?"*
   - Returns explicit abstention: *"This question cannot be determined from the provided document text."*
7. **Delete Data**: Click **"🗑️ Delete Document & Data"** to permanently erase the document.

### Demo 2: Lease Version Comparison (Original vs. Renewal Proposal)
1. In the top navigation bar, click **"Compare Leases"** or navigate to **[http://127.0.0.1:8000/compare](http://127.0.0.1:8000/compare)**.
2. Click **"✨ Try Demo Lease Comparison (Original vs Renewal)"**.
3. **Inspect Comparison Summary**:
   - See breakdown: **6 Changed Clauses**, **1 Added Provision**, **0 Removed**, **2 Unchanged**.
4. **Side-by-Side Word Diffs**:
   - View word-level changes highlighted in green (`<ins>`) and red (`<del>`).
   - **Rent**: Stated amount changed from $2,000.00 to $2,350.00.
   - **Late Fee**: Changed from $50.00 (5-day grace) to $150.00 (2-day grace) + $10/day compounding.
   - **Deposit**: Changed from $2,000.00 (21 days) to $2,500.00 (45 days) with wear-and-tear deductions added.
   - **Renewal**: Changed from month-to-month to automatic 12-month extension with 60-day notice.
   - **Added Provision**: New Section 8 requiring $300,000 renter's insurance.
5. **Inspect & Remap Alignments**:
   - Use the remapping dropdown on any alignment to adjust pairing or decouple into separate added/removed provisions.
6. **Purge Comparison**:
   - Click **"🗑️ Delete Comparison & Data"** to permanently delete both contract versions from disk.

---

## 6. Transparent Attention Rules System

ContractIQ avoids subjective risk scoring in favor of transparent, rule-grounded attention labels:

| Attention Label | Visual Badge | Meaning & Trigger Criteria |
| :--- | :---: | :--- |
| **Review carefully** | 🔴 Red | Triggers one or more strict consumer heuristics: e.g. early termination fee ≥ 2 months' rent, waiver of notice to cure default, late fee > 7% or daily compounding, deposit returns > 30 days, or landlord entry with < 24 hrs notice. |
| **Worth checking** | 🟡 Amber | Contains common provisions that require active operational awareness: e.g. strict grace periods, non-standard notice delivery methods, or mandatory renter's insurance requirements. |
| **No issue detected** | 🟢 Green | Standard lease clauses that align with typical residential tenancy benchmarks without firing trigger patterns. |
| **Uncertain / needs manual review**| ⚪ Slate | Clauses where categorization confidence is low, phrasing is ambiguous (e.g. unspecified "reasonable" fee), or clause matching is uncertain. |

---

## 7. Quantitative Evaluation & Methodology

ContractIQ includes an explicit, reproducible benchmark harness in [`tests/evaluate.py`](file:///c:/projects/ContractIQ/tests/evaluate.py). 

### Evaluation Protocol
- **Dataset Composition**: 5 distinct synthetic residential lease agreements representing diverse drafting styles:
  1. *Suburban Standard Lease*: Standard headings and clean, non-flagging terms.
  2. *Metro High-Rise Lease*: Strict numbered format with severe fees and waivers.
  3. *University Flat Agreement*: Roman numerals and non-standard clause ordering (termination first).
  4. *Garden Villa Tenancy*: Missing clauses (completely silent on auto-renewal and early termination).
  5. *Coastal Cottages Rental*: Multi-topic combined clauses (rent + deposit, termination + access).
  6. *Parkview Community Lease*: Dedicated maintenance duties, pet rules, entry notice, and insurance allocations.
- **Split Protocol**: Evaluated strictly on a **whole-contract split** (zero intra-contract clause leakage).
- **Fictional Data**: All test contracts use strictly fictional parties, addresses, and dates.

### Current Benchmark Results
Run the benchmark directly:
```bash
python tests/evaluate.py
```

*Results from 6 evaluated synthetic contracts (43 total clauses, 30 Q&A test cases, evaluated via whole-contract isolation):*
- **Clause Boundary Segmentation**: **100.00% Precision | 100.00% Recall | 100.00% F1** (43/43 clauses segmented).
- **Per-Category Classification**:
  - *Termination & Early Exit*: 100.00% F1 (TP: 4, FP: 0, FN: 0)
  - *Payment, Rent & Late Fees*: 100.00% F1 (TP: 6, FP: 0, FN: 0)
  - *Security Deposits & Deductions*: 100.00% F1 (TP: 5, FP: 0, FN: 0)
  - *Auto-Renewal & Holdover*: 100.00% F1 (TP: 4, FP: 0, FN: 0)
  - *Repairs & Maintenance*: 100.00% F1 (TP: 1, FP: 0, FN: 0)
  - *Landlord Entry Rights*: 100.00% F1 (TP: 6, FP: 0, FN: 0)
  - *Liability & Indemnification*: 100.00% F1 (TP: 2, FP: 0, FN: 0)
  - *Pets & General Rules*: 100.00% F1 (TP: 2, FP: 0, FN: 0)
  - *General Terms*: 100.00% F1 (TP: 13, FP: 0, FN: 0)
  - **Overall Classification Micro-F1**: **100.00%**
- **Supporting Evidence Retrieval**: **97.73%** of flagged clauses have exact text evidence captured.
- **Evidence-Grounded Q&A**:
  - *In-Scope Answer Correctness*: **95.00%** (19 of 20 answerable questions answered correctly).
  - *Citation Validity Rate*: **95.00%** (citations point to exact supporting clause).
  - *Out-of-Scope Abstention Rate*: **90.00%** (9 of 10 unsupported questions correctly received abstention with 0 citations).
- **Lease Version Comparison Benchmark**:
  - *Aligned Clauses*: 11 alignments | *Changed*: 7 | *Added*: 1 | *Uncertain Matches Detected*: 0
  - *Factual Parameter Tracking*: **100.00%** of modified clauses have accurate, numerical change summaries.
- **Multilingual Translation Fidelity (Spanish)**:
  - *Translation Coverage*: **100.00%**
  - *Verbatim Source Text Preservation*: **100.00% (Verbatim English Intact)**

### Honest Reporting & Prototype Limitations
1. **Synthetic Scope**: These metrics evaluate rule-based pattern matching and BM25 retrieval on structured synthetic residential lease agreements. **They do not constitute proof of legal reliability, statutory compliance, or real-world accuracy.**
2. **Dense Legalese & Unstructured Documents**: Real-world contracts with non-standard section headers, messy formatting, or multi-page nested indemnity clauses will encounter higher classification error rates and boundary ambiguities.
3. **Optional Local OCR**: For image-only PDFs, local OCR is supported when Tesseract-OCR is installed. When uninstalled or scan confidence is below threshold (< 0.45), ContractIQ displays clear diagnostic instructions rather than producing silent failures.

---

## 8. Running the Test Suite

Run the full automated test suite (33 passing unit, integration, multilingual, OCR, and API tests):
```bash
pytest -v
```

The test suite covers:
- Document parsing for PDF, DOCX, and TXT with corrupt/empty file handling.
- Clause boundary segmentation, splitting, and merging.
- Classification across all 8 residential lease categories + General terms.
- Transparent attention rules, evidence snippet extraction, and ambiguous clause uncertainty.
- Grounded Q&A citation verification and strict out-of-scope abstention.
- Dual-lease version alignment, word-level diffing, factual summaries, and alignment remapping.
- Multilingual Spanish translations, side-by-side verbatim text preservation, and cross-lingual Q&A.
- Optional local OCR detection and confidence quality scoring.
- Full FastAPI web workflows (single contract review, boundary editing, version comparison, and permanent deletion).

---

## 9. License

Developed for consumer educational contract analysis. Distributed under the MIT License.
