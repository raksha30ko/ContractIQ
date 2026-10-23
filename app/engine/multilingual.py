"""
ContractIQ Multilingual Accessibility Module
Provides localized Spanish (es) educational translations for:
1. Clause categories and attention labels
2. Plain-language clause explanations and suggested counterparty questions
3. Attention flag reasons and uncertainty notes
4. Version comparison factual change descriptions and diff status labels
5. Grounded Q&A queries and answers with strict citations

Crucial Legal-Aid Principle:
- The original English contract text is ALWAYS preserved verbatim for evidence and authenticity.
- Translations are explicitly badged with "Machine Translated - For Educational Context Only"
  ("Traducción automática - Solo para fines educativos") to prevent consumer confusion.
"""

import re
from typing import NamedTuple
from app.engine.models import (
    AttentionLabelEnum,
    CategoryEnum,
    Clause,
    ClauseAlignment,
    ClauseDiffStatus,
    QAResponse,
)

SUPPORTED_LANGUAGES = {
    "en": "English",
    "es": "Español (Spanish)",
}

TRANSLATION_DISCLAIMER_EN = "Machine Translated - For Educational Context Only"
TRANSLATION_DISCLAIMER_ES = "Traducción automática - Solo para fines educativos"

# ---------------------------------------------------------------------------
# Category & Label Dictionaries
# ---------------------------------------------------------------------------

CATEGORY_TRANSLATIONS_ES: dict[CategoryEnum, str] = {
    CategoryEnum.TERMINATION: "Terminación y Salida Anticipada",
    CategoryEnum.PAYMENT_FEES: "Pago, Alquiler y Cargos por Demora",
    CategoryEnum.SECURITY_DEPOSIT: "Depósitos de Seguridad y Deducciones",
    CategoryEnum.AUTO_RENEWAL: "Renovación Automática y Retención",
    CategoryEnum.REPAIRS_MAINTENANCE: "Reparaciones y Mantenimiento",
    CategoryEnum.LANDLORD_ENTRY: "Derechos de Entrada del Propietario",
    CategoryEnum.LIABILITY: "Responsabilidad e Indemnización",
    CategoryEnum.PETS_RULES: "Mascotas y Reglas Generales",
    CategoryEnum.OTHER: "Términos Generales",
}

ATTENTION_LABEL_TRANSLATIONS_ES: dict[AttentionLabelEnum, str] = {
    AttentionLabelEnum.REVIEW_CAREFULLY: "Revisar cuidadosamente",
    AttentionLabelEnum.WORTH_CHECKING: "Vale la pena verificar",
    AttentionLabelEnum.NO_ISSUE: "Sin problemas detectados por estas comprobaciones",
    AttentionLabelEnum.UNCERTAIN: "Incierto / requiere revisión manual",
}

DIFF_STATUS_TRANSLATIONS_ES: dict[ClauseDiffStatus, str] = {
    ClauseDiffStatus.ADDED: "Agregada en Versión B",
    ClauseDiffStatus.REMOVED: "Eliminada en Versión B",
    ClauseDiffStatus.CHANGED: "Modificada",
    ClauseDiffStatus.UNCHANGED: "Sin cambios",
    ClauseDiffStatus.UNCERTAIN: "Coincidencia incierta / requiere verificación",
}

# ---------------------------------------------------------------------------
# Spanish Question & Keyword Normalizer for Cross-Language Q&A Retrieval
# ---------------------------------------------------------------------------

ES_TO_EN_TERMS = [
    (r"\b(?:alquiler|renta)\b", "rent"),
    (r"\b(?:cargo(?:s)?\s+por\s+demora|pago\s+tard[ií]o|multa|mora)\b", "late fee late charge"),
    (r"\b(?:dep[oó]sito(?:\s+de\s+seguridad)?|fianza)\b", "security deposit refund return"),
    (r"\b(?:devoluci[oó]n|reembolso)\b", "return refund"),
    (r"\b(?:terminaci[oó]n|cancelaci[oó]n|resvisi[oó]n|desalojo|mudanza)\b", "termination terminate vacate notice"),
    (r"\b(?:renovaci[oó]n|pr[oó]rroga|extensi[oó]n)\b", "renewal renew holdover rollover"),
    (r"\b(?:entrada|inspecci[oó]n|acceso|visita)\b", "entry access inspection hours notice"),
    (r"\b(?:mascota(?:s)?|perro(?:s)?|gato(?:s)?|animal(?:es)?)\b", "pet pets dog cat animal deposit fee"),
    (r"\b(?:reparaci[oó]n(?:es)?|mantenimiento|aver[ií]a|plomer[ií]a|da[ñn]o(?:s)?)\b", "repairs maintenance plumbing appliances deductible"),
    (r"\b(?:seguro(?:\s+de\s+inquilino)?|p[oó]liza)\b", "renter's insurance liability coverage"),
    (r"\b(?:responsabilidad|indemnizaci[oó]n)\b", "liability indemnify hold harmless"),
    (r"\b(?:cu[aá]nto|cu[aá]ndo|c[oó]mo|d[oó]nde|qu[eé])\b", ""),
]


