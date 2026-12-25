# CNC Sentinel AI

### AI-Powered Predictive Maintenance & Machine Health Monitoring

CNC Sentinel AI is an end-to-end predictive maintenance and machine health monitoring platform designed for CNC machines and 3D printers. It combines simulated machine telemetry, machine-learning-based failure prediction, SHAP explainability, MongoDB Atlas persistence, and multi-channel notification capabilities to demonstrate an intelligent, data-driven approach to equipment maintenance.

The platform provides a centralized dashboard for monitoring machine health, tracking operating conditions, analyzing failure risks, and managing maintenance activities.

---

## 🚀 Live Demo

**Live Application:** https://cnc-sentinel-ai.vercel.app/

**Backend API:** https://cnc-sentinel-ai-backend.onrender.com

**API Documentation:** https://cnc-sentinel-ai-backend.onrender.com/docs

**Health Check:** https://cnc-sentinel-ai-backend.onrender.com/health

**Readiness Check:** https://cnc-sentinel-ai-backend.onrender.com/ready

**GitHub Repository:** https://github.com/Aakashbarnawal/cnc-sentinel-ai

The application is deployed using Vercel, Render, and MongoDB Atlas.

---

## 📌 About the Project

Unexpected machine failures in industrial manufacturing can result in equipment downtime, increased maintenance expenses, and production interruptions. Traditional maintenance approaches often depend on fixed schedules or reactive repairs after a failure occurs.

**CNC Sentinel AI** demonstrates how machine learning and telemetry monitoring can support predictive maintenance workflows.

The platform generates simulated machine telemetry, monitors equipment operating conditions, estimates failure probabilities using a trained machine learning pipeline, and explains model predictions through SHAP.

It also maintains historical machine, telemetry, prediction, and maintenance records using MongoDB Atlas.

The system is designed as an engineering prototype to demonstrate an end-to-end predictive maintenance workflow.

### Project Objectives

- Monitor machine operating conditions through simulated telemetry.
- Track machine health indicators and operating parameters.
- Estimate equipment failure risk using machine learning.
- Explain model predictions using SHAP.
- Maintain historical telemetry and prediction records.
- Support preventive maintenance tracking.
- Provide a centralized monitoring dashboard.
- Integrate notification services for operational alerts.

---

## ✨ Key Features

- **Machine Health Monitoring:** Centralized monitoring of machine health indicators, operational status, risk levels, and degradation-related information.

- **CNC/3D-Printer Telemetry Simulation:** Software-based telemetry generation for virtual machines, supporting operating scenarios such as `normal`, `degrading`, `near_failure`, and `sensor_anomaly`.

- **Predictive Failure Detection:** Machine learning-based failure probability estimation using the production model pipeline.

- **XGBoost Prediction:** A trained XGBoost-based production model for predictive maintenance classification.

- **SHAP Explainability:** Feature-level explanations for model predictions, helping identify which input features contribute to the estimated failure risk.

- **Health and Risk Monitoring:** Machine health indicators and operational risk categorization to support monitoring and maintenance decisions.

- **Maintenance Tracking:** Storage and retrieval of maintenance events and historical maintenance information.

- **Telegram Alerts:** Integration with Telegram for operational notifications when enabled and configured.

- **Email Notifications:** SMTP-based notification support for configured email workflows.

- **Machine Health Reports:** Support for machine health reporting through the application's notification/reporting functionality.

- **MongoDB Atlas Persistence:** Cloud database storage for machine registries, telemetry readings, prediction records, and maintenance events.

- **FastAPI Backend:** RESTful API for machine information, telemetry, predictions, simulator operations, and maintenance data.

- **React/Vite Dashboard:** Modern monitoring interface for machine status, telemetry visualization, prediction information, and simulator controls.

---

## 🏗️ System Architecture

The application follows a three-layer architecture consisting of a React frontend, FastAPI backend, and MongoDB Atlas database.

```mermaid
flowchart TB
    USER["User / Browser"]

    subgraph FRONTEND["Frontend - Vercel"]
        UI["React + TypeScript"]
        VITE["Vite Dashboard"]
        AXIOS["Axios API Client"]
        UI --> VITE --> AXIOS
    end

    subgraph BACKEND["Backend - Render"]
        API["FastAPI Application"]
        ROUTES["REST API Endpoints"]
        SIM["Telemetry Simulator"]
        ML["XGBoost Production Model"]
        SHAP["SHAP Explainability"]
        MAINT["Maintenance Services"]
        NOTIF["Notification Services"]

        API --> ROUTES
        API --> SIM
        API --> ML
        ML --> SHAP
        API --> MAINT
        API --> NOTIF
    end

    subgraph DATABASE["Database - MongoDB Atlas"]
        MACHINES["machines"]
        TELEMETRY["telemetry_readings"]
        PREDICTIONS["prediction_records"]
        EVENTS["maintenance_events"]
    end

    EMAIL["SMTP Email"]
    TELEGRAM["Telegram Bot"]

    USER --> FRONTEND
    AXIOS <-->|"HTTPS / REST API"| API
    ROUTES <--> DATABASE
    SIM --> TELEMETRY
    ML --> PREDICTIONS
    MAINT <--> EVENTS
    NOTIF --> EMAIL
    NOTIF --> TELEGRAM
```

