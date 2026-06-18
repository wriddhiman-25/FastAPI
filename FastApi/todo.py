from fastapi import FastAPI,HTTPException
from pydantic import BaseModel
from sqlalchemy import create_engine,text
app=FastAPI()
engine=create_engine("sqlite:///tasks.db")

class Task(BaseModel):
    task_no:int
    task_name:str
    task_status:bool


with engine.connect() as conn:
    conn.execute(text("""
         CREATE TABLE IF NOT EXISTS tasks(
                task_no INTEGER PRIMARY KEY,
                task_name TEXT,
                task_status BOOLEAN
                )
            """))
    conn.commit()

@app.get("/")
def root():
    return {"Message":"Welcome to your ToDO Application"}

@app.get("/tasks")
def get_tasks():
    with engine.connect() as conn:
        result=conn.execute(text("SELECT * FROM tasks"))
        tasks=[dict(row._mapping) for row in result.fetchall()]
    return{"Tasks":tasks}
@app.get("/tasks/{task_no}")
def get_task(task_no:int):
    with engine.connect() as conn:
        result=conn.execute(
            text("SELECT * FROM tasks WHERE task_no=:task_no"),
                {"task_no":task_no}
        )
        tasks=result.fetchone()
        if tasks is None:
            raise HTTPException(status_code=404,detail="User Not found")
        return {"Tasks":dict(tasks._mapping)}

@app.post("/tasks/")
def create_task(todo:Task):
    with engine.connect() as conn:
        existing=conn.execute(
            text("SELECT * FROM tasks WHERE task_no=:task_no"),
            {"task_no":todo.task_no}
        ).fetchone()

        if existing:
            raise HTTPException(status_code=400,detail="Task Already Exists")
        conn.execute(text("""
                INSERT INTO tasks(task_no,task_name,task_status) 
                VALUES(:task_no,:task_name,:task_status)
            """),
    {
        "task_no":todo.task_no,
        "task_name":todo.task_name,
        "task_status":todo.task_status
    }
    )
        conn.commit()
    return {"Message":"task created Successfully",
            "task":todo}

  
        


    