def normalize_cross_lingual_query(query: str) -> str:
    """
    If a user submits a question in Spanish, augment the query with key English
    tenancy terminology so BM25 / lexical scoring can match English contract clauses.
    """
    expanded_terms = []
    for pattern, en_replacement in ES_TO_EN_TERMS:
        if re.search(pattern, query, re.IGNORECASE):
            expanded_terms.append(en_replacement)

    if expanded_terms:
        return f"{query} {' '.join(expanded_terms)}"
    return query


# ---------------------------------------------------------------------------
# Spanish Explanations & Counterparty Questions
# ---------------------------------------------------------------------------

def translate_explanation(category: CategoryEnum, text: str, flag_reasons: list[str]) -> str:
    """Translate or generate a plain Spanish explanation grounded in the clause text."""
    text_lower = text.lower()

    if category == CategoryEnum.TERMINATION:
        notice_m = re.search(r"(\d{1,2})\s+days?['\s]+(?:written\s+)?notice", text_lower)
        notice_str = f"requiere {notice_m.group(1)} días de aviso previo por escrito" if notice_m else "describe los requisitos"
        penalty_m = re.search(r"(\d+)\s+months?['\s]+rent", text_lower)
        penalty_str = f" y fija una penalización por salida anticipada equivalente a {penalty_m.group(1)} meses de alquiler" if penalty_m else ""
        return (
            f"Esta cláusula regula la rescisión del contrato antes de finalizar el plazo acordado. "
            f"Establece que {notice_str} para finalizar{penalty_str}. "
            f"Revise detenidamente en el texto original los métodos válidos de entrega del aviso y posibles deducciones."
        )

    elif category == CategoryEnum.PAYMENT_FEES:
        due_m = re.search(r"due\s+on\s+the\s+(\d{1,2}(?:st|nd|rd|th)?)", text_lower)
        due_str = f"el día {due_m.group(1)} de cada mes" if due_m else "las fechas estipuladas"
        grace_m = re.search(r"(\d{1,2})\s+days?['\s]+grace\s+period", text_lower)
        grace_str = f" con un período de gracia de {grace_m.group(1)} días" if grace_m else ""
        fee_m = re.search(r"\$(\d+(?:\.\d{2})?)|\b(\d{1,2})%\b", text_lower)
        fee_str = f", aplicando un cargo por demora de {fee_m.group(0)}" if fee_m else ""
        return (
            f"Esta cláusula detalla sus obligaciones de pago de renta. Indica que el alquiler vence {due_str}{grace_str}{fee_str} en caso de retraso. "
            f"Verifique la fecha límite exacta y los métodos de pago aceptados sin comisiones adicionales."
        )

    elif category == CategoryEnum.SECURITY_DEPOSIT:
        deposit_m = re.search(r"\$(\d{1,4}(?:,\d{3})*(?:\.\d{2})?)", text_lower)
        amt_str = f" de {deposit_m.group(0)}" if deposit_m else ""
        days_m = re.search(r"(\d{1,3})\s+days?.*(?:return|refund)", text_lower)
        days_str = f"dentro de los {days_m.group(1)} días posteriores a la desocupación" if days_m else "después de entregar las llaves"
        return (
            f"Esta cláusula fija los términos del depósito de seguridad{amt_str}. "
            f"Indica que el depósito será reembolsado {days_str}, descontando únicamente daños justificados "
            f"o cantidades adeudadas. Verifique qué deducciones por limpieza o reparaciones están permitidas."
        )

    elif category == CategoryEnum.AUTO_RENEWAL:
        notice_m = re.search(r"(\d{2,3})\s+days?['\s]+notice", text_lower)
        notice_str = f"a menos que notifique por escrito al menos {notice_m.group(1)} días antes del vencimiento" if notice_m else "a menos que se notifique la no renovación"
        rollover_type = "un nuevo período de 12 meses" if "year" in text_lower or "12 months" in text_lower else "un contrato de mes a mes"
        return (
            f"Esta cláusula estipula qué ocurre al terminar el período de alquiler. "
            f"Indica que el contrato se renovará automáticamente en {rollover_type} {notice_str}. "
            f"Tome nota de la fecha límite obligatoria para avisar si decide mudarse."
        )

    elif category == CategoryEnum.REPAIRS_MAINTENANCE:
        deductible_m = re.search(r"\$(\d{2,3})\s+(?:deductible|service\s+fee|per\s+repair|copay)", text_lower)
        deduct_str = f" y estipula un copago o tarifa de mantenimiento de ${deductible_m.group(1)} por solicitud" if deductible_m else ""
        return (
            f"Esta cláusula define las responsabilidades de mantenimiento y reparación{deduct_str}. "
            f"Distingue las obligaciones del arrendador (sistemas esenciales, estructura) de la conservación rutinaria del inquilino. "
            f"Revise el proceso para reportar averías urgentes y qué costos corren por cuenta del arrendatario."
        )

    elif category == CategoryEnum.LANDLORD_ENTRY:
        entry_m = re.search(r"(\d{1,2})\s+hours?['\s]+(?:prior\s+)?notice", text_lower)
        entry_str = f"requiere {entry_m.group(1)} horas de aviso previo para inspecciones rutinarias" if entry_m else "establece el derecho de inspección del propietario"
        return (
            f"Esta cláusula regula el acceso e inspección del propietario. {entry_str} "
            f"(excepto en casos de emergencia comprobada). Verifique el horario autorizado de visitas y la forma de notificación."
        )

    elif category == CategoryEnum.LIABILITY or category == CategoryEnum.LIABILITY_ENTRY:
        ins_str = "Señala la obligación de contratar seguro de responsabilidad civil para inquilinos. " if "renter's insurance" in text_lower or "renters insurance" in text_lower else ""
        return (
            f"Esta cláusula establece la distribución de responsabilidades e indemnizaciones por daños a la propiedad. "
            f"{ins_str}Revise si el arrendador limita su responsabilidad ante pérdidas personales o averías no imputables."
        )

    elif category == CategoryEnum.PETS_RULES:
        pet_fee_m = re.search(r"\$(\d+)\s+(?:non-refundable\s+)?pet\s+fee", text_lower)
        pet_rent_m = re.search(r"\$(\d+)\s+(?:per\s+month|monthly)\s+pet\s+rent", text_lower)
        notes = []
        if pet_fee_m:
            notes.append(f"tarifa de ${pet_fee_m.group(1)}")
        if pet_rent_m:
            notes.append(f"${pet_rent_m.group(1)}/mes de alquiler por mascota")
        summary_str = f" (incluye {', '.join(notes)})" if notes else ""
        return (
            f"Esta cláusula establece las normas sobre animales domésticos y reglas comunitarias del edificio{summary_str}. "
            f"Revise las restricciones por peso o raza, depósitos específicos y horarios de silencio o prohibición de fumar."
        )

    else:
        return (
            "Esta cláusula contiene disposiciones contractuales generales y operativas. "
            "Consulte el texto literal en inglés para revisar los compromisos específicos."
        )


def translate_counterparty_questions(category: CategoryEnum, flag_reasons: list[str]) -> list[str]:
    """Provide natural Spanish translations for consumer questions to ask the landlord."""
    questions: list[str] = []

    if category == CategoryEnum.TERMINATION:
        questions.append("¿Bajo qué circunstancias específicas (por ejemplo, traslado de trabajo o motivos médicos) se puede exonerar o rebajar la penalización por salida anticipada?")
        questions.append("¿Cuál es el medio formal obligatorio para entregar el aviso de desocupación (correo electrónico, carta física o correo certificado)?")
        if any("penalty" in r.lower() or "forfeit" in r.lower() for r in flag_reasons):
            questions.append("Si se encuentra un nuevo inquilino calificado de inmediato, ¿se cobrará igualmente la totalidad de la penalización?")

    elif category == CategoryEnum.PAYMENT_FEES:
        questions.append("¿Qué métodos de pago se aceptan sin recargos adicionales ni tarifas por procesamiento?")
        questions.append("¿El recargo por mora se aplica exactamente al terminar el período de gracia o hasta el final del horario comercial?")
        if any("daily" in r.lower() for r in flag_reasons):
            questions.append("¿Existe un tope máximo acumulado para los cargos diarios por mora?")

    elif category == CategoryEnum.SECURITY_DEPOSIT:
        questions.append("¿Se ofrece una inspección conjunta antes de la mudanza final para identificar reparaciones necesarias y evitar deducciones?")
        questions.append("¿El depósito se conservará en una cuenta bancaria separada y devengará intereses a favor del inquilino?")
        if any("carpet" in r.lower() or "cleaning" in r.lower() for r in flag_reasons):
            questions.append("¿Las tarifas de limpieza o alfombras se deducen automáticamente o solo si existe suciedad comprobada más allá del desgaste normal?")

    elif category == CategoryEnum.AUTO_RENEWAL:
        questions.append("¿Enviará la administración un recordatorio por escrito antes de la fecha límite para evitar la renovación automática?")
        questions.append("Si el contrato pasa a ser mes a mes, ¿cuál será el monto exacto del nuevo alquiler mensual?")

    elif category == CategoryEnum.REPAIRS_MAINTENANCE:
        questions.append("¿Cuál es el procedimiento de guardia y el tiempo de respuesta garantizado para emergencias de plomería, calefacción o cerrajería?")
        questions.append("¿Se cobra algún deducible o cargo por llamada al inquilino cuando el personal de mantenimiento realiza arreglos comunes?")
        questions.append("¿Quién debe asumir el cambio rutinario de filtros de aire acondicionado y baterías de detectores de humo?")

    elif category == CategoryEnum.LANDLORD_ENTRY:
        questions.append("Para visitas no urgentes, ¿en qué franja horaria (por ejemplo, de 9:00 a 17:00 en días laborables) se realizan las inspecciones?")
        questions.append("¿A través de qué medio (correo electrónico, mensaje de texto o aviso en la puerta) se enviará la notificación previa?")

    elif category == CategoryEnum.LIABILITY or category == CategoryEnum.LIABILITY_ENTRY:
        questions.append("¿Cuáles son los límites mínimos obligatorios de cobertura que debe incluir la póliza de seguro para inquilinos?")
        questions.append("¿Requiere el propietario figurar como 'interesado adicional' (additional interested party) en dicha póliza?")

    elif category == CategoryEnum.PETS_RULES:
        questions.append("¿Los animales de asistencia o apoyo emocional están exentos de pagar depósitos y alquiler mensual por mascota?")
        questions.append("¿Hay restricciones respecto a razas específicas, límites de peso o número máximo de animales permitidos?")
        questions.append("¿El depósito por mascotas es reembolsable si no se producen daños al desalojar la vivienda?")

    else:
        questions.append("¿Existe algún reglamento de la comunidad o anexo adicional que deba firmarse junto a este contrato?")

    return questions


def translate_flag_reason(reason_en: str) -> str:
    """Translate common English rule flag reasons to clear Spanish."""
    r_lower = reason_en.lower()
    if "substantial early termination penalty" in r_lower:
        return "Requiere una penalización sustancial por terminación anticipada (2 o más meses de renta)."
    if "automatic forfeiture of security deposit" in r_lower:
        return "Especifica la pérdida automática del depósito de seguridad o rentas prepagadas al rescindir anticipadamente."
    if "waiver of statutory notice" in r_lower:
        return "Menciona la renuncia a la notificación legal o posesión inmediata sin período de subsanación estándar."
    if "short notice period" in r_lower:
        return "Estipula un plazo de aviso previo corto antes de desocupar."
    if "unusually long notice period" in r_lower:
        return "Exige un plazo de aviso previo inusualmente largo antes de desocupar."
    if "exceeds standard consumer guidelines" in r_lower:
        return "El recargo por mora supera las pautas habituales del consumidor (generalmente <= 5%)."
    if "flat late fee" in r_lower and "high" in r_lower:
        return "El cargo fijo por mora es elevado en relación con los contratos residenciales habituales."
    if "compounding daily late fees" in r_lower:
        return "Aplica cargos diarios acumulativos por cada día de retraso en el pago."
    if "no grace period" in r_lower:
        return "No otorga período de gracia; los recargos por demora se aplican de inmediato tras el vencimiento."
    if "deposit return window" in r_lower:
        return "El plazo para devolver el depósito de seguridad supera los plazos habituales de 21 a 30 días."
    if "non-refundable" in r_lower:
        return "Identifica una parte del depósito como 'no reembolsable'."
    if "deductions for normal wear and tear" in r_lower:
        return "Permite deducciones por desgaste ordinario (las normas estándar suelen prohibir cobros por desgaste normal)."
    if "mandatory" in r_lower and "cleaning" in r_lower:
        return "Deducción obligatoria por limpieza independientemente del estado real de la vivienda al desocupar."
    if "locks into another full 1-year" in r_lower:
        return "Renueva automáticamente por otro período completo de 1 año si no se cancela a tiempo, en lugar de pasar a mes a mes."
    if "severe rent escalation" in r_lower:
        return "Impone un incremento drástico de renta (150% - 200%) si el inquilino permanece en la vivienda tras el vencimiento."
    if "landlord entry permitted with only" in r_lower:
        return "Permite la entrada del propietario con un aviso previo reducido (el estándar habitual es de 24 a 48 horas)."
    if "without advance notice for non-emergencies" in r_lower:
        return "Permite la entrada del arrendador en cualquier momento sin aviso previo para asuntos no urgentes."
    if "broad waiver of landlord liability" in r_lower:
        return "Exención amplia de responsabilidad del arrendador ante lesiones, robos o daños a bienes en la propiedad."
    if "broad tenant indemnification" in r_lower:
        return "Indemnización amplia que obliga al inquilino a exonerar al arrendador de toda reclamación."
    if "renter's liability insurance" in r_lower:
        return "Exige al inquilino mantener una póliza activa de seguro de responsabilidad civil para inquilinos."
    if "structural, plumbing, or hvac repairs" in r_lower:
        return "Asigna al inquilino la responsabilidad de reparaciones estructurales, fontanería o climatización."
    if "deductible or fee" in r_lower and "maintenance" in r_lower:
        return "Exige al inquilino pagar un deducible o tarifa por solicitud de reparación de mantenimiento."
    if "charges both a non-refundable pet fee" in r_lower:
        return "Cobra tanto una tarifa no reembolsable por mascota como renta mensual continua por animal."
    if "strict prohibition on pets" in r_lower:
        return "Prohibición estricta de animales sin excepción explícita para animales de servicio o asistencia médica."

    return reason_en


def translate_uncertainty_note(note_en: str | None) -> str | None:
    if not note_en:
        return None
    n_lower = note_en.lower()
    if "confidence in clause categorization is low" in n_lower:
        return "La certidumbre en la categorización de la cláusula es baja. Inspeccione el texto circundante para verificar el contexto."
    if "early termination conditions are ambiguous" in n_lower:
        return "Las condiciones de salida anticipada son ambiguas. Solicite al propietario aclaración por escrito de los costos."
    if "unspecified fee amount" in n_lower:
        return "Monto de tarifa no especificado con exactitud. Confirme por escrito la tabla exacta de cargos por demora."
    if "deposit return deadline is not stated" in n_lower:
        return "El plazo límite para la devolución del depósito no se especifica en días concretos. Verifique el plazo legal aplicable."
    if "notice period is not defined" in n_lower:
        return "El plazo de preaviso de entrada no se indica en horas o días. Solicite confirmar por escrito un mínimo de 24 horas."
    if "pet approval terms" in n_lower:
        return "Los requisitos y tarifas de admisión de mascotas no están detallados. Obtenga el anexo de mascotas por escrito."
    return note_en


# ---------------------------------------------------------------------------
# High-Level Localization Helpers
# ---------------------------------------------------------------------------

def localize_clause(clause: Clause, lang: str = "es") -> Clause:
    """Populates translated fields on Clause while leaving original text untouched."""
    if lang == "es":
        clause.language = "es"
        clause.translated_category = CATEGORY_TRANSLATIONS_ES.get(clause.category, clause.category.value)
        clause.translated_label = ATTENTION_LABEL_TRANSLATIONS_ES.get(clause.attention_label, clause.attention_label.value)
        clause.translated_explanation = translate_explanation(clause.category, clause.text, clause.flag_reasons)
        clause.translated_questions = translate_counterparty_questions(clause.category, clause.flag_reasons)
        clause.translated_uncertainty_note = translate_uncertainty_note(clause.uncertainty_note)
    else:
        clause.language = "en"
        clause.translated_category = clause.category.value
        clause.translated_label = clause.attention_label.value
        clause.translated_explanation = clause.plain_explanation
        clause.translated_questions = clause.counterparty_questions
        clause.translated_uncertainty_note = clause.uncertainty_note

    return clause


