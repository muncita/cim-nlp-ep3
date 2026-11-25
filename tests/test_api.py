from fastapi.testclient import TestClient
from app.main import app, anonymize_pii

client = TestClient(app)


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
    )
    assert res.status_code == 200
    data = res.json()
    assert data["intent_detected"] == "consult_balance"
    assert data["handover_triggered"] is False


def test_chat_handover_baja():
    res = client.post(
        "/api/v1/chat/message",
        json={"session_id": "test_02", "message": "quiero dar de baja mi plan"},
    )
    assert res.status_code == 200
    assert res.json()["handover_triggered"] is True


def test_empty_message_400():
    res = client.post(
        "/api/v1/chat/message",
        json={"session_id": "test_03", "message": "   "},
    )
    assert res.status_code == 400