### Architecture Workflow

1. The telemetry simulator generates operating data for virtual machines.
2. The FastAPI backend manages simulator operations and application requests.
3. Machine information and telemetry readings are persisted in MongoDB Atlas.
4. The predictive maintenance service processes supported model inputs.
5. The XGBoost production pipeline generates failure probability estimates.
6. SHAP provides feature-level explanations for model predictions.
7. Prediction and maintenance information is stored in MongoDB Atlas.
8. The React dashboard retrieves application data through REST API endpoints.
9. Users monitor machine information, telemetry, predictions, and maintenance activity through the web interface.

### Production Deployment Architecture

| Component | Technology | Deployment |
|---|---|---|
| Frontend | React, TypeScript, Vite | Vercel |
| Backend | Python, FastAPI, Uvicorn | Render |
| Database | MongoDB Atlas | MongoDB Cloud |
| Machine Learning | XGBoost, Scikit-learn | Backend |
| Explainability | SHAP | Backend |
| Version Control | Git, GitHub | GitHub |

---

## 🧠 Machine Learning

CNC Sentinel AI uses a trained XGBoost-based production pipeline for predictive maintenance classification.

### Model Information

- **Algorithm:** XGBoost-based classification pipeline.
- **Training Dataset:** AI4I 2020 Predictive Maintenance Dataset.
- **Production Decision Threshold:** `0.33`.
- **Inference:** Failure probability estimation and binary classification.
- **Explainability:** SHAP-based feature attribution.

### Production Model Input Features

The production model expects the following six input features:

| Feature | Description |
|---|---|
| `type` | Machine type |
| `air_temperature_c` | Air temperature |
| `process_temperature_c` | Process temperature |
| `rotational_speed_rpm` | Rotational speed |
| `torque_nm` | Operating torque |
| `tool_wear_min` | Tool wear duration |

### Prediction Workflow

1. Receive the required model input features.
2. Validate and preprocess the input.
3. Execute the production model pipeline.
4. Generate a failure probability.
5. Apply the configured decision threshold of `0.33`.
6. Generate SHAP-based feature explanations.
7. Persist prediction information for further analysis.

### SHAP Explainability

SHAP (SHapley Additive exPlanations) is used to interpret model predictions.

It helps identify the contribution of individual input features to a prediction and makes the model's behaviour more transparent.

**Important:** The simulator's telemetry schema and the production model's input schema are different. Telemetry measurements are not automatically mapped into model features without an explicitly implemented and validated transformation.

---

## 📊 Dashboard

The CNC Sentinel AI operator dashboard provides a centralized interface for machine monitoring and predictive maintenance.

### 1. Overview & Metrics
- Machine fleet overview.
- Active machine information.
- Machine health indicators.
- Operational risk information.
- Backend connectivity status.

### 2. Telemetry Visualizer
- Temperature monitoring.
- Vibration information.
- Electrical current.
- Rotational speed.
- Tool wear and historical telemetry visualization.

### 3. AI Diagnostics & Predictions
- Failure probability estimates.
- Classification results.
- Prediction history.
- SHAP feature contributions.

### 4. Simulator Controls
- Simulator status monitoring.
- Start and stop controls.
- Virtual machine operating scenarios.
- Simulated telemetry generation.

### 5. Maintenance Log
- Maintenance event history.
- Machine maintenance information.
- Preventive and corrective maintenance records.

### 6. Notification Center
- Notification integration status.
- Telegram notification support.
- SMTP email configuration.
- Available email and reporting workflows.

---

## 🛠️ Technology Stack

| Category | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | Python, FastAPI, Uvicorn |
| Machine Learning | XGBoost, Scikit-learn |
| Explainability | SHAP |
| Data Processing | Pandas, NumPy |
| Database | MongoDB Atlas |
| Database Driver | PyMongo |
| Simulation | Python |
| Notifications | Telegram Bot API, SMTP |
| Testing | Pytest |
| Version Control | Git, GitHub |
| Frontend Hosting | Vercel |
| Backend Hosting | Render |

---

## 📁 Project Structure

