from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from typing import List
import csv
import io

from app.api import get_db
from app.models.student import Student
from app.models.department import Department
from app.models.batch import Batch
from app.schemas.student import StudentCreate, Student as StudentSchema

router = APIRouter()

def get_or_create_department(db: Session, code: str, name: str | None = None) -> Department:
    dept = db.query(Department).filter(Department.code == code).first()
    if not dept:
        dept = Department(code=code, name=name or code)
        db.add(dept)
        db.commit()
        db.refresh(dept)
    return dept

def get_or_create_batch(db: Session, year: int) -> Batch:
    batch = db.query(Batch).filter(Batch.year == year).first()
    if not batch:
        batch = Batch(year=year, name=f"{year} Batch")
        db.add(batch)
        db.commit()
        db.refresh(batch)
    return batch

@router.post("/bulk", response_model=List[StudentSchema])
def create_students_bulk(students: List[StudentCreate], db: Session = Depends(get_db)):
    result = []
    for s in students:
        dept = None
        if s.department_code:
            dept = get_or_create_department(db, s.department_code, s.department_name)
        
        batch = None
        if s.batch_year:
            batch = get_or_create_batch(db, s.batch_year)
        
        student = Student(
            register_no=s.register_no,
            name=s.name,
            department_id=dept.id if dept else None,
            batch_id=batch.id if batch else None,
        )
        db.add(student)
        result.append(student)
    db.commit()
    for st in result:
        db.refresh(st)
    return result

@router.get("/", response_model=List[StudentSchema])
def list_students(
    department_code: str = None,
    batch_year: int = None,
    db: Session = Depends(get_db)
):
    """
    List students with optional filtering by department and/or batch.
    
    Query Parameters:
    - department_code: Filter by department (optional) - results ordered by batch
    - batch_year: Filter by batch year (optional) - results ordered by department
    - Both: Filter by both department and batch
    - None: List all students
    
    Examples:
    - GET /students/ - All students
    - GET /students/?department_code=CSE - CSE students ordered by batch
    - GET /students/?batch_year=2023 - 2023 batch students ordered by department
    - GET /students/?department_code=CSE&batch_year=2023 - CSE 2023 students
    """
    query = db.query(Student)
    
    # Apply filters
    if department_code:
        dept = db.query(Department).filter(Department.code == department_code).first()
        if dept:
            query = query.filter(Student.department_id == dept.id)
        else:
            return []  # Department not found
    
    if batch_year:
        batch = db.query(Batch).filter(Batch.year == batch_year).first()
        if batch:
            query = query.filter(Student.batch_id == batch.id)
        else:
            return []  # Batch not found
    
    # Ordering logic
    if department_code and not batch_year:
        # Department specified: order by batch year, then name
        query = query.join(Batch, Student.batch_id == Batch.id, isouter=True)\
                     .order_by(Batch.year.asc(), Student.name.asc())
    elif batch_year and not department_code:
        # Batch specified: order by department code, then name
        query = query.join(Department, Student.department_id == Department.id, isouter=True)\
                     .order_by(Department.code.asc(), Student.name.asc())
    elif department_code and batch_year:
        # Both specified: order by name
        query = query.order_by(Student.name.asc())
    else:
        # No filters: order by department, batch, name
        query = query.join(Department, Student.department_id == Department.id, isouter=True)\
                     .join(Batch, Student.batch_id == Batch.id, isouter=True)\
                     .order_by(Department.code.asc(), Batch.year.asc(), Student.name.asc())
    
    students = query.all()
    
    out = []
    for s in students:
        out.append(
            StudentSchema(
                id=s.id,
                register_no=s.register_no,
                name=s.name,
                department_code=s.department.code if s.department else None,
                department_name=s.department.name if s.department else None,
                batch_year=s.batch.year if s.batch else None,
            )
        )
    return out

@router.post("/upload-csv", response_model=List[StudentSchema])
async def upload_students_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """
    Upload a CSV file to bulk create students.
    Expected CSV columns: register_no, name, department_code (optional), department_name (optional), batch_year (optional)
    """
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="File must be a CSV")
    
    content = await file.read()
    decoded = content.decode('utf-8')
    csv_reader = csv.DictReader(io.StringIO(decoded))
    
    created_students = []
    try:
        for row in csv_reader:
            dept = None
            dept_code = row.get('department_code', '').strip()
            dept_name = row.get('department_name', '').strip()
            
            if dept_code:
                dept = get_or_create_department(db, dept_code, dept_name if dept_name else None)
            
            batch = None
            batch_year_str = row.get('batch_year', '').strip()
            if batch_year_str:
                batch = get_or_create_batch(db, int(batch_year_str))
            
            student = Student(
                register_no=row['register_no'],
                name=row['name'],
                department_id=dept.id if dept else None,
                batch_id=batch.id if batch else None,
            )
            db.add(student)
            created_students.append(student)
        
        db.commit()
        
        # Prepare response
        result = []
        for s in created_students:
            db.refresh(s)
            result.append(
                StudentSchema(
                    id=s.id,
                    register_no=s.register_no,
                    name=s.name,
                    department_code=s.department.code if s.department else None,
                    department_name=s.department.name if s.department else None,
                    batch_year=s.batch.year if s.batch else None,
                )
            )
        
        return result
    except KeyError as e:
        raise HTTPException(
            status_code=400, 
            detail=f"Missing required column: {str(e)}"
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
