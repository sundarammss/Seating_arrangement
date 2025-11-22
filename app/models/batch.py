from sqlalchemy import Column, Integer, String
from app.core.db import Base

class Batch(Base):
    __tablename__ = "batches"

    id = Column(Integer, primary_key=True, index=True)
    year = Column(Integer, unique=True, index=True)  # e.g., 2023, 2024
    name = Column(String(50))  # e.g., "2023 Batch", "Batch of 2023"
