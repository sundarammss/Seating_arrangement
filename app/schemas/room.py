from pydantic import BaseModel
from typing import Optional

class RoomBase(BaseModel):
    code: str
    capacity: int
    rows: Optional[int] = None
    columns: Optional[int] = None

class RoomCreate(RoomBase):
    pass

class Room(RoomBase):
    id: int

    class Config:
        from_attributes = True
