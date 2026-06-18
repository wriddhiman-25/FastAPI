from fastapi import FastAPI,HTTPException
from pydantic import BaseModel
from sqlalchemy import create_engine,text

app=FastAPI()

engine=create_engine("sqlite:///students.db")

with engine.connect() as conn:
    conn.execute(text("""
        CREATE TABLE IF NOT EXISTS Students(
            Roll_No INTEGER PRIMARY KEY,
            Name TEXT,
            Course TEXT,
            Marks INTEGER,
            Semester INTEGER
        )
    """))
    conn.commit()

class Student(BaseModel):
    Roll_No:int
    Name:str
    Course:str
    Marks:int
    Semester:int

@app.get("/")
def root():
    return {"Message":"Welcome to Student Management API"}
@app.get("/students")
def all_students():
    with engine.connect() as conn:
        result=conn.execute(text(
            "SELECT * FROM Students"
        ))
        students=[dict(row._mapping) for row in result.fetchall()]
    return {"Students":students}
@app.get("/students/{Roll_No}")
def get_student(Roll_No:int):
    with engine.connect() as conn:
        result=conn.execute(
            text("SELECT * FROM Students WHERE Roll_No =:Roll_No"),
            {"Roll_No":Roll_No}
        )
        students=result.fetchone()
        if students is None:
            raise HTTPException(status_code=404,detail="User Not found")
        return {"Students":dict(students._mapping)}

@app.post("/students/")
def add_students(info:Student):
    with engine.connect() as conn:
        existing=conn.execute(
            text("SELECT * FROM Students WHERE Roll_No=:Roll_No"),
            {"Roll_No":info.Roll_No}
        ).fetchone()

        if existing:
            raise HTTPException(status_code=400,detail="Student Already Exists")
        
        conn.execute(text("""
            INSERT INTO Students(Roll_No,Name,Course,Marks,Semester)
            VALUES(:Roll_No,:Name,:Course,:Marks,:Semester) 
        """),
        {
            "Roll_No":info.Roll_No,
            "Name":info.Name,
            "Course":info.Course,
            "Marks":info.Marks,
            "Semester":info.Semester, 
        }
        )
        conn.commit()
    return {"Message":"Student Created Successfully",
            "Student":info}

@app.put("/students/{Roll_No}")
def update_student(Roll_No:int,info:Student):
    with engine.connect() as conn:
        result=conn.execute(text("SELECT * FROM Students WHERE Roll_NO=:Roll_No"),
                            {"Roll_No":Roll_No})
        existing_user=result.fetchone()
        if existing_user is None:
            raise HTTPException(status_code=404,detail="User Not Found")
        conn.execute(
            text("""
                    UPDATE Students SET
                    Name=:Name,
                    Course=:Course,
                    Marks=:Marks,
                    Semester=:Semester
                    WHERE Roll_No=:Roll_No
        """),
        {
            "Roll_No":info.Roll_No,
            "Name":info.Name,
            "Course":info.Course,
            "Marks":info.Marks,
            "Semester":info.Semester, 
        }
        )
        conn.commit()
    return{"Message":"Student Updated Successfully"}

@app.delete("/studnets/{Roll_No}")
def delete_student(Roll_No:int):
    with engine.connect() as conn:
        result=conn.execute(
            text("SELECT * FROM Students WHERE Roll_No=:Roll_No "),
            {"Roll_No":Roll_No}
        )
        existing_user=result.fetchone()
        if existing_user is None:
            raise HTTPException(status_code=404,detail="User Not Found")
        conn.execute(
            text("DELETE FROM Students WHERE Roll_No=:Roll_No"),
            {"Roll_No":Roll_No}
        )
        conn.commit()
    return{"Message":"Student Deleted Successfully"}


        

