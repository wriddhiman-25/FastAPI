from fastapi import FastAPI,HTTPException,Depends
from sqlalchemy import create_engine,text
from pydantic import BaseModel
from jose import JWTError,jwt
from passlib.context import CryptContext
from datetime import timedelta,timezone,datetime
from fastapi.security import OAuth2PasswordBearer,OAuth2PasswordRequestForm

app=FastAPI()

SECRET_KEY="mysecretkey"
ALGORITHM="HS256"
ACCESS_TOKEN_EXPIRES_MINUTES=30

pwd_context=CryptContext(schemes=["bcrypt"],deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

def hash_password(password:str)->str:
    return pwd_context.hash(password)
def verify_password(plain:str, hashed:str)->bool:
    return pwd_context.verify(plain, hashed)

def create_access_token(data:dict):
    to_encode=data.copy()
    exipre=datetime.now(timezone.utc)+timedelta(minutes=ACCESS_TOKEN_EXPIRES_MINUTES)
    to_encode.update({"exp":exipre})

    encoded_jwt=jwt.encode(to_encode,SECRET_KEY,algorithm=ALGORITHM)
    return encoded_jwt

def decode_token(token:str)->str:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            return None
        return email
    except JWTError:
        return None

def get_current_user(token: str = Depends(oauth2_scheme)):
    email = decode_token(token)
    if email is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"}
        )
    return email
    
engine=create_engine("sqlite:///employees.db")
with engine.connect() as conn:
    conn.execute(text("""
        CREATE TABLE IF NOT EXISTS employees(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT,
            company TEXT,
            role TEXT      
        )
    """))
    conn.execute(text("""
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT,
            password TEXT    
        )
    """))
    conn.commit()

class RegisterUser(BaseModel):
    email:str
    password:str
class LoginUser(BaseModel):
    email:str
    password:str
class TokenResponse(BaseModel):
    access_token:str
    token_type:str="bearer"
class Employee(BaseModel):
    full_name:str
    company:str
    role:str

@app.post("/signup",response_model=TokenResponse)
def create_user(info:RegisterUser):
    with engine.connect() as conn:
        existing=conn.execute(
            text("SELECT * FROM users WHERE email=:email"),
            {"email":info.email}
        ).fetchone()

        if existing:
            raise HTTPException(status_code=400,detail="Email already registered")
        hashed=hash_password(info.password)
        conn.execute(
            text("INSERT INTO users(email, password) VALUES(:email, :password)"),
            {"email": info.email, "password": hashed}
        )
        conn.commit()
    
    token = create_access_token({"sub": info.email})
    return {"access_token": token, "token_type": "bearer"}

@app.post("/login", response_model=TokenResponse)
def login(form_data:OAuth2PasswordRequestForm=Depends()):
    with engine.connect() as conn:
        user = conn.execute(
            text("SELECT * FROM users WHERE email=:email"),
            {"email": form_data.username}
        ).fetchone()

    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not verify_password(form_data.password, user.password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_access_token({"sub": form_data.username})
    return {"access_token": token, "token_type": "bearer"}

@app.get("/employees")
def get_all_employees(current_user: str = Depends(get_current_user)):
    with engine.connect() as conn:
        result = conn.execute(text("SELECT * FROM employees"))
        employees = [dict(row._mapping) for row in result.fetchall()]
    return {"employees": employees, "requested_by": current_user}


@app.get("/emplpoyees/{id}")
def get_employee(id:int, current_user:str= Depends(get_current_user)):
    with engine.connect() as conn:
        result=conn.execute(
            text("SELECT * FROM employees WHERE id=:id"),
            {"id":id}
        ).fetchone()
    if result is None:
        raise HTTPException(status_code=404,detail="Employee not found")
    return {"employee":dict(result._mapping)}

@app.post("/employees")
def create_employee(info: Employee, current_user: str = Depends(get_current_user)):
    with engine.connect() as conn:
        conn.execute(
            text("INSERT INTO employees(full_name, company, role) VALUES(:full_name, :company, :role)"),
            {"full_name": info.full_name, "company": info.company, "role": info.role}
        )
        conn.commit()
    return {"message": "Employee created", "created_by": current_user}

@app.delete("/employees/{id}")
def delete_employee(id: int, current_user: str = Depends(get_current_user)):
    with engine.connect() as conn:
        existing = conn.execute(
            text("SELECT * FROM employees WHERE id=:id"),
            {"id": id}
        ).fetchone()

        if existing is None:
            raise HTTPException(status_code=404, detail="Employee not found")

        conn.execute(
            text("DELETE FROM employees WHERE id=:id"),
            {"id": id}
        )
        conn.commit()
    return {"message": "Employee deleted", "id": id}