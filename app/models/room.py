from sqlalchemy import Column, Integer, String
from app.core.db import Base

class Room(Base):
    __tablename__ = "rooms"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, index=True)
    capacity = Column(Integer)
    rows = Column(Integer, nullable=True)
    columns = Column(Integer, nullable=True)
