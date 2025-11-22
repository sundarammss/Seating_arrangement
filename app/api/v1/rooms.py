from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from typing import List
import csv
import io

from app.api import get_db
from app.models.room import Room
from app.schemas.room import RoomCreate, Room as RoomSchema

router = APIRouter()

@router.post("/bulk", response_model=List[RoomSchema])
def create_rooms_bulk(rooms: List[RoomCreate], db: Session = Depends(get_db)):
    db_rooms = []
    for r in rooms:
        room = Room(code=r.code, capacity=r.capacity, rows=r.rows, columns=r.columns)
        db.add(room)
        db_rooms.append(room)
    db.commit()
    for r in db_rooms:
        db.refresh(r)
    return db_rooms

@router.get("/", response_model=List[RoomSchema])
def list_rooms(db: Session = Depends(get_db)):
    return db.query(Room).all()

@router.post("/upload-csv", response_model=List[RoomSchema])
async def upload_rooms_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """
    Upload a CSV file to bulk create rooms.
    Expected CSV columns: code, capacity, rows (optional), columns (optional)
    """
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="File must be a CSV")
    
    content = await file.read()
    decoded = content.decode('utf-8')
    csv_reader = csv.DictReader(io.StringIO(decoded))
    
    created_rooms = []
    try:
        for row in csv_reader:
            room = Room(
                code=row['code'],
                capacity=int(row['capacity']),
                rows=int(row['rows']) if row.get('rows') and row['rows'].strip() else None,
                columns=int(row['columns']) if row.get('columns') and row['columns'].strip() else None
            )
            db.add(room)
            created_rooms.append(room)
        
        db.commit()
        for room in created_rooms:
            db.refresh(room)
        
        return created_rooms
    except KeyError as e:
        raise HTTPException(
            status_code=400, 
            detail=f"Missing required column: {str(e)}"
        )
    except ValueError as e:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid data format: {str(e)}. Capacity must be an integer."
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
