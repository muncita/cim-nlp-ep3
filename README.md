# Chatbot Inteligente Multicanal con Procesamiento de Lenguaje Natural (CIM-NLP)

**Asignatura:** ITY1102 – Arquitectura de Sistemas de Inteligencia Artificial  
**Evaluación:** Evaluación Parcial N°3 (Despliegue y Optimización de Sistema IA Empresarial)  
**Integrantes:** Monserratt Aldea, Fabian Farias, Enzo Gabrielli  

---

## 1. Descripción del Proyecto

**CIM-NLP** es un prototipo de sistema conversacional empresarial orientado al sector de telecomunicaciones en Chile. Su objetivo es automatizar consultas repetitivas y mejorar los tiempos de respuesta mediante un pipeline de Procesamiento de Lenguaje Natural (NLP) que integra:

* **Anonimización de PII (Data Anonymizer Proxy):** Enmascaramiento automático de RUT chileno, correos electrónicos y números telefónicos (`[RUT_TOKEN]`, `[EMAIL_TOKEN]`, `[PHONE_TOKEN]`) en cumplimiento con la Ley N° 19.628.
* **Normalización de Español Chileno:** Estandarización de modismos locales (ej. *"cachar"*, *"boleta"*) previo a la clasificación.
* **Clasificador de Intenciones:** Modelo supervisado (`TfidfVectorizer` + `LogisticRegression` en `scikit-learn`) con cálculo de puntaje de confianza y derivación automática a ejecutivos humanos (`handover_triggered`) ante baja confianza o solicitudes críticas de baja (`churn_retention`).
* **Motor RAG (Retrieval-Augmented Generation):** Recuperación de artículos de preguntas frecuentes (FAQ) mediante similitud cosenoidal con trazabilidad de fuentes (`rag_sources`).
* **Dashboard Operativo Interactivo:** Interfaz en Streamlit para monitorear KPIs, distribución de intenciones, confianza del modelo y trazabilidad de interacciones.

---

## 2. Estructura del Repositorio

```text
cim-nlp-ep3/
├── app/
│   └── main.py              # API REST en FastAPI (Swagger /docs, NLP, RAG, métricas)
├── dashboard/
│   └── app_dashboard.py     # Dashboard interactivo de monitoreo en Streamlit
├── tests/
│   └── test_api.py          # Pruebas unitarias y de integración con Pytest
├── locustfile.py            # Pruebas de carga y rendimiento (p50, p95, p99, RPS)
├── Dockerfile               # Definición de imagen Docker para la API
├── requirements.txt         # Dependencias del proyecto en Python
└── README.md                # Documentación técnica del repositorio
```

---

## 3. Requisitos Previos e Instalación Local

* **Python 3.10+**
* **Docker** (opcional, para ejecución en contenedor)

1. Clonar el repositorio y entrar al directorio del proyecto:
   ```bash
   git clone https://github.com/<tu-usuario>/cim-nlp-ep3.git
   cd cim-nlp-ep3
   ```

2. Instalar las dependencias:
   ```bash
   python -m pip install --upgrade pip
   python -m pip install -r requirements.txt
   python -m pip install httpx2
   ```

---

## 4. Ejecución del Sistema

### 4.1 Levantar la API REST (FastAPI + Swagger UI)
En una terminal ubicada en la raíz del proyecto (`cim-nlp-ep3`):
```bash
python -m uvicorn app.main:app --reload --port 8000
```
* **Documentación interactiva (Swagger UI):** `http://127.0.0.1:8000/docs`
* **Health Check:** `http://127.0.0.1:8000/healthz`

### 4.2 Levantar el Dashboard Interactivo (Streamlit)
Con la API en ejecución, abre una segunda terminal en la raíz del proyecto y ejecuta:
```bash
python -m streamlit run dashboard/app_dashboard.py
```
* **Interfaz Web Dashboard:** `http://localhost:8501`

---

## 5. Ejecución de Pruebas (Testing y Carga)

### 5.1 Pruebas Unitarias y de Integración (`Pytest`)
```bash
python -m pytest -v
```

### 5.2 Pruebas de Carga y Rendimiento (`Locust`)
Con la API corriendo en el puerto `8000`, ejecuta en otra terminal:
```bash
python -m locust -f locustfile.py --host=http://127.0.0.1:8000
```
* **Interfaz Web Locust:** `http://localhost:8089`
* **Resultados de referencia obtenidos (2.891 peticiones):**
  * **Throughput:** `48,3 RPS`
  * **Latencia Mediana (p50):** `7 ms`
  * **Latencia Percentil 95 (p95):** `23 ms`
  * **Latencia Percentil 99 (p99):** `40 ms`
  * **Tasa de errores:** `0%`

---

## 6. Despliegue con Docker

Para construir y ejecutar la API dentro de un contenedor Docker:

```bash
docker build -t cim-nlp-api:latest .
docker run -d -p 8000:8000 --name cim-nlp-container cim-nlp-api:latest
```

---

## 7. Endpoints Principales de la API

| Método | Ruta | Descripción |
| :--- | :--- | :--- |
| `GET` | `/healthz` | Verifica el estado operativo del servicio. |
| `POST` | `/api/v1/chat/message` | Procesa un mensaje, anonimiza PII, clasifica intención y retorna respuesta con fuentes RAG. |
| `GET` | `/api/v1/metrics/summary` | Entrega métricas agregadas e historial reciente para el dashboard. |