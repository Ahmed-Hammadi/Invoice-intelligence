# 📄 Invoice Intelligence — OCR + LLM Extraction Pipeline

## Overview
**Invoice Intelligence** is an end-to-end AI system for **automated invoice digitization and analysis**.  
It combines **layout-aware OCR**, **Large Language Models (LLMs)**, and a **scalable backend API** to extract structured invoice data from PDFs or scanned images in both **English** and **French**.  
The pipeline supports batch uploads, database storage, and a **React-based voice-enabled UI** for user interaction.  

---

## 🧠 Key Features
- **Hybrid OCR + LLM pipeline** — Combines *docTR* and *LLaMA-based* parsing for high-accuracy extraction.  
- **Multilingual support** — Handles invoices in both English and French with automatic normalization.  
- **Smart prompt engineering** — Enforces consistent JSON schema for structured outputs.  
- **FastAPI backend** — RESTful API with endpoints for file upload and data retrieval.  
- **PostgreSQL persistence** — Scalable database integration using SQLAlchemy ORM.  
- **React voice-enabled UI** — Frontend for interacting with processed invoices.  
- **Extensible architecture** — Future-ready for RAG-based analytics and conversational interfaces.  

---

## 🧩 System Architecture
```mermaid
graph TD
A[PDF / Image Upload] --> B(OCR Layer - docTR / pdfplumber / fitz)
B --> C[LLM Parser - LLaMA / Qwen / DeepSeek via LM Studio]
C --> D[FastAPI Backend]
D --> E[PostgreSQL Database]
E --> F[React Voice-UI]
```

---

## 🛠️ Tech Stack
**Backend:**
- Python 3.11  
- FastAPI  
- SQLAlchemy ORM  
- PostgreSQL  
- pdfplumber / PyMuPDF (fitz)  
- docTR (db_resnet50 + crnn_vgg16_bn)  
- LM Studio (local LLM inference via OpenAI-compatible API)

**Frontend:**
- React.js (voice-ui)  
- TailwindCSS / Vite  
- Axios / REST API Integration  
- SpeechRecognition API  

---

## ⚙️ Installation & Setup

### 1️⃣ Clone the Repository
```bash
git clone https://github.com/Hammadi-Ahmed/Invoice-intelligence.git
cd invoice-intelligence
```

### 2️⃣ Backend Setup
Create a virtual environment and install dependencies:  
```bash
cd backend
python -m venv .venv
source .venv/bin/activate    # on Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file in `backend/` (example below):  
```env
DATABASE_URL=postgresql+psycopg2://user:password@localhost:5432/invoices
LLM_API_URL=http://127.0.0.1:1234/v1/chat/completions
LLM_MODEL=llama-2-7b-chat
```

Run the backend:  
```bash
uvicorn main:app --reload
```

### 3️⃣ Database Setup
Initialize the PostgreSQL database:  
```bash
python
>>> from database import Base, engine
>>> import models
>>> Base.metadata.create_all(bind=engine)
```

### 4️⃣ Frontend Setup (voice-ui)
```bash
cd ../voice-ui
npm install
npm run dev
```

Your React app will start at [http://localhost:3000](http://localhost:3000).  

---

## 🚀 Usage

**1. Upload invoices via API or frontend:**  
`POST /upload` — accepts one or multiple PDF/JPG/PNG files.  

**2. Retrieve extracted data:**  
`GET /data` — returns all invoices stored in the database.  

Example JSON output:
```json
{
  "id": 1,
  "file_name": "invoice_203.pdf",
  "vendor": "Super Fournitures SARL",
  "client": "Marvelous Studios",
  "date": "2023-03-15",
  "invoice_number": "2023459",
  "total": 135.50,
  "date_process": "2025-10-18 14:33:52"
}
```

---

## 🧪 Experimental Insights

- Benchmarked multiple LLMs (**LLaMA**, **Qwen**, **Mistral**, **DeepSeek**, and distilled variants) under identical prompts.  
- Found **LLaMA** to be the most accurate, with **DeepSeek Distilled LLaMA** providing the best performance–efficiency balance.  
- Iterative **prompt engineering** ensured structured, multilingual outputs adhering to a strict JSON schema.  
- Compared several OCR systems (**Tesseract**, **OCRFlux**, **DONUT**) before selecting **docTR** for its superior layout awareness.  

---

## 🔮 Future Work

- Implement a **RAG-based chatbot** to interact with the invoice database using natural language queries (e.g., “Show invoices above €500 this month”).  
- Integrate **analytics and visualization dashboards** for expense monitoring and vendor statistics.  
- Optimize the pipeline for **real-time inference** using lighter LLMs and ONNX runtime.  

---

## 📁 Project Structure
```
invoice-intelligence/
│
├── backend/
│   ├── main.py
│   ├── invoice_extractor.py
│   ├── models.py
│   ├── database.py
│   ├── requirements.txt
│   └── uploads/
│
├── voice-ui/
│   ├── src/
│   ├── public/
│   ├── package.json
│   └── ...
│
├── .gitignore
├── README.md
└── LICENSE
```

---

## 👨‍💻 Author
**Ahmed Hammadi**  
AI & Software Engineering Student — ENET’Com  
Passionate about AI-powered automation, OCR systems, and document intelligence.
