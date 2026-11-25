import streamlit as st
import requests
import pandas as pd

st.set_page_config(page_title="CIM-NLP Dashboard Operativo", layout="wide")
st.title("Dashboard Operativo — Chatbot Inteligente Multicanal (CIM-NLP)")

API_URL = "http://127.0.0.1:8000"

try:
    res = requests.get(f"{API_URL}/api/v1/metrics/summary", timeout=3).json()
except Exception:
    st.error("No se pudo conectar con la API en http://127.0.0.1:8000. Verifica que Uvicorn esté ejecutándose.")
    st.stop()

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Consultas", res["total_messages"])
col2.metric("Automatizadas (IA)", res["automated_messages"])
col3.metric("Derivadas a Humano", res["handover_messages"])
col4.metric("Tasa Automatización", f"{res['automation_rate_pct']}%", delta="Meta: 60%")

st.divider()

if res["recent_logs"]:
    df = pd.DataFrame(res["recent_logs"])
    c_left, c_right = st.columns(2)
    with c_left:
        st.subheader("Distribución de Intenciones Detectadas")
        st.bar_chart(df["intent_detected"].value_counts())
    with c_right:
        st.subheader("Confianza del Modelo por Consulta")
        st.line_chart(df["confidence_score"])

    st.subheader("Trazabilidad e Interpretabilidad (Últimas Interacciones)")
    st.dataframe(
        df[
            [
                "session_id",
                "anonymized_query",
                "intent_detected",
                "confidence_score",
                "handover_triggered",
                "rag_sources",
            ]
        ],
        use_container_width=True,
    )
else:
    st.info("Aún no hay mensajes registrados. Envía consultas desde Swagger (/docs) para ver métricas en tiempo real.")