def localize_comparison_alignment(align: ClauseAlignment, lang: str = "es") -> ClauseAlignment:
    """Populates localized status and factual summaries on a comparison alignment."""
    if lang == "es":
        align.language = "es"
        align.translated_status = DIFF_STATUS_TRANSLATIONS_ES.get(align.status, align.status.value)
        # Translate factual summary
        fact = align.factual_summary
        fact = re.sub(r"Rent changed from \$([\d,]+) to \$([\d,]+)\.", r"El alquiler cambió de $\1 a $\2.", fact)
        fact = re.sub(r"Late fee changed from \$([\d,]+) to \$([\d,]+)\.", r"El recargo por mora cambió de $\1 a $\2.", fact)
        fact = re.sub(r"Security deposit changed from \$([\d,]+) to \$([\d,]+)\.", r"El depósito de seguridad cambió de $\1 a $\2.", fact)
        fact = re.sub(r"Grace period changed from (\d+) days to (\d+) days\.", r"El período de gracia cambió de \1 días a \2 días.", fact)
        fact = re.sub(r"Notice requirement changed from (\d+) days to (\d+) days\.", r"El plazo de aviso previo cambió de \1 días a \2 días.", fact)
        fact = re.sub(r"Early termination fee changed from (\d+) months' rent to (\d+) months' rent\.", r"La penalización por rescisión anticipada cambió de \1 a \2 meses de renta.", fact)
        fact = re.sub(r"Landlord advance entry notice changed from (\d+) hours to (\d+) hours\.", r"El aviso de entrada del propietario cambió de \1 horas a \2 horas.", fact)
        fact = re.sub(r"Renewal changed from month-to-month tenancy to an automatic 12-month extension\.", r"La renovación pasó de mes a mes a una extensión automática de 12 meses.", fact)
        align.translated_factual_summary = fact
    else:
        align.language = "en"
        align.translated_status = align.status.value
        align.translated_factual_summary = align.factual_summary

    return align


def localize_qa_response(qa_resp: QAResponse, lang: str = "es") -> QAResponse:
    """Provides a localized Spanish answer while preserving evidence citations."""
    if lang == "es":
        qa_resp.language = "es"
        if qa_resp.is_abstention:
            qa_resp.translated_answer = (
                "Esta respuesta no se puede determinar a partir del texto del contrato proporcionado. "
                "El documento no contiene términos o cláusulas suficientes sobre este tema."
            )
        else:
            # Produce grounded Spanish summary
            c = qa_resp.citations[0] if qa_resp.citations else None
            loc = f" (véase {c.section_title or c.clause_id})" if c else ""
            ans = qa_resp.answer
            # Map key facts to Spanish
            ans = re.sub(r"The late fee is \$([\d,]+)", r"El cargo por pago atrasado es de $\1", ans)
            ans = re.sub(r"Monthly rent is \$([\d,]+)", r"El alquiler mensual es de $\1", ans)
            ans = re.sub(r"The security deposit is \$([\d,]+)", r"El depósito de seguridad es de $\1", ans)
            ans = re.sub(r"returned within (\d+) days", r"devuelto dentro de los \1 días posteriores a la mudanza", ans)
            ans = re.sub(r"advance notice of (\d+) hours", r"aviso previo de \1 horas", ans)
            ans = re.sub(r"requires (\d+) days.*notice", r"requiere \1 días de notificación", ans)
            qa_resp.translated_answer = f"{ans}{loc}"
    else:
        qa_resp.language = "en"
        qa_resp.translated_answer = qa_resp.answer

    return qa_resp
