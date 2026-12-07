from fastapi.testclient import TestClient
from app.main import app, anonymize_pii

client = TestClient(app)
AUTH_HEADERS = {"X-API-Key": "cim-nlp-secret-2026"}


def test_healthz():
    res = client.get("/healthz")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_anonymize_pii():
    texto = "Mi rut es 18.456.789-K, correo test@empresa.cl y cel +56912345678"
    limpio = anonymize_pii(texto)
    assert "[RUT_TOKEN]" in limpio
    assert "[EMAIL_TOKEN]" in limpio
    assert "[PHONE_TOKEN]" in limpio
    assert "18.456.789-K" not in limpio


def test_chat_balance():
    res = client.post(
        "/api/v1/chat/message",
        json={"session_id": "test_01", "message": "cual es mi saldo actual"},
        headers=AUTH_HEADERS,
    )
    assert res.status_code == 200
    data = res.json()
    assert data["intent_detected"] == "consult_balance"
    assert data["handover_triggered"] is False


def test_chat_handover_baja():
    res = client.post(
        "/api/v1/chat/message",
        json={"session_id": "test_02", "message": "quiero dar de baja mi plan"},
        headers=AUTH_HEADERS,
    )
    assert res.status_code == 200
    assert res.json()["handover_triggered"] is True


def test_empty_message_400():
    res = client.post(
        "/api/v1/chat/message",
        json={"session_id": "test_03", "message": "   "},
        headers=AUTH_HEADERS,
    )
    assert res.status_code == 400

def test_anonymize_email_only():
    texto = "Escribeme a soporte.cliente@correo.cl para revisar"
    limpio = anonymize_pii(texto)
    assert "[EMAIL_TOKEN]" in limpio
    assert "soporte.cliente@correo.cl" not in limpio


def test_anonymize_phone_only():
    texto = "Llamame al +56987654321 durante la tarde"
    limpio = anonymize_pii(texto)
    assert "[PHONE_TOKEN]" in limpio
    assert "+56987654321" not in limpio


def test_chat_roaming_query():
    res = client.post(
        "/api/v1/chat/message",
        json={"session_id": "test_04", "message": "como activo el roaming internacional"},
        headers=AUTH_HEADERS,
    )
    assert res.status_code == 200
    data = res.json()
    assert "intent_detected" in data
    assert isinstance(data["confidence_score"], float)


def test_invalid_payload_422():
    res = client.post(
        "/api/v1/chat/message",
        json={"session_id": "test_05"},
        headers=AUTH_HEADERS,
    )
    assert res.status_code == 422


def test_metrics_summary():
    res = client.get("/api/v1/metrics/summary")
    assert res.status_code == 200
    data = res.json()
    assert "total_messages" in data
    assert "automation_rate_pct" in data

def test_unauthorized_without_api_key():
    response = client.post(
        "/api/v1/chat/message",
        json={"session_id": "sess_unauth", "message": "Hola, quiero ver mi saldo"},
    )
    assert response.status_code == 401