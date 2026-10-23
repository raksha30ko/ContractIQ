from pathlib import Path
import pytest
from httpx import ASGITransport, AsyncClient
from app.main import app


SAMPLE_DIR = Path(__file__).resolve().parent.parent / "sample_contracts"


@pytest.mark.anyio
async def test_home_page():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/")
        assert resp.status_code == 200
        assert "ContractIQ" in resp.text
        assert "Educational Reading Aid Notice" in resp.text


@pytest.mark.anyio
async def test_privacy_page():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/privacy")
        assert resp.status_code == 200
        assert "Privacy, Data Security & Retention Policy" in resp.text


@pytest.mark.anyio
async def test_demo_workflow():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # 1. Trigger demo
        resp = await client.get("/demo", follow_redirects=False)
        assert resp.status_code == 303
        review_url = resp.headers["location"]
        assert review_url.startswith("/document/")

        session_id = review_url.split("/")[-1]

        # 2. View review dashboard
        doc_resp = await client.get(review_url)
        assert doc_resp.status_code == 200
        assert "sample_residential_lease.txt" in doc_resp.text
        assert "Review carefully" in doc_resp.text
        assert "Educational Reading Aid Notice" in doc_resp.text

        # 3. Test Q&A on demo
        qa_resp = await client.post(
            f"/document/{session_id}/qa",
            data={"query": "What is the late fee?"}
        )
        assert qa_resp.status_code == 200
        assert "late fee" in qa_resp.text.lower()
        assert "Clause" in qa_resp.text

        # 4. Test boundary editor
        bound_resp = await client.get(f"/document/{session_id}/boundaries")
        assert bound_resp.status_code == 200
        assert "Inspect & Adjust Clause Boundaries" in bound_resp.text

        # 5. Delete document
        del_resp = await client.post(f"/document/{session_id}/delete", follow_redirects=False)
        assert del_resp.status_code == 303
        assert del_resp.headers["location"].startswith("/")

        # 6. Verify deleted session gives 404
        check_deleted = await client.get(f"/document/{session_id}")
        assert check_deleted.status_code == 404


@pytest.mark.anyio
async def test_comparison_workflow():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # 1. Landing page for compare
        comp_home = await client.get("/compare")
        assert comp_home.status_code == 200
        assert "Compare Two Lease Versions" in comp_home.text

        # 2. Trigger demo comparison
        resp = await client.get("/compare/demo", follow_redirects=False)
        assert resp.status_code == 303
        comp_url = resp.headers["location"]
        assert comp_url.startswith("/compare/")
        comp_id = comp_url.split("/")[-1]

        # 3. View comparison dashboard
        view_resp = await client.get(comp_url)
        assert view_resp.status_code == 200
        assert "Lease Version Comparison" in view_resp.text
        assert "Changed Clauses" in view_resp.text
        assert "diff-add" in view_resp.text or "diff-del" in view_resp.text

        # 4. Remap alignment
        remap_resp = await client.post(
            f"/compare/{comp_id}/remap",
            data={"alignment_id": "align-001", "target_clause_b_id": "none"},
            follow_redirects=False
        )
        assert remap_resp.status_code == 303

        # 5. Delete comparison
        del_comp = await client.post(f"/compare/{comp_id}/delete", follow_redirects=False)
        assert del_comp.status_code == 303
        assert "/compare" in del_comp.headers["location"]

        # 6. Verify deleted comparison gives 404
        check_del = await client.get(comp_url)
        assert check_del.status_code == 404


@pytest.mark.anyio
async def test_multilingual_api_workflow():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # 1. Trigger demo review
        resp = await client.get("/demo", follow_redirects=False)
        assert resp.status_code == 303
        session_id = resp.headers["location"].split("/")[-1]

        # 2. View in Spanish
        doc_resp_es = await client.get(f"/document/{session_id}?lang=es")
        assert doc_resp_es.status_code == 200
        assert "Traducción automática" in doc_resp_es.text
        assert "Alquiler" in doc_resp_es.text or "Terminación" in doc_resp_es.text

        # 3. Ask question in Spanish
        qa_resp_es = await client.post(
            f"/document/{session_id}/qa",
            data={"query": "¿Cuál es el recargo por mora o retraso?", "lang": "es"}
        )
        assert qa_resp_es.status_code == 200
        assert "Clause" in qa_resp_es.text

        # Clean up
        await client.post(f"/document/{session_id}/delete")
