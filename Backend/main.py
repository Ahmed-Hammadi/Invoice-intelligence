from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import List
import os
import shutil
from invoice_extractor import process_file
from database import SessionLocal, get_db
from models import Invoice
from sqlalchemy.orm import Session
from fastapi.responses import JSONResponse
import logging
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

app = FastAPI()

# Enable CORS for React dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/upload")
async def upload_files(files: List[UploadFile] = File(...)):
    db: Session = next(get_db())
    inserted_rows = []

    for file in files:
        file_path = os.path.join(UPLOAD_DIR, file.filename)

        # Save the uploaded file
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        try:
            # Run through pipeline - process_file already handles database insertion
            invoice_data = process_file(file_path)

            if invoice_data:
                # Just return the data, don't insert again
                inserted_rows.append(invoice_data)
            else:
                logging.error(f"Failed to process file: {file.filename}")

        except Exception as e:
            logging.error(f"Error processing file {file.filename}: {str(e)}")

    return JSONResponse(content={"rows": inserted_rows})


@app.get("/data")
async def get_data():
    db: Session = next(get_db())
    invoices = db.query(Invoice).order_by(Invoice.id.desc()).all()
    return [inv.as_dict() for inv in invoices]