```text
cnc-sentinel-ai/
│
├── backend/
│   ├── main.py
│   ├── database/
│   ├── schemas/
│   ├── services/
│   └── ...
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   └── ...
│   ├── public/
│   ├── index.html
│   ├── package.json
│   └── vite.config.ts
│
├── models/
│   ├── predictive_maintenance_model.joblib
│   ├── model_metadata.json
│   ├── predictive_maintenance_candidate.joblib
│   └── predictive_maintenance_candidate_metadata.json
│
├── tests/
│
├── requirements.txt
├── environment.yml
├── render.yaml
├── .env.example
├── .gitignore
└── README.md
```

---

## ⚙️ Local Setup

### Prerequisites

- Python 3.10
- Node.js and npm
- Git
- MongoDB Atlas account
- Code editor such as VS Code

### 1. Clone the Repository

```bash
git clone https://github.com/Aakashbarnawal/cnc-sentinel-ai.git

cd cnc-sentinel-ai
```

### 2. Backend Environment Setup

Create and activate a Python virtual environment.

**Windows CMD:**

```cmd
python -m venv .venv

.venv\Scripts\activate
```

Install dependencies:

```cmd
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Create a `.env` file in the project root using `.env.example` as a reference.

Example configuration:

```env
APP_ENV=development

MONGODB_URI=mongodb+srv://<username>:<password>@<cluster-host>/
MONGODB_DATABASE=predictive_maintenance
MONGODB_ALLOW_MOCK=false

CORS_ORIGINS=http://localhost:5173

EMAIL_ENABLED=false
TELEGRAM_ENABLED=false
```

Replace the MongoDB placeholders with your own Atlas connection details.

Never commit `.env` files or expose database credentials.

### 4. Start the Backend

From the project root:

```cmd
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

Backend:

```text
http://127.0.0.1:8000
```

API Documentation:

```text
http://127.0.0.1:8000/docs
```

### 5. Frontend Setup

Open another terminal:

```cmd
cd frontend

npm install
```

Create a `.env.local` file inside the `frontend` directory:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Start the frontend development server:

```cmd
npm run dev
```

Frontend:

```text
http://localhost:5173
```

### 6. Production Frontend Build

```cmd
npm run build
```

---

## 🔌 API Endpoints

The backend provides REST API endpoints through FastAPI.

### Main API Routes

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Backend health check |
| GET | `/ready` | Application readiness check |
| GET | `/api/v1/machines` | Retrieve machine information |
| GET | `/api/v1/telemetry` | Retrieve telemetry readings |
| GET | `/api/v1/predictions` | Retrieve prediction records |
| GET | `/api/v1/maintenance` | Retrieve maintenance records |
| GET | `/api/v1/simulator/status` | Retrieve simulator status |
| POST | `/api/v1/simulator/start` | Start the telemetry simulator |
| GET | `/api/v1/telegram/status` | Retrieve Telegram integration status |

Additional endpoints and request schemas are available through the interactive API documentation.

**Explore the deployed API:**

https://cnc-sentinel-ai-backend.onrender.com/docs

---

## 🗄️ MongoDB Atlas Database

The application uses MongoDB Atlas for persistent cloud data storage.

**Database Name:**

```text
predictive_maintenance
```

### Main Collections

| Collection | Purpose |
|---|---|
| `machines` | Machine information and registration records |
| `telemetry_readings` | Historical and simulated machine telemetry |
| `prediction_records` | Machine failure prediction records |
| `maintenance_events` | Maintenance activity and event history |

### Data Flow

```text
Virtual Machine Simulator
          |
          v
     FastAPI Backend
          |
          v
     MongoDB Atlas
          |
          +---- machines
          |
          +---- telemetry_readings
          |
          +---- prediction_records
          |
          +---- maintenance_events
          |
          v
    React Dashboard
```

The deployed backend communicates with MongoDB Atlas. The frontend accesses database information through the backend API rather than connecting directly to MongoDB.

---

## 🔔 Notification Configuration

The platform supports notification integrations through backend configuration.

### Email Notifications

Example SMTP configuration:

```env
EMAIL_ENABLED=true

SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USE_TLS=true
SMTP_USERNAME=<your-email>
SMTP_PASSWORD=<your-app-password>
SMTP_FROM_EMAIL=<your-email>
```

Use an authorized Gmail App Password when required.

### Telegram Notifications

Enable Telegram notifications through the backend environment configuration:

```env
TELEGRAM_ENABLED=true
```

Configure the required Telegram credentials using the environment variable names defined by the backend configuration.

Never place SMTP passwords, Telegram bot tokens, or other private credentials in frontend environment variables or source control.

---

## 🧪 Testing and Quality Assurance

The project includes automated backend and frontend validation.

### Backend Tests

Run:

