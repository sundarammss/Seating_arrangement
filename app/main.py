from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.db import Base, engine
from app.models import department, batch, room, student, exam, registration, seating, exam_department, exam_batch
from app.api.v1 import rooms, students, exams, seating as seating_api

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Exam Seating Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # set to your Flutter web origin in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(rooms.router, prefix="/api/v1/rooms", tags=["rooms"])
app.include_router(students.router, prefix="/api/v1/students", tags=["students"])
app.include_router(exams.router, prefix="/api/v1/exams", tags=["exams"])
app.include_router(seating_api.router, prefix="/api/v1/seating", tags=["seating"])

@app.get("/health")
def health():
    return {"status": "ok"}
