import os
import sys
import pdfplumber
import requests
import json
import re
from doctr.io import DocumentFile
from doctr.models import ocr_predictor
import logging
from typing import Optional, Dict, Any, List
import fitz
from datetime import datetime
from database import SessionLocal
import models
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

PROMPT_TEMPLATE = """
You are a highly accurate and consistent invoice parser that can process invoice text written in either English or French.

Your task is to extract the following fields and return **only a JSON object** with these exact keys:
- "Vendor" (The name of the company or sender issuing the invoice. This information is usually located near the top of the invoice, often grouped with other sender details such as address, contact info,  or logos. Look for labels like "From", "Vendor", "Seller",etc. [try understanding the context] or just the company name)
- "Client" (recipient's full name or company name, the client informations are usually close to each other)
- "Date" (must be normalized to 'YYYY-MM-DD' format, regardless of language or formatting)
- "Invoice Number" (numbers only, remove prefixes like "Invoice #", "Facture n°", etc.)
- "Total" (amount due, number only with dot as decimal separator, e.g., 135.50)

The invoice can be written in either English or French ; detect the language automatically and apply extraction accordingly.

If any field is missing or cannot be confidently found, return `null` for that field.

Output strictly and only a valid JSON object, with exactly and only the 5 required fields listed above. Do not add extra fields. Do not include any explanation or text before or after the JSON.
...
Example 1 (English) 
Input: 
SuperStore INVOICE # 36258 Date: Mar 06 2012 Bill To: Ship To: Ship Mode: First Class Aaron Bergman 98103, Seattle, Washington, United Balance Due: $50.10 

Output: 
json {{ "Vendor": "SuperStore", 
        "Invoice Number": "36258", 
        "Date": "2012-03-06", 
        "Client": "Aaron Bergman", 
        "Total": 50.10 }} 
Example 2 (French) 
Input: 
FACTURE n° 2023459 Date de facturation : 15 Mars 2023 Super Fournitures SARL 12 avenue des Champs Lyon contact@superfournitures.fr marvelous Studios 75 rue Lafayette Paris marvelous.Studios@gmail.com Montant total TTC : 135,50 € signature: flamant rose 
Output: 
json {{ "Vendor": "marvelous Studios" , 
        "Invoice Number": "2023459", 
        "Date": "2023-03-15", 
        "Client": "Super Fournitures SARL", 
        "Total": 135.50 }} 
Example 3 (French) 
Input: 
FACTURE n° 2023124 Date de facturation : 12 Juillet 2023 Les Dupans mail:JeanDupont@gmail.com Destiné à Les EXPESPLU mail:expsolu@yahoo.fr Montant total TTC : 557 TND signature: henry colutois 
Output: 
json {{ "Vendor": Les EXPESPLU, 
        "Invoice Number": "2023124", 
        "Date": "2023-07-12", 
        "Client": "Les dupans", 
        "Total": 557 }}

and here's the one you're assigned to do:
{invoice_text}
"""

LLM_API_URL = "http://127.0.0.1:1234/v1/chat/completions"
LLM_MODEL = "llama-2-7b-chat"
MODEL = ocr_predictor(det_arch="db_resnet50", reco_arch="crnn_vgg16_bn", pretrained=True)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def is_scanned_pdf_fitz(file_path: str) -> bool:
    try:
        doc = fitz.open(file_path)
        for page in doc:
            text = page.get_text("text")
            if text.strip():
                return False
        return True
    except Exception as e:
        logging.warning("Failed to check if PDF is scanned with PyMuPDF: %s", e)
        return False


def extract_text_with_pdfplumber(file_path: str) -> str:
    logging.info("Starting PDF text extraction with pdfplumber for %s", file_path)
    try:
        with pdfplumber.open(file_path) as pdf:
            pages_text = []
            for idx, p in enumerate(pdf.pages, start=1):
                logging.info("Extracting text from page %d", idx)
                t = p.extract_text() or ""
                pages_text.append(t)
            text = "\n\n".join(pages_text).strip()
            logging.info("pdfplumber extracted %d characters.", len(text))
            return text
    except Exception as e:
        logging.warning("pdfplumber failed: %s", e)
        return ""


def extract_text_per_box(file_path: str) -> List[str]:
    logging.info("Starting box-aware OCR extraction for %s", file_path)
    try:
        if file_path.lower().endswith(".pdf"):
            doc = DocumentFile.from_pdf(file_path)
        else:
            doc = DocumentFile.from_images(file_path)
        result = MODEL(doc)
        print(f"Detected {len(result.pages)} pages")
        boxes_text = []
        for page_idx, page in enumerate(result.pages, start=1):
            print(f"Page {page_idx+1} has {len(page.blocks)} blocks")
            for block_idx, block in enumerate(page.blocks, start=1):
                block_text_lines = []
                for line in block.lines:
                    line_text = " ".join(word.value for word in line.words)
                    block_text_lines.append(line_text)
                block_text = "\n".join(block_text_lines)
                logging.info(f"Page {page_idx} Block {block_idx} extracted with {len(block_text)} chars")
                boxes_text.append(block_text)
        return boxes_text
    except Exception as e:
        logging.exception("Box-aware extraction failed: %s", e)
        return []


def truncate_for_llm(s: str, max_chars: int = 50000) -> str:
    logging.info("Truncating text for LLM input to max %d characters.", max_chars)
    if not s:
        return ""
    s = s.strip()
    if len(s) <= max_chars:
        return s
    head = s[:max_chars]
    return head + "\n..."