```cmd
python -m pytest -q
```

**Latest recorded backend test result:**

- 103 tests passed.

### Frontend Tests

The frontend API configuration tests have been verified:

- 6 tests passed.

### Production Build

```cmd
cd frontend

npm run build
```

The Vite production build completed successfully.

### Additional Verification

- Backend health and readiness checks.
- MongoDB Atlas connectivity.
- Production model loading and inference.
- SHAP explanation execution.
- Simulator API operations.
- Frontend API URL validation.
- Production frontend build.
- Protected model artifact integrity.

---

## ☁️ Production Deployment

The application is deployed using three primary services.

### 1. Frontend — Vercel

**Production URL:**

https://cnc-sentinel-ai.vercel.app/

Framework: Vite

Root Directory:

```text
frontend
```

Build Command:

```text
npm run build
```

Output Directory:

```text
dist
```

Production environment variable:

```env
VITE_API_BASE_URL=https://cnc-sentinel-ai-backend.onrender.com
```

### 2. Backend — Render

**Production URL:**

https://cnc-sentinel-ai-backend.onrender.com

Start Command:

```bash
uvicorn backend.main:app --host 0.0.0.0 --port $PORT
```

Important production environment variables:

```env
APP_ENV=production
MONGODB_ALLOW_MOCK=false
MONGODB_DATABASE=predictive_maintenance
MONGODB_URI=<YOUR_MONGODB_ATLAS_URI>
CORS_ORIGINS=https://cnc-sentinel-ai.vercel.app
EMAIL_ENABLED=false
TELEGRAM_ENABLED=false
```

The production MongoDB URI and notification credentials must be configured securely through Render's environment settings.

### 3. Database — MongoDB Atlas

MongoDB Atlas provides cloud persistence for the deployed application.

Database:

```text
predictive_maintenance
```

The backend uses the Atlas connection URI to communicate with the database.

---

## 🔐 Security Considerations

- Keep MongoDB credentials in backend environment variables.
- Never expose database connection strings in frontend code.
- Never commit `.env` files, API tokens, or passwords.
- Configure CORS for trusted frontend origins only.
- Restrict MongoDB Atlas network access appropriately.
- Use a dedicated database user with appropriate permissions.
- Validate API inputs before processing.
- Avoid exposing sensitive connection information in logs.
- Keep production model artifacts protected from unintended replacement.

---

## ⚠️ Important Disclaimer

CNC Sentinel AI is an engineering prototype developed for predictive maintenance demonstration and experimentation.

- Machine telemetry is generated through a software simulator and does not represent measurements from physical industrial sensors.
- Predictions depend on the trained model and its supported input features.
- Model predictions are estimates, not guarantees of future machine failures.
- SHAP explains model behaviour but does not establish causal relationships.
- The application has not been validated as a certified industrial safety or equipment-control system.

Real-world industrial deployment would require physical sensor integration, domain-specific validation, reliability testing, and operational safety assessment.

---

## 🔮 Future Enhancements

- Integration with physical industrial IoT sensors.
- MQTT-based telemetry ingestion.
- Advanced time-series anomaly detection.
- Remaining Useful Life (RUL) estimation.
- Intelligent maintenance scheduling.
- Role-based authentication and access control.
- Model and data drift monitoring.
- Advanced predictive analytics and reporting.
- Expanded notification and alert management.

---

## 🎤 Project Introduction

"CNC Sentinel AI is an AI-powered predictive maintenance and machine health monitoring platform designed for CNC machines and 3D printers. It combines simulated machine telemetry, XGBoost-based failure prediction, SHAP explainability, machine health monitoring, maintenance tracking, and notification integration. The platform uses FastAPI for its backend, React and Vite for the frontend, MongoDB Atlas for persistent storage, and Render and Vercel for cloud deployment."

---

## 🧰 Tech Stack Summary

"The frontend is developed using React, TypeScript, and Vite, while the backend is powered by Python, FastAPI, and Uvicorn. XGBoost and Scikit-learn support predictive maintenance classification, with SHAP providing model explainability. MongoDB Atlas stores machine information, telemetry readings, predictions, and maintenance events. Python powers the simulator and backend services, and Pytest is used for automated testing."

---

## 👨‍💻 Author

**Aakash Barnawal**

B.Tech — Computer Science and Engineering (AI & ML)

KPR Institute of Engineering and Technology

- GitHub: https://github.com/Aakashbarnawal
- Project Repository: https://github.com/Aakashbarnawal/cnc-sentinel-ai
- Live Application: https://cnc-sentinel-ai.vercel.app/

---

<p align="center">
  <strong>CNC Sentinel AI</strong><br/>
  Intelligent Monitoring • Predictive Maintenance • Explainable AI
</p>