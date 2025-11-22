from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from typing import List
import csv
import io
from datetime import datetime

from app.api import get_db
from app.models.exam import Exam, SessionEnum
from app.models.department import Department
from app.models.exam_batch import ExamDepartmentBatch
from app.schemas.exam import ExamCreate, Exam as ExamSchema, DepartmentBatch

router = APIRouter()

@router.post("/", response_model=ExamSchema)
def create_exam(exam: ExamCreate, db: Session = Depends(get_db)):
    exam_db = Exam(
        subject_code=exam.subject_code,
        subject_name=exam.subject_name,
        exam_date=exam.exam_date,
        session=SessionEnum(exam.session),
    )
    
    db.add(exam_db)
    db.commit()
    db.refresh(exam_db)
    
    # Add department-batch associations
    if exam.department_batches:
        for dept_batch in exam.department_batches:
            exam_dept_batch = ExamDepartmentBatch(
                exam_id=exam_db.id,
                department_code=dept_batch.department_code,
                batch_year=dept_batch.batch_year
            )
            db.add(exam_dept_batch)
        db.commit()
    
    # Get department-batch combinations for response
    dept_batches = db.query(ExamDepartmentBatch).filter(
        ExamDepartmentBatch.exam_id == exam_db.id
    ).all()
    
    # Return with department-batch combinations
    return ExamSchema(
        id=exam_db.id,
        subject_code=exam_db.subject_code,
        subject_name=exam_db.subject_name,
        exam_date=exam_db.exam_date,
        session=exam_db.session.value,
        department_batches=[
            DepartmentBatch(
                department_code=db.department_code,
                batch_year=db.batch_year
            ) for db in dept_batches
        ]
    )

@router.get("/", response_model=List[ExamSchema])
def list_exams(db: Session = Depends(get_db)):
    exams = db.query(Exam).all()
    result = []
    for e in exams:
        # Get department-batch combinations for this exam
        dept_batches = db.query(ExamDepartmentBatch).filter(
            ExamDepartmentBatch.exam_id == e.id
        ).all()
        
        result.append(
            ExamSchema(
                id=e.id,
                subject_code=e.subject_code,
                subject_name=e.subject_name,
                exam_date=e.exam_date,
                session=e.session.value,
                department_batches=[
                    DepartmentBatch(
                        department_code=dbc.department_code,
                        batch_year=dbc.batch_year
                    ) for dbc in dept_batches
                ]
            )
        )
    return result

@router.post("/upload-csv", response_model=List[ExamSchema])
async def upload_exams_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """
    Upload a CSV file to bulk create exams.
    Expected CSV columns: subject_code, subject_name, exam_date (YYYY-MM-DD), session (FN/AN), 
                         department_batches (format: "CSE:2023,IT:2024,ECE:2023")
    """
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="File must be a CSV")
    
    content = await file.read()
    decoded = content.decode('utf-8')
    csv_reader = csv.DictReader(io.StringIO(decoded))
    
    created_exams = []
    try:
        for row in csv_reader:
            # Parse the date
            exam_date = datetime.strptime(row['exam_date'], '%Y-%m-%d').date()
            
            # Validate session
            session_value = row['session'].upper()
            if session_value not in ['FN', 'AN']:
                raise HTTPException(
                    status_code=400, 
                    detail=f"Invalid session '{session_value}'. Must be 'FN' or 'AN'"
                )
            
            exam_db = Exam(
                subject_code=row['subject_code'],
                subject_name=row['subject_name'],
                exam_date=exam_date,
                session=SessionEnum(session_value),
            )
            
            db.add(exam_db)
            db.flush()  # Get exam ID
            
            # Handle department-batch combinations (format: "CSE:2023,IT:2024,ECE:2023")
            dept_batches_str = row.get('department_batches', '').strip()
            if dept_batches_str:
                dept_batch_pairs = [pair.strip() for pair in dept_batches_str.split(',')]
                for pair in dept_batch_pairs:
                    if ':' in pair:
                        dept_code, batch_year = pair.split(':', 1)
                        dept_code = dept_code.strip()
                        batch_year = int(batch_year.strip())
                        
                        exam_dept_batch = ExamDepartmentBatch(
                            exam_id=exam_db.id,
                            department_code=dept_code,
                            batch_year=batch_year
                        )
                        db.add(exam_dept_batch)
            
            created_exams.append(exam_db)
        
        db.commit()
        for exam in created_exams:
            db.refresh(exam)
        
        # Build response with department-batch combinations
        result = []
        for e in created_exams:
            dept_batches = db.query(ExamDepartmentBatch).filter(
                ExamDepartmentBatch.exam_id == e.id
            ).all()
            
            result.append(
                ExamSchema(
                    id=e.id,
                    subject_code=e.subject_code,
                    subject_name=e.subject_name,
                    exam_date=e.exam_date,
                    session=e.session.value,
                    department_batches=[
                        DepartmentBatch(
                            department_code=dbc.department_code,
                            batch_year=dbc.batch_year
                        ) for dbc in dept_batches
                    ]
                )
            )
        
        return result
    except KeyError as e:
        raise HTTPException(
            status_code=400, 
            detail=f"Missing required column: {str(e)}"
        )
    except ValueError as e:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid data format: {str(e)}"
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
