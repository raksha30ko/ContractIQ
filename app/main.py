import os
import shutil
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncGenerator

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import settings
from app.core.exceptions import (
    ContractIQError,
    ExtractionError,
    FileValidationError,
    SessionNotFoundError,
)
from app.core.logging import log_event, setup_logger
from app.core.security import sanitize_filename
from app.engine.attention_rules import evaluate_attention
from app.engine.classifier import classify_clause
from app.engine.comparator import align_lease_versions, remap_comparison_alignment
from app.engine.explainer import generate_counterparty_questions, generate_explanation
from app.engine.models import Clause
from app.engine.multilingual import (
    TRANSLATION_DISCLAIMER_EN,
    TRANSLATION_DISCLAIMER_ES,
    localize_clause,
    localize_comparison_alignment,
)
from app.engine.pipeline import process_uploaded_document
from app.engine.qa_engine import GroundedQAEngine
from app.engine.segmenter import merge_adjacent_clauses, split_clause_at
from app.storage.session_store import session_store

logger = setup_logger()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Startup and shutdown lifecycle."""
    settings.STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    purged = session_store.cleanup_expired_sessions()
    log_event("app_startup", details={"purged_expired_sessions": purged})
    yield
    log_event("app_shutdown")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/api/docs" if settings.DEBUG else None,
    redoc_url=None,
)

# Static and Templates
STATIC_DIR = Path(__file__).resolve().parent / "static"
TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


# --------------------------------------------------------------------------
# Routes
# --------------------------------------------------------------------------

@app.get("/", response_class=HTMLResponse)
async def index_view(request: Request, error_msg: str | None = None):
    """Render landing page with upload form and educational overview."""
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"error_msg": error_msg}
    )


@app.get("/privacy", response_class=HTMLResponse)
async def privacy_view(request: Request):
    """Render privacy, security, and data retention policy page."""
    return templates.TemplateResponse(
        request=request,
        name="privacy.html",
        context={}
    )


@app.post("/upload")
async def upload_contract(request: Request, file: UploadFile = File(...)):
    """Handle contract upload, validation, extraction, and analysis."""
    if not file.filename:
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={"error_msg": "Please select a file to upload."},
            status_code=400,
        )

    clean_filename = sanitize_filename(file.filename)
    suffix = Path(clean_filename).suffix.lower()

    # Create temporary file to buffer upload
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        temp_path = Path(tmp.name)
        file_bytes = await file.read()
        tmp.write(file_bytes)

    try:
        review = process_uploaded_document(
            file_bytes=file_bytes,
            filename=clean_filename,
            temp_path=temp_path
        )
        return RedirectResponse(
            url=f"/document/{review.metadata.session_id}",
            status_code=303
        )
    except FileValidationError as e:
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={"error_msg": str(e)},
            status_code=400,
        )
    except ExtractionError as e:
        return templates.TemplateResponse(
            request=request,
            name="error.html",
            context={
                "error_title": "Document Text Extraction Issue",
                "error_message": str(e),
            },
            status_code=422,
        )
    except Exception as e:
        log_event("upload_error", details={"error": str(e)})
        return templates.TemplateResponse(
            request=request,
            name="error.html",
            context={
                "error_title": "Unexpected Processing Failure",
                "error_message": "An internal error occurred while processing the document. Please verify the file and try again.",
            },
            status_code=500,
        )
    finally:
        # Remove temporary buffer
        if temp_path.exists():
            try:
                temp_path.unlink()
            except Exception:
                pass


@app.get("/demo")
async def demo_view(request: Request):
    """Load pre-packaged synthetic residential lease agreement for immediate walkthrough."""
    demo_file_path = settings.BASE_DIR / "sample_contracts" / "sample_residential_lease.txt"
    if not demo_file_path.exists():
        return templates.TemplateResponse(
            request=request,
            name="error.html",
            context={
                "error_title": "Demo Sample Not Found",
                "error_message": "The demo sample contract file was not found on disk.",
            },
            status_code=404,
        )

    with open(demo_file_path, "rb") as f:
        file_bytes = f.read()

    with tempfile.NamedTemporaryFile(delete=False, suffix=".txt") as tmp:
        temp_path = Path(tmp.name)
        tmp.write(file_bytes)

    try:
        review = process_uploaded_document(
            file_bytes=file_bytes,
            filename="sample_residential_lease.txt",
            temp_path=temp_path
        )
        return RedirectResponse(
            url=f"/document/{review.metadata.session_id}",
            status_code=303
        )
    finally:
        if temp_path.exists():
            try:
                temp_path.unlink()
            except Exception:
                pass


@app.get("/document/{session_id}", response_class=HTMLResponse)
async def review_document_view(
    request: Request,
    session_id: str,
    qa_query: str | None = None,
    lang: str = "en"
):
    """Display contract analysis dashboard for a specific session."""
    try:
        review = session_store.get_session(session_id)
    except SessionNotFoundError as e:
        return templates.TemplateResponse(
            request=request,
            name="error.html",
            context={
                "error_title": "Contract Session Expired or Deleted",
                "error_message": str(e),
            },
            status_code=404,
        )

    # Apply multilingual localization if requested
    for c in review.clauses:
        localize_clause(c, lang=lang)

    qa_result = None
    if qa_query:
        qa_engine = GroundedQAEngine(review.clauses)
        qa_result = qa_engine.answer_question(qa_query, lang=lang)

    disclaimer = TRANSLATION_DISCLAIMER_ES if lang == "es" else None

    return templates.TemplateResponse(
        request=request,
        name="review.html",
        context={
            "review": review,
            "qa_query": qa_query,
            "qa_result": qa_result,
            "lang": lang,
            "translation_disclaimer": disclaimer,
        }
    )


@app.post("/document/{session_id}/qa")
async def ask_question_endpoint(
    request: Request,
    session_id: str,
    query: str = Form(...),
    lang: str = Form("en")
):
    """Answer question about contract with citations and abstention."""
    try:
        review = session_store.get_session(session_id)
    except SessionNotFoundError as e:
        return templates.TemplateResponse(
            request=request,
            name="error.html",
            context={"error_title": "Session Expired", "error_message": str(e)},
            status_code=404,
        )

    for c in review.clauses:
        localize_clause(c, lang=lang)

    qa_engine = GroundedQAEngine(review.clauses)
    qa_result = qa_engine.answer_question(query, lang=lang)

    disclaimer = TRANSLATION_DISCLAIMER_ES if lang == "es" else None

    return templates.TemplateResponse(
        request=request,
        name="review.html",
        context={
            "review": review,
            "qa_query": query,
            "qa_result": qa_result,
            "lang": lang,
            "translation_disclaimer": disclaimer,
        }
    )


@app.get("/document/{session_id}/boundaries", response_class=HTMLResponse)
async def boundaries_view(
    request: Request,
    session_id: str,
    message: str | None = None
):
    """Clause boundary inspection and adjustment screen."""
    try:
        review = session_store.get_session(session_id)
    except SessionNotFoundError as e:
        return templates.TemplateResponse(
            request=request,
            name="error.html",
            context={"error_title": "Session Expired", "error_message": str(e)},
            status_code=404,
        )

    return templates.TemplateResponse(
        request=request,
        name="editor.html",
        context={"review": review, "message": message}
    )


@app.post("/document/{session_id}/boundaries/split")
async def split_clause_endpoint(
    request: Request,
    session_id: str,
    clause_id: str = Form(...),
    split_pos: int = Form(...)
):
    """Split a clause at character offset and re-evaluate rules."""
    try:
        review = session_store.get_session(session_id)
    except SessionNotFoundError as e:
        return templates.TemplateResponse(
            request=request,
            name="error.html",
            context={"error_title": "Session Expired", "error_message": str(e)},
            status_code=404,
        )

    updated_clauses = split_clause_at(review.clauses, clause_id, split_pos)

    # Re-evaluate any modified clauses
    for c in updated_clauses:
        m = classify_clause(c.text, c.section_title or "")
        c.category = m.category
        c.category_confidence = m.confidence
        eval_res = evaluate_attention(c.category, c.text, c.category_confidence)
        c.attention_label = eval_res.label
        c.flag_reasons = eval_res.flag_reasons
        c.rule_ids = eval_res.rule_ids
        c.uncertainty_note = eval_res.uncertainty_note
        c.plain_explanation = generate_explanation(c.category, c.text, c.flag_reasons)
        c.counterparty_questions = generate_counterparty_questions(c.category, c.flag_reasons)

    session_store.update_clauses(session_id, updated_clauses)
    return RedirectResponse(
        url=f"/document/{session_id}/boundaries?message=Clause+{clause_id}+successfully+split.",
        status_code=303
    )


@app.post("/document/{session_id}/boundaries/merge")
async def merge_clauses_endpoint(
    request: Request,
    session_id: str,
    clause_id_1: str = Form(...),
    clause_id_2: str = Form(...)
):
    """Merge two adjacent clauses and re-evaluate rules."""
    try:
        review = session_store.get_session(session_id)
    except SessionNotFoundError as e:
        return templates.TemplateResponse(
            request=request,
            name="error.html",
            context={"error_title": "Session Expired", "error_message": str(e)},
            status_code=404,
        )

    updated_clauses = merge_adjacent_clauses(review.clauses, clause_id_1, clause_id_2)

    # Re-evaluate modified clauses
    for c in updated_clauses:
        m = classify_clause(c.text, c.section_title or "")
        c.category = m.category
        c.category_confidence = m.confidence
        eval_res = evaluate_attention(c.category, c.text, c.category_confidence)
        c.attention_label = eval_res.label
        c.flag_reasons = eval_res.flag_reasons
        c.rule_ids = eval_res.rule_ids
        c.uncertainty_note = eval_res.uncertainty_note
        c.plain_explanation = generate_explanation(c.category, c.text, c.flag_reasons)
        c.counterparty_questions = generate_counterparty_questions(c.category, c.flag_reasons)

    session_store.update_clauses(session_id, updated_clauses)
    return RedirectResponse(
        url=f"/document/{session_id}/boundaries?message=Clauses+{clause_id_1}+and+{clause_id_2}+successfully+merged.",
        status_code=303
    )


@app.post("/document/{session_id}/delete")
async def delete_document_endpoint(request: Request, session_id: str):
    """Permanently delete uploaded document, parsed JSON, and session directory."""
    deleted = session_store.delete_session(session_id)
    log_event("user_deleted_session", session_id=session_id, details={"success": deleted})
    return RedirectResponse(url="/?error_msg=Document+and+all+extracted+data+have+been+permanently+deleted.", status_code=303)


# --------------------------------------------------------------------------
# Lease Version Comparison Routes
# --------------------------------------------------------------------------

@app.get("/compare", response_class=HTMLResponse)
async def compare_landing_view(request: Request, error_msg: str | None = None):
    """Render the dual upload form to compare two lease versions."""
    return templates.TemplateResponse(
        request=request,
        name="compare.html",
        context={"error_msg": error_msg}
    )


@app.post("/compare")
async def compare_leases_endpoint(
    request: Request,
    file_a: UploadFile = File(...),
    file_b: UploadFile = File(...)
):
    """Handle upload of two lease versions, process both, and produce side-by-side diff."""
    if not file_a.filename or not file_b.filename:
        return templates.TemplateResponse(
            request=request,
            name="compare.html",
            context={"error_msg": "Please select both Version A and Version B files to compare."},
            status_code=400,
        )

    clean_a = sanitize_filename(file_a.filename)
    clean_b = sanitize_filename(file_b.filename)

    suffix_a = Path(clean_a).suffix.lower()
    suffix_b = Path(clean_b).suffix.lower()

    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix_a) as tmp_a:
        temp_path_a = Path(tmp_a.name)
        bytes_a = await file_a.read()
        tmp_a.write(bytes_a)

    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix_b) as tmp_b:
        temp_path_b = Path(tmp_b.name)
        bytes_b = await file_b.read()
        tmp_b.write(bytes_b)

    try:
        # Process both documents through standard pipeline
        doc_a = process_uploaded_document(bytes_a, clean_a, temp_path_a)
        doc_b = process_uploaded_document(bytes_b, clean_b, temp_path_b)

        # Align clauses and generate comparison
        comparison = align_lease_versions(doc_a, doc_b)

        # Save in isolated storage
        session_store.save_comparison(
            comparison_id=comparison.comparison_id,
            comparison=comparison,
            raw_a_bytes=bytes_a,
            filename_a=clean_a,
            raw_b_bytes=bytes_b,
            filename_b=clean_b,
        )

        return RedirectResponse(
            url=f"/compare/{comparison.comparison_id}",
            status_code=303
        )
    except (FileValidationError, ExtractionError) as e:
        return templates.TemplateResponse(
            request=request,
            name="compare.html",
            context={"error_msg": str(e)},
            status_code=400,
        )
    except Exception as e:
        log_event("comparison_error", details={"error": str(e)})
        return templates.TemplateResponse(
            request=request,
            name="error.html",
            context={
                "error_title": "Comparison Failure",
                "error_message": f"Could not compare the two lease documents: {e}",
            },
            status_code=500,
        )
    finally:
        for p in (temp_path_a, temp_path_b):
            if p.exists():
                try:
                    p.unlink()
                except Exception:
                    pass


@app.get("/compare/demo")
async def compare_demo_endpoint(request: Request):
    """Load pre-packaged synthetic original and renewal lease pair for demo comparison."""
    path_a = settings.BASE_DIR / "sample_contracts" / "sample_lease_v1_original.txt"
    path_b = settings.BASE_DIR / "sample_contracts" / "sample_lease_v2_renewal.txt"

    if not path_a.exists() or not path_b.exists():
        return templates.TemplateResponse(
            request=request,
            name="error.html",
            context={
                "error_title": "Demo Files Missing",
                "error_message": "Synthetic demo lease comparison files were not found.",
            },
            status_code=404,
        )

    with open(path_a, "rb") as f:
        bytes_a = f.read()
    with open(path_b, "rb") as f:
        bytes_b = f.read()

    with tempfile.NamedTemporaryFile(delete=False, suffix=".txt") as tmp_a:
        temp_path_a = Path(tmp_a.name)
        tmp_a.write(bytes_a)

    with tempfile.NamedTemporaryFile(delete=False, suffix=".txt") as tmp_b:
        temp_path_b = Path(tmp_b.name)
        tmp_b.write(bytes_b)

    try:
        doc_a = process_uploaded_document(bytes_a, "sample_lease_v1_original.txt", temp_path_a)
        doc_b = process_uploaded_document(bytes_b, "sample_lease_v2_renewal.txt", temp_path_b)
        comparison = align_lease_versions(doc_a, doc_b)

        session_store.save_comparison(
            comparison_id=comparison.comparison_id,
            comparison=comparison,
            raw_a_bytes=bytes_a,
            filename_a="sample_lease_v1_original.txt",
            raw_b_bytes=bytes_b,
            filename_b="sample_lease_v2_renewal.txt",
        )

        return RedirectResponse(
            url=f"/compare/{comparison.comparison_id}",
            status_code=303
        )
    finally:
        for p in (temp_path_a, temp_path_b):
            if p.exists():
                try:
                    p.unlink()
                except Exception:
                    pass


@app.get("/compare/{comparison_id}", response_class=HTMLResponse)
async def view_comparison_endpoint(
    request: Request,
    comparison_id: str,
    lang: str = "en"
):
    """Display the side-by-side comparison dashboard for a comparison session."""
    try:
        comparison = session_store.get_comparison(comparison_id)
    except SessionNotFoundError as e:
        return templates.TemplateResponse(
            request=request,
            name="error.html",
            context={
                "error_title": "Comparison Session Expired or Deleted",
                "error_message": str(e),
            },
            status_code=404,
        )

    for align in comparison.alignments:
        localize_comparison_alignment(align, lang=lang)

    disclaimer = TRANSLATION_DISCLAIMER_ES if lang == "es" else None

    return templates.TemplateResponse(
        request=request,
        name="comparison_view.html",
        context={
            "comparison": comparison,
            "lang": lang,
            "translation_disclaimer": disclaimer,
        }
    )


@app.post("/compare/{comparison_id}/remap")
async def remap_comparison_endpoint(
    request: Request,
    comparison_id: str,
    alignment_id: str = Form(...),
    target_clause_b_id: str = Form(...)
):
    """Update or correct a clause alignment pair when automatic matching was uncertain."""
    try:
        comparison = session_store.get_comparison(comparison_id)
    except SessionNotFoundError as e:
        return templates.TemplateResponse(
            request=request,
            name="error.html",
            context={"error_title": "Comparison Session Expired", "error_message": str(e)},
            status_code=404,
        )

    updated = remap_comparison_alignment(comparison, alignment_id, target_clause_b_id)
    session_store.update_comparison(comparison_id, updated)

    return RedirectResponse(
        url=f"/compare/{comparison_id}#{alignment_id}",
        status_code=303
    )


@app.post("/compare/{comparison_id}/delete")
async def delete_comparison_endpoint(request: Request, comparison_id: str):
    """Permanently delete comparison session and all underlying uploaded documents."""
    deleted = session_store.delete_comparison(comparison_id)
    log_event("user_deleted_comparison", session_id=comparison_id, details={"success": deleted})
    return RedirectResponse(
        url="/compare?error_msg=Comparison+session+and+both+documents+have+been+permanently+deleted.",
        status_code=303
    )
