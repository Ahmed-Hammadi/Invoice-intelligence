# models.py
from sqlalchemy import Column, Integer, String, Float, DateTime, UniqueConstraint
from sqlalchemy.dialects.postgresql import insert
from database import Base, SessionLocal
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True, index=True)
    file_name = Column(String, nullable=False)
    vendor = Column(String, nullable=True)
    client = Column(String, nullable=True)
    date = Column(String, nullable=True)  # keep as TEXT (YYYY-MM-DD)
    invoice_number = Column(String, nullable=True)
    total = Column(Float, nullable=True)
    date_process = Column(DateTime, nullable=True, default=datetime.utcnow)

    def as_dict(self):
        return {
            "id": self.id,
            "file_name": self.file_name,
            "vendor": self.vendor,
            "client": self.client,
            "date": self.date,
            "invoice_number": self.invoice_number,
            "total": self.total,
            "date_process": self.date_process.isoformat() if self.date_process else None,
        }

# crud.py or helper functions
def add_or_update_invoice(db, invoice_data: dict):
    """
    Insert a new invoice or update if it already exists
    """
    stmt = insert(Invoice).values(**invoice_data)
    stmt = stmt.on_conflict_do_update(
        constraint="uq_invoice",
        set_={
            "file_name": stmt.excluded.file_name,
            "client": stmt.excluded.client,
            "total": stmt.excluded.total,
            "date_process": stmt.excluded.date_process,
        }
    )
    db.execute(stmt)
    db.commit()


# usage example
if __name__ == "__main__":
    db = SessionLocal()
    invoice = {
        "file_name": "Screenshot 2025-07-31 134453.png",
        "vendor": "Société BLAIECH DISTRIBUTION",
        "client": "Ahmed hamadi",
        "date": "2025-01-30",
        "invoice_number": "F-25-008",
        "total": 1244.966,
        "date_process": datetime.utcnow()
    }

    add_or_update_invoice(db, invoice)
    db.close()
