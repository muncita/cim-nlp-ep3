import random
from locust import HttpUser, between, task

MENSAJES = [
    "cual es mi saldo actual",
    "no cacho por que subio mi boleta este mes",
    "como activo el roaming internacional",
    "no tengo internet en casa ayuda",
    "quiero dar de baja mi plan",
]


class ChatbotUser(HttpUser):
    wait_time = between(0.5, 1.5)

    @task
    def enviar_mensaje(self):
        self.client.post(
            "/api/v1/chat/message",
            json={
                "session_id": f"user_{random.randint(1, 50)}",
                "message": random.choice(MENSAJES),
            },
            headers={"X-API-Key": "cim-nlp-secret-2026"}
        )