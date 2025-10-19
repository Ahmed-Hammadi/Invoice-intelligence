from sqlalchemy import create_engine
from models import Base  # where Invoice class is defined

engine = create_engine('postgresql+psycopg2://postgres:password@localhost:5432/invoices_db')
Base.metadata.create_all(engine)