def prepare_invoice_text_for_llm(file_path: str) -> str:
    logging.info("Preparing invoice text for LLM for file: %s", file_path)

    if file_path.lower().endswith(".pdf") and is_scanned_pdf_fitz(file_path):
        logging.info("PDF detected as scanned. Using OCR directly.")
        layout = extract_text_per_box(file_path)
        if not layout:
            logging.warning("No boxes detected by OCR fallback.")
            return ""
        combined_text = "\n\n--- BOX BREAK ---\n\n".join(layout)
        return truncate_for_llm(combined_text, max_chars=20000)

    if file_path.lower().endswith(".pdf"):
        pdf_text = extract_text_with_pdfplumber(file_path)
        if pdf_text and pdf_text.strip():
            logging.info("Using pdfplumber text for LLM input.")
            return truncate_for_llm(pdf_text, max_chars=20000)

    logging.info("Falling back to docTR OCR for LLM input.")
    layout = extract_text_per_box(file_path)
    if not layout:
        logging.warning("No boxes detected by OCR fallback.")
        return ""
    combined_text = "\n\n--- BOX BREAK ---\n\n".join(layout)
    return truncate_for_llm(combined_text, max_chars=20000)


def balanced_json_substring(s: str) -> Optional[str]:
    logging.info("Searching for balanced JSON substring in LLM output.")
    start = None
    brace_count = 0
    for i, ch in enumerate(s):
        if ch == "{":
            if start is None:
                start = i
            brace_count += 1
        elif ch == "}":
            brace_count -= 1
            if start is not None and brace_count == 0:
                return s[start:i + 1]
    return None


def query_llm(invoice_text: str) -> Dict[str, Any]:
    logging.info("Building prompt for LLM.")
    prompt = PROMPT_TEMPLATE.format(invoice_text=invoice_text)
    payload = {
        "model": LLM_MODEL,
        "messages": [
            {"role": "system", "content": "You are an expert invoice parser."},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.0
    }
    logging.info("Sending request to LLM API at %s", LLM_API_URL)
    resp = requests.post(
        LLM_API_URL,
        json=payload,
        headers={"Content-Type": "application/json"}
    )
    if resp.status_code != 200:
        raise ValueError(f"LLM returned status {resp.status_code}: {resp.text}")
    result = resp.json()
    content = None
    try:
        content = result["choices"][0]["message"]["content"]
    except Exception:
        content = result["choices"][0].get("text")
    if not content:
        raise ValueError("Empty LLM response content")
    json_substr = balanced_json_substring(content)
    if not json_substr:
        m = re.search(r"(\{.*\})", content, re.DOTALL)
        if m:
            json_substr = m.group(1)
        else:
            raise ValueError("No JSON returned by LLM")
    json_clean = re.sub(r",\s*([}\]])", r"\1", json_substr)
    parsed = json.loads(json_clean)
    expected_keys = ["Vendor", "Client", "Date", "Invoice Number", "Total"]
    output = {}
    for k in expected_keys:
        val = parsed.get(k) if isinstance(parsed, dict) else None
        if isinstance(val, str) and val.strip() == "":
            val = None
        output[k] = val if (val is not None) else None
    total = output.get("Total")
    if isinstance(total, str):
        total_norm = re.sub(r"[^\d,\.\-]", "", total)
        if total_norm.count(",") == 1 and total_norm.count(".") == 0:
            total_norm = total_norm.replace(",", ".")
        try:
            output["Total"] = float(total_norm) if total_norm not in ["", None] else None
        except Exception:
            output["Total"] = None
    logging.info("Final parsed invoice data: %s", output)
    return output


# --- SQLAlchemy insert  ---
def insert_into_db(data: Dict[str, Any], file_name: str):
    logging.info("Inserting parsed data into PostgreSQL for file: %s", file_name)
    db = SessionLocal()
    try:
        total_val = None
        if data.get("Total") not in [None, ""]:
            try:
                total_val = float(data["Total"])
            except Exception:
                total_val = None

        invoice = models.Invoice(
            file_name=file_name,
            vendor=data.get("Vendor"),
            client=data.get("Client"),
            date=data.get("Date"),
            invoice_number=data.get("Invoice Number"),
            total=total_val,
            date_process=datetime.utcnow()
        )
        db.add(invoice)
        db.commit()
        db.refresh(invoice)
        return invoice.as_dict()
    except Exception as e:
        logging.exception("Failed inserting into DB: %s", e)
        db.rollback()
        return None
    finally:
        db.close()


def process_file(file_path: str):
    logging.info("Processing file: %s", file_path)
    llm_input = prepare_invoice_text_for_llm(file_path)
    if not llm_input or not llm_input.strip():
        logging.error("No text to send to LLM for %s", file_path)
        return None
    try:
        parsed = query_llm(llm_input)
    except Exception as e:
        logging.exception("LLM parsing failed for %s: %s", file_path, e)
        return None
    try:
        row = insert_into_db(parsed, os.path.basename(file_path))
        return row
    except Exception as e:
        logging.exception("DB insert failed for %s: %s", file_path, e)
        return None


def main():
    if len(sys.argv) < 2:
        print("Usage: python invoice_extractor.py path/to/file_or_folder")
        return
    input_path = sys.argv[1]
    if os.path.isdir(input_path):
        logging.info("Input is a folder. Scanning for files.")
        pdf_files = [os.path.join(input_path, f) for f in os.listdir(input_path) if f.lower().endswith(('.pdf', '.jpg', '.jpeg', '.png'))]
        if not pdf_files:
            logging.error("No files found in folder.")
            return
        for pdf_file in pdf_files:
            process_file(pdf_file)
    elif os.path.isfile(input_path):
        process_file(input_path)


if __name__ == "__main__":
    main()
