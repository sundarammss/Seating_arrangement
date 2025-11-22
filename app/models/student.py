from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from app.core.db import Base

class Student(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    register_no = Column(String(50), unique=True, index=True)
    name = Column(String(255))

    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    department = relationship("Department")
    
    batch_id = Column(Integer, ForeignKey("batches.id"), nullable=True)
    batch = relationship("Batch")
