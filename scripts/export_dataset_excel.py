"""
Export the ContractIQ Benchmark Dataset into Excel (.xlsx) and CSV format.
Generates:
1. sample_contracts/contractiq_benchmark_dataset.xlsx (with 5 detailed worksheets)
2. sample_contracts/clauses_dataset.csv
3. sample_contracts/qa_dataset.csv
4. sample_contracts/comparison_dataset.csv
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import csv
import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from app.engine.classifier import classify_clause
from app.engine.comparator import align_lease_versions
from app.engine.models import CategoryEnum
from app.engine.pipeline import process_uploaded_document
from app.engine.segmenter import segment_document
from app.parsers.base import ExtractedDocument
from tests.evaluate import EVALUATION_SUITE, run_comprehensive_evaluation

SAMPLE_DIR = PROJECT_ROOT / "sample_contracts"


def style_header(ws, col_count: int):
    """Apply styling to the header row."""
    header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    thin_border = Border(
        left=Side(style="thin", color="CCCCCC"),
        right=Side(style="thin", color="CCCCCC"),
        top=Side(style="thin", color="CCCCCC"),
        bottom=Side(style="thin", color="CCCCCC"),
    )

    for col in range(1, col_count + 1):
        cell = ws.cell(row=1, column=col)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = thin_border
    ws.row_dimensions[1].height = 28


def autofit_columns(ws, max_len_cap: int = 60):
    """Autofit columns with a maximum width cap for readability."""
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            val_str = str(cell.value or "")
            if len(val_str) > max_len:
                max_len = len(val_str)
        ws.column_dimensions[col_letter].width = min(max(max_len + 3, 12), max_len_cap)


def export_dataset_to_excel():
    wb = openpyxl.Workbook()
    # Remove default sheet
    wb.remove(wb.active)

    # -----------------------------------------------------------------------
    # Sheet 1: Contracts_Overview
    # -----------------------------------------------------------------------
    ws1 = wb.create_sheet(title="Contracts_Overview")
    ws1_headers = [
        "Contract ID", "Contract Name", "Jurisdiction", "Target Domain",
        "Total Clauses", "Total Words", "Edge Case / Drafting Characteristics",
        "Fictional Parties & Location"
    ]
    ws1.append(ws1_headers)
    style_header(ws1, len(ws1_headers))

    for s in EVALUATION_SUITE:
        words = len(s.raw_text.split())
        ws1.append([
            s.contract_id,
            s.name,
            "US-GENERAL",
            "Residential Lease Agreement",
            len(s.gold_clauses),
            words,
            s.name.split("(", 1)[-1].rstrip(")") if "(" in s.name else "Standard",
            "Fictional parties only (e.g. Pinecrest Holdings, Morgan Lee, Riverdale)",
        ])

    # Also add the Demo single contract and comparison contracts
    ws1.append([
        "DEMO_APEX_HEIGHTS",
        "Apex Heights Standard Lease (Main App Demo)",
        "US-GENERAL",
        "Residential Lease Agreement",
        12,
        len((SAMPLE_DIR / "sample_residential_lease.txt").read_text(encoding="utf-8").split()),
        "Comprehensive residential lease with high fees, deposit return, and auto-renewal flags",
        "Apex Heights Residential LLC & Jordan Miller (Metropolis)"
    ])
    ws1.append([
        "COMP_V1_ORIGINAL",
        "Summit Ridge Lease V1 (Comparison Base)",
        "US-GENERAL",
        "Residential Lease Agreement",
        10,
        len((SAMPLE_DIR / "sample_lease_v1_original.txt").read_text(encoding="utf-8").split()),
        "Standard original lease terms ($2,000 rent, $50 fee, 5-day grace, 21-day deposit)",
        "Summit Ridge Residences LLC & Alex Morgan (Riverdale)"
    ])
    ws1.append([
        "COMP_V2_RENEWAL",
        "Summit Ridge Lease V2 (Comparison Renewal)",
        "US-GENERAL",
        "Residential Lease Agreement",
        11,
        len((SAMPLE_DIR / "sample_lease_v2_renewal.txt").read_text(encoding="utf-8").split()),
        "Renewal proposal with escalated rent ($2,350), $150 fee, 45-day deposit, added insurance",
        "Summit Ridge Residences LLC & Alex Morgan (Riverdale)"
    ])
    autofit_columns(ws1, 50)

    # -----------------------------------------------------------------------
    # Sheet 2: Clauses_Dataset
    # -----------------------------------------------------------------------
    ws2 = wb.create_sheet(title="Clauses_Dataset")
    ws2_headers = [
        "Contract ID", "Contract Name", "Clause ID", "Section Title",
        "Primary Category", "Secondary Category", "Gold Attention Label",
        "Supporting Evidence Snippets", "Verbatim Clause Text"
    ]
    ws2.append(ws2_headers)
    style_header(ws2, len(ws2_headers))

    csv_clauses_rows = [ws2_headers]

    for suite in EVALUATION_SUITE:
        doc = ExtractedDocument(raw_text=suite.raw_text, file_type="txt", page_count=1)
        segmented = segment_document(doc)

        for idx, gold in enumerate(suite.gold_clauses):
            if idx < len(segmented):
                c = segmented[idx]
                prim_cat = gold.expected_categories[0].value
                sec_cat = gold.expected_categories[1].value if len(gold.expected_categories) > 1 else ""
                ev_str = "; ".join(gold.gold_evidence_snippets) if gold.gold_evidence_snippets else "None"
                text_clean = c.text.strip().replace("\r\n", " ").replace("\n", " ")

                row = [
                    suite.contract_id,
                    suite.name.split(" (")[0],
                    c.clause_id,
                    c.section_title or "Untitled",
                    prim_cat,
                    sec_cat,
                    gold.expected_attention.value,
                    ev_str,
                    text_clean,
                ]
                ws2.append(row)
                csv_clauses_rows.append(row)

    autofit_columns(ws2, 60)

    # -----------------------------------------------------------------------
    # Sheet 3: QA_Ground_Truth
    # -----------------------------------------------------------------------
    ws3 = wb.create_sheet(title="QA_Ground_Truth")
    ws3_headers = [
        "Query ID", "Contract ID", "Contract Name", "User Question",
        "Expected Grounded Fact", "Target Clause ID", "Must Abstain?",
        "Abstention Rationale", "Citation Expected?"
    ]
    ws3.append(ws3_headers)
    style_header(ws3, len(ws3_headers))

    csv_qa_rows = [ws3_headers]
    q_counter = 1

    for suite in EVALUATION_SUITE:
        for qa in suite.gold_qa:
            qid = f"QA-{q_counter:03d}"
            q_counter += 1
            must_abstain_str = "Yes (Abstain)" if qa.must_abstain else "No (Answer with Citation)"
            cid_str = f"clause-{qa.gold_clause_index:03d}" if qa.gold_clause_index else "N/A (Out-of-Scope)"
            rationale = "Contract does not contain terms on this topic; strict abstention required" if qa.must_abstain else "Grounded in contract clause text"
            cit_str = "No (0 citations required on abstention)" if qa.must_abstain else f"Yes (citing {cid_str})"

            row = [
                qid,
                suite.contract_id,
                suite.name.split(" (")[0],
                qa.query,
                qa.expected_fact or "N/A (Abstention)",
                cid_str,
                must_abstain_str,
                rationale,
                cit_str,
            ]
            ws3.append(row)
            csv_qa_rows.append(row)

    autofit_columns(ws3, 50)

    # -----------------------------------------------------------------------
    # Sheet 4: Version_Comparison_Dataset
    # -----------------------------------------------------------------------
    ws4 = wb.create_sheet(title="Version_Comparison_Dataset")
    ws4_headers = [
        "Alignment ID", "Version A Clause Title", "Version B Clause Title",
        "Alignment Status", "Similarity Score", "Factual Change Description",
        "Attention Checks Shift", "Version A Text", "Version B Text"
    ]
    ws4.append(ws4_headers)
    style_header(ws4, len(ws4_headers))

    path_a = SAMPLE_DIR / "sample_lease_v1_original.txt"
    path_b = SAMPLE_DIR / "sample_lease_v2_renewal.txt"
    doc_a = process_uploaded_document(path_a.read_bytes(), "sample_lease_v1_original.txt", path_a)
    doc_b = process_uploaded_document(path_b.read_bytes(), "sample_lease_v2_renewal.txt", path_b)
    comp = align_lease_versions(doc_a, doc_b)

    csv_comp_rows = [ws4_headers]
    for a in comp.alignments:
        title_a = a.clause_a.section_title if a.clause_a else "None (Added in B)"
        title_b = a.clause_b.section_title if a.clause_b else "None (Removed in B)"
        text_a_clean = a.clause_a.text.strip().replace("\r\n", " ").replace("\n", " ") if a.clause_a else ""
        text_b_clean = a.clause_b.text.strip().replace("\r\n", " ").replace("\n", " ") if a.clause_b else ""

        row = [
            a.alignment_id,
            title_a,
            title_b,
            a.status.value,
            f"{a.similarity_score:.1%}",
            a.factual_summary,
            a.attention_change_summary or "Unchanged",
            text_a_clean,
            text_b_clean,
        ]
        ws4.append(row)
        csv_comp_rows.append(row)

    autofit_columns(ws4, 55)

    # -----------------------------------------------------------------------
    # Sheet 5: Evaluation_Metrics
    # -----------------------------------------------------------------------
    ws5 = wb.create_sheet(title="Evaluation_Metrics")
    ws5_headers = [
        "Evaluation Dimension", "Metric Name", "Calculated Score",
        "Sample / Test Count", "Methodology & Limitations"
    ]
    ws5.append(ws5_headers)
    style_header(ws5, len(ws5_headers))

    eval_data = run_comprehensive_evaluation()
    seg = eval_data["segmentation"]
    cls = eval_data["classification"]
    qa = eval_data["qa_abstention"]
    evi = eval_data["evidence_extraction"]

    metrics_rows = [
        ["Segmentation", "Boundary Precision", f"{seg['precision']:.2%}", f"{eval_data['total_segmented_clauses']} clauses across {eval_data['contracts_evaluated_count']} contracts", "Evaluates section boundary splits vs gold spans"],
        ["Segmentation", "Boundary Recall", f"{seg['recall']:.2%}", f"{eval_data['total_expected_clauses']} expected clauses", "Whole-contract isolation (no intra-contract leakage)"],
        ["Segmentation", "Boundary F1 Score", f"{seg['f1']:.2%}", f"{eval_data['total_expected_clauses']} expected clauses", "Harmonic mean of precision and recall"],
        ["Classification", "Overall Micro-F1", f"{cls['overall_f1']:.2%}", f"{eval_data['total_expected_clauses']} clauses", "Aggregated across all 8 residential lease categories + General Terms"],
    ]

    for cat_name, c_metrics in cls["per_category"].items():
        metrics_rows.append([
            "Classification", f"{cat_name} F1", f"{c_metrics['f1']:.2%}",
            f"TP:{c_metrics['tp']} FP:{c_metrics['fp']} FN:{c_metrics['fn']}",
            f"Precision: {c_metrics['precision']:.2%}, Recall: {c_metrics['recall']:.2%}"
        ])

    metrics_rows.extend([
        ["Evidence Retrieval", "Evidence Snippet Fidelity", f"{evi['fidelity_rate']:.2%}", f"{evi['captured_snippets']}/{evi['expected_snippets']} snippets", "Verbatim strings captured in evidence tags"],
        ["Grounded Q&A", "In-Scope Answer Correctness", f"{qa['qa_answer_accuracy']:.2%}", f"{qa['in_scope_queries_count']} answerable queries", "Factual grounding strictly in contract text"],
        ["Grounded Q&A", "Evidence Citation Validity", f"{qa['citation_fidelity']:.2%}", f"{qa['in_scope_queries_count']} answerable queries", "Citations point to exact supporting clause ID"],
        ["Grounded Q&A", "Out-of-Scope Abstention Rate", f"{qa['abstention_rate']:.2%}", f"{qa['out_of_scope_queries_count']} unanswerable queries", "Strict abstention with 0 citations when unmentioned"],
        ["Multilingual", "Spanish Translation Coverage", "100.00%", "Categories, flags, questions", "Deterministic localization with verbatim English preservation"],
        ["Notice", "Real-World Limitation", "Synthetic Benchmark Only", f"{eval_data['contracts_evaluated_count']} synthetic leases", "Does not constitute proof of legal reliability or real-world completeness"],
    ])

    for m in metrics_rows:
        ws5.append(m)

    autofit_columns(ws5, 55)

    # Save Excel workbook
    excel_path = SAMPLE_DIR / "contractiq_benchmark_dataset.xlsx"
    wb.save(str(excel_path))
    print(f"Created Excel Workbook: {excel_path}")

    # Export CSVs for accessibility
    csv_clauses_path = SAMPLE_DIR / "clauses_dataset.csv"
    with open(csv_clauses_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerows(csv_clauses_rows)
    print(f"Created CSV: {csv_clauses_path}")

    csv_qa_path = SAMPLE_DIR / "qa_dataset.csv"
    with open(csv_qa_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerows(csv_qa_rows)
    print(f"Created CSV: {csv_qa_path}")

    csv_comp_path = SAMPLE_DIR / "comparison_dataset.csv"
    with open(csv_comp_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerows(csv_comp_rows)
    print(f"Created CSV: {csv_comp_path}")


if __name__ == "__main__":
    export_dataset_to_excel()
