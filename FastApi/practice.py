from fastapi import FastAPI,HTTPException
from pydantic import BaseModel
from sqlalchemy import create_engine,text
app=FastAPI()

engine=create_engine("sqlite:///employees.db")

with engine.connect() as conn:
    conn.execute(text("""
        CREATE TABLE IF NOT EXISTS employees(
            id TEXT PRIMARY KEY,
            name TEXT,
            company TEXT,
            role TEXT  
        )
    """))
    conn.commit()

class User(BaseModel):
    Name:str
    Company:str
    Role:str


#GET 
@app.get("/")
def root():
    return {"Message":"Welcome to CRUD operation"}

# GET All Users
@app.get("/employees")
def all_users():
    with engine.connect() as conn:
        result=conn.execute(
            text("SELECT * FROM employees")
        )
        employees = [dict(row._mapping) for row in result.fetchall()]
    return {"employees":employees}
print("All users are fetched")

#GET Single User
@app.get("/employees/{id}")
def get_user(id:str):
    with engine.connect() as conn:
        result=conn.execute(
            text("SELECT * FROM employees WHERE id=:id"),
            {"id":id}
        )
        employee=result.fetchone()
    if employee is None:
        raise HTTPException(status_code=404,detail="User Not Found")
    return {"Employee":dict(employee._mapping)}


#POST
@app.post("/employees/")
def create_user(info:User):
    with engine.connect() as conn:
        result=conn.execute(
            text("SELECT COUNT(*) FROM employees")
        )
        count=result.scalar()
        new_id=f"u{count+1}"

        conn.execute(
            text(
                """INSERT INTO employees(id,name,company,role)
                   VALUES(:id,:name,:company,:role)"""
            ),
            {
                "id":new_id,
                "name":info.Name,
                "company":info.Company,
                "role":info.Role
            }
        )
        conn.commit()
    return {"Message":"User Created Successfully",
            "id":new_id
    }

#PUT
@app.put("/employees/{id}")
def update_users(id:str,info:User):
    with engine.connect() as conn:
        result=conn.execute(
            text("SELECT * FROM employees WHERE id=:id"),
            {"id":id}
        )
        existing_user=result.fetchone()
        if existing_user is None:
            raise HTTPException(status_code=404,detail="User not found")
        conn.execute(
            text("""UPDATE employees
                    SET name=:name,
                    company=:company,
                    role=:role
                WHERE id=:id 
                 """),
                 {
                     "id":id,
                     "name":info.Name,
                     "company":info.Company,
                     "role":info.Role
                 }
        )
        conn.commit()
    return {"Message":"User Updated Successfully","id":id}

#delete
@app.delete("/employees/{id}")
def delete_user(id: str):

    with engine.connect() as conn:

        # Check if user exists
        result = conn.execute(
            text("SELECT * FROM employees WHERE id = :id"),
            {"id": id}
        )

        user = result.fetchone()

        if user is None:
            raise HTTPException(status_code=404, detail="User not found")

        # Delete user
        conn.execute(
            text("DELETE FROM employees WHERE id = :id"),
            {"id": id}
        )

        conn.commit()

    return {"message": "User deleted successfully"}


