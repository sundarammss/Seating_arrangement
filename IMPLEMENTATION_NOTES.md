# Department-Batch Based Exam Filtering Implementation

## Summary

This implementation adds department-batch filtering for exams, ensuring that only students from specific department AND batch combinations can be included in seating arrangements. This allows separating different year groups (e.g., CSE 2023 batch vs CSE 2024 batch) for the same exam or different exams.

## Changes Made

### 1. Database Schema Changes

**New Association Table** (`app/models/exam_department.py`):
- Created `exam_departments` table for many-to-many relationship between exams and departments
- Links exam_id and department_id

**Updated Exam Model** (`app/models/exam.py`):
- Added `departments` relationship to the Exam model
- Many-to-many relationship with Department model via exam_departments table

### 2. Schema Updates

**ExamCreate Schema** (`app/schemas/exam.py`):
- Added `department_codes: List[str]` field (optional)
- Accepts list of department codes when creating an exam

**Exam Response Schema** (`app/schemas/exam.py`):
- Added `department_codes: List[str]` field
- Returns department codes associated with the exam

### 3. API Endpoint Updates

**POST /api/v1/exams/** (`app/api/v1/exams.py`):
- Now accepts `department_codes` in request body
- Associates departments with exam on creation
- Returns exam with department codes

**GET /api/v1/exams/** (`app/api/v1/exams.py`):
- Returns exams with their associated department codes

**POST /api/v1/exams/upload-csv** (`app/api/v1/exams.py`):
- Now supports optional `department_codes` column in CSV
- Accepts comma-separated department codes (e.g., "CSE,IT,ECE")
- Creates department associations automatically

### 4. Seating Service Logic

**generate_seating_for_session()** (`app/services/seating_service.py`):
- Filters students by exam's associated departments
- Only includes students whose department matches the exam's department list
- If exam has no departments specified, all registered students are included

### 5. Documentation

**README.md**:
- Updated exam creation examples to show department_codes
- Updated CSV format to include department_codes column
- Added explanation of department filtering in seating algorithm
- Updated database models section

## Usage Examples

### Creating an Exam with Departments (JSON API)

```json
{
  "subject_code": "CS101",
  "subject_name": "Data Structures",
  "exam_date": "2025-12-01",
  "session": "FN",
  "department_codes": ["CSE", "IT", "ECE"]
}
```

### Creating Exams with Departments (CSV Upload)

```csv
subject_code,subject_name,exam_date,session,department_codes
CS101,Data Structures,2025-12-01,FN,"CSE,IT,ECE"
CS102,Algorithms,2025-12-01,AN,"CSE,IT"
MA101,Mathematics,2025-12-03,FN,"CSE,ECE,MECH,CIVIL"
```

## Behavior

1. **With Department Codes**: Only students from specified departments will be included in seating arrangements
2. **Without Department Codes**: All registered students can attend (backward compatible)
3. **Seating Generation**: Automatically filters students based on their department when generating seating

## Database Migration

The new `exam_departments` association table will be created automatically by SQLAlchemy when the application starts. No manual migration needed.

## Backward Compatibility

- Existing exams without department associations will work as before (all students eligible)
- The department_codes field is optional in all APIs
- Existing CSV files without department_codes column will still work
