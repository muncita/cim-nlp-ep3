import os
import re
import json
from typing import List, Optional
from fastapi import FastAPI, Depends, HTTPException, Header, Security, status
from fastapi.security import APIKeyHeader
from pydantic import BaseModel
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics.pairwise import cosine_similarity

API_KEY = os.getenv("API_KEY", "cim-nlp-secret-2026")
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def verify_api_key(api_key: str = Security(api_key_header)):
    if api_key != API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Acceso denegado: API Key inválida o ausente en cabecera X-API-Key",
        )
    return api_key


app = FastAPI(
    title="CIM-NLP Chatbot Empresarial API",
    description="API REST para Chatbot Multicanal NLP con anonimización PII, RAG y métricas.",
    version="1.0.0",
)

TRAIN_TEXTS = [
    "cual es mi saldo actual", "cuanto debo en mi cuenta", "consultar saldo disponible",
    "cual es mi saldo", "dime mi saldo", "ver saldo",
    "por que subio mi boleta", "no cacho mi factura del mes", "detalle de cobro mensual",
    "como activo el roaming", "roaming internacional precios", "usar datos en el extranjero",
    "quiero dar de baja mi plan", "cancelar contrato de telefono", "solicitar baja del servicio",
    "no tengo internet en casa", "falla de fibra optica sin señal", "soporte tecnico internet lento",
]
TRAIN_LABELS = [
    "consult_balance", "consult_balance", "consult_balance",
    "consult_balance", "consult_balance", "consult_balance",
    "billing_inquiry", "billing_inquiry", "billing_inquiry",
    "roaming_info", "roaming_info", "roaming_info",
    "churn_retention", "churn_retention", "churn_retention",
    "tech_support", "tech_support", "tech_support",
]

FAQ_DOCS = [
    {
        "id": "FAQ-101",
        "title": "Consulta de saldo y ciclo de facturación",
        "content": "Puedes revisar tu saldo y fecha de vencimiento en tu boleta mensual o en la app de clientes.",
    },
    {
        "id": "FAQ-104",
        "title": "Variaciones en la boleta y cobros adicionales",
        "content": "Las variaciones en la boleta pueden deberse a consumos fuera del plan, cuotas de equipo o ajustes prorrateados.",
    },
    {
        "id": "FAQ-212",
        "title": "Activación de Roaming Internacional",
        "content": "El roaming se activa antes de viajar desde la app o configurando datos en itinerancia con un pase diario o mensual.",
    },
    {
        "id": "FAQ-305",
        "title": "Soporte técnico por caída de internet o fibra",
        "content": "Reinicia el router durante 30 segundos y revisa las luces ópticas; si persiste, se genera ticket técnico.",
    },
]

shared_vec = TfidfVectorizer(ngram_range=(1, 2))
X_train = shared_vec.fit_transform(TRAIN_TEXTS)
clf = LogisticRegression(max_iter=500)
clf.fit(X_train, TRAIN_LABELS)
faq_matrix = shared_vec.transform([d["content"] + " " + d["title"] for d in FAQ_DOCS])

SESSION_LOGS: List[dict] = []


class ChatRequest(BaseModel):
    session_id: str = "sess_demo_01"
    message: str


class ChatResponse(BaseModel):
    session_id: str
    anonymized_query: str
    intent_detected: str
    confidence_score: float
    handover_triggered: bool
    rag_sources: List[str]
    response: str


def anonymize_pii(text: str) -> str:
    text = re.sub(r"\b\d{1,2}\.?\d{3}\.?\d{3}-[\dkK]\b", "[RUT_TOKEN]", text)
    text = re.sub(r"\b[\w\.-]+@[\w\.-]+\.\w+\b", "[EMAIL_TOKEN]", text)
    text = re.sub(r"(\+56\s?9\s?\d{4}\s?\d{4}|\b9\d{8}\b)", "[PHONE_TOKEN]", text)
    return text


def normalize_slang(text: str) -> str:
    replacements = {
        "cachar": "entender",
        "boleta": "factura",
        "lukas": "pesos",
        "lucas": "pesos",
    }
    words = text.lower().split()
    return " ".join(replacements.get(w, w) for w in words)


@app.get("/healthz")
def healthz():
    return {"status": "ok", "service": "cim-nlp-api"}


@app.post(
    "/api/v1/chat/message",
    response_model=ChatResponse,
    dependencies=[Depends(verify_api_key)],
)
def process_message(req: ChatRequest):
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="El mensaje no puede estar vacío.")

    anon_text = anonymize_pii(req.message)
    norm_text = normalize_slang(anon_text)

    vec_msg = shared_vec.transform([norm_text])
    probs = clf.predict_proba(vec_msg)[0]
    best_idx = int(probs.argmax())
    intent = str(clf.classes_[best_idx])
    confidence = round(float(probs[best_idx]), 4)

    sims = cosine_similarity(vec_msg, faq_matrix)[0]
    top_indices = sims.argsort()[::-1][:2]
    sources = [f"{FAQ_DOCS[i]['id']}: {FAQ_DOCS[i]['title']}" for i in top_indices if sims[i] > 0.05]

    handover = confidence < 0.40 or intent == "churn_retention"

    if handover:
        reply = (
            "Derivo tu consulta a un ejecutivo especializado para entregarte una atención personalizada "
            "y resolver tu solicitud."
        )
    elif intent == "consult_balance":
        reply = "Tu saldo vigente de referencia es de $24.990 CLP. Revisa el detalle en tu boleta o app."
    else:
        best_doc = FAQ_DOCS[int(top_indices[0])]
        reply = best_doc["content"]

    result = {
        "session_id": req.session_id,
        "anonymized_query": anon_text,
        "intent_detected": intent,
        "confidence_score": confidence,
        "handover_triggered": handover,
        "rag_sources": sources,
        "response": reply,
    }
    SESSION_LOGS.append(result)
    return ChatResponse(**result)


@app.get("/api/v1/metrics/summary")
def metrics_summary():
    total = len(SESSION_LOGS)
    handovers = sum(1 for item in SESSION_LOGS if item["handover_triggered"])
    automated = total - handovers
    avg_conf = round(sum(item["confidence_score"] for item in SESSION_LOGS) / total, 4) if total else 0.0
    return {
        "total_messages": total,
        "automated_messages": automated,
        "handover_messages": handovers,
        "automation_rate_pct": round((automated / total) * 100, 2) if total else 0.0,
        "average_confidence": avg_conf,
        "recent_logs": SESSION_LOGS[-10:],
    }