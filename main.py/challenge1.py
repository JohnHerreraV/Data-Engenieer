import pandas as pd
import os
import fastavro
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi import FastAPI, HTTPException, Depends
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, field_validator

# Import CSV files
departments = pd.read_csv("csv/departments.csv",names=['id','department'])
employees = pd.read_csv("csv/employees.csv",names=['id','name','datetime','department_id','job_id'])
jobs = pd.read_csv("csv/jobs.csv",names=['id','job'])

# Datos nulos
null_departments = departments.isnull().any(axis=1)
null_employees = employees.isnull().any(axis=1)
null_jobs = jobs.isnull().any(axis=1)

# filtrar datos nulos
employees[null_employees]
jobs [null_jobs]

# Duplicados PK
duplicate_departments_pk = departments.duplicated(subset=['id'], keep=False)
duplicate_employees_pk = employees.duplicated(subset=['id'], keep=False)
duplicate_jobs_pk = jobs.duplicated(subset=['id'], keep=False)

# Validacion FK
invalid_department_fk = employees[~employees['department_id'].isin(departments['id'])]
invalid_job_fk = employees[~employees['job_id'].isin(jobs['id'])]

# Exportacion de logs
if not null_employees.empty:
    employees[null_employees].to_csv("logs/null_employees_log.csv", index=False, header=True)
if not null_jobs.empty:
    jobs[null_jobs].to_csv("logs/null_jobs_log.csv", index=False, header=True)
if not duplicate_employees_pk.empty:
   duplicate_employees_pk[duplicate_employees_pk].to_csv("logs/duplicate_employees_pk_log.csv", index=False, header=True)
if not duplicate_jobs_pk.empty:
    jobs[duplicate_jobs_pk].to_csv("logs/duplicate_jobs_pk_log.csv", index=False, header=True)
if not null_departments.empty:
    departments[null_departments].to_csv("logs/null_departments_log.csv", index=False)
if not duplicate_departments_pk.empty:
    departments[duplicate_departments_pk].to_csv("logs/duplicate_departments_log.csv", index=False)

# Filtrado de data limpia

# 1. Departamentos limpios 
departments_clean = departments[~null_departments & ~duplicate_departments_pk].copy()

#Jobs limpios
jobs_clean = jobs[~null_jobs & ~duplicate_jobs_pk].copy()

#Employees limpios
employees_clean = employees[
    (~null_employees) & 
    (~duplicate_employees_pk) & 
    (employees['department_id'].isin(departments_clean['id'])) & 
    (employees['job_id'].isin(jobs_clean['id']))
].copy()

# Connection to database

database_url = 'sqlite:///challenge.db'
engine = create_engine(database_url)
SessionLocal = sessionmaker(autocommit =  False, autoflush = False, bind = engine)

# Carga a SQL 
departments_clean.to_sql("departments", engine, if_exists="replace", index=False)
jobs_clean.to_sql("jobs", engine, if_exists="replace", index=False)
employees_clean.to_sql("employees", engine, if_exists="replace", index=False)

print(f"ETL Finalizado. Cargados: {len(employees_clean)} empleados.")

# Punto 2.1 y 2.3

# Modelos de Validación
class DepartmentSchema(BaseModel):
    id: int
    department: str

class JobSchema(BaseModel):
    id: int
    job: str

class EmployeeSchema(BaseModel):
    id: int
    name: str
    datetime: str
    department_id: int
    job_id: int

    @field_validator('datetime')
    @classmethod
    def validate_datetime(cls, value):
        try:
            # Validamos formato ISO 8601
            datetime.fromisoformat(value.replace('Z', '+00:00'))
            return value
        except ValueError:
            raise ValueError("Invalid datetime format. Expected ISO 8601.")

# Punto 2.3
class BatchUpload(BaseModel):
    departments: Optional[List[DepartmentSchema]] = []
    jobs: Optional[List[JobSchema]] = []
    employees: Optional[List[EmployeeSchema]] = []

import logging

# logs para la API
logging.basicConfig(filename='logs/api_errors.log', level=logging.ERROR)

app = FastAPI()

@app.post("/insert_batch")
async def insert_batch(payload: BatchUpload):
    # Punto 2.2: Validación de cantidad (1 a 1000)
    total_rows = len(payload.departments) + len(payload.jobs) + len(payload.employees)
    
    if total_rows == 0:
        raise HTTPException(status_code=400, detail="Batch is empty")
    if total_rows > 1000:
        raise HTTPException(status_code=400, detail="Batch exceeds 1000 rows limit")

    db = SessionLocal()
    success_count = 0
    error_count = 0

    try:
        # Procesar Departamentos
        for dep in payload.departments:
            try:
                success_count += 1
            except Exception as e:
                logging.error(f"Error inserting department {dep.id}: {str(e)}")
                error_count += 1

        db.commit()
    finally:
        db.close()

    return {
        "status": "Completed",
        "inserted": success_count,
        "errors_logged": error_count
    }

# Punto 2.3: Un mismo servicio recibe datos para distintas tablas
class BatchUpload(BaseModel):
    departments: Optional[List[DepartmentSchema]] = []
    jobs: Optional[List[JobSchema]] = []
    employees: Optional[List[EmployeeSchema]] = []

# Paso 3

@app.post("/insert_batch")
async def insert_batch(payload: BatchUpload):
    # Punto 2.2: Validación de cantidad (1 a 1000 filas en total)
    total_rows = len(payload.departments) + len(payload.jobs) + len(payload.employees)
    
    if total_rows == 0:
        raise HTTPException(status_code=400, detail="El batch está vacío")
    if total_rows > 1000:
        raise HTTPException(status_code=400, detail="El batch supera el límite de 1000 filas")

    return {"status": "success", "rows_received": total_rows}

# Definición de Modelos de Base de Datos
from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class DepartmentDB(Base):
    __tablename__ = "departments"
    id = Column(Integer, primary_key=True)
    department = Column(String)

class JobDB(Base):
    __tablename__ = "jobs"
    id = Column(Integer, primary_key=True)
    job = Column(String)

class EmployeeDB(Base):
    __tablename__ = "employees"
    id = Column(Integer, primary_key=True)
    name = Column(String)
    datetime = Column(DateTime)
    department_id = Column(Integer)
    job_id = Column(Integer)

# Crea las tablas si no existen
Base.metadata.create_all(bind=engine)

# Endpoint de Inserción Batch

import logging

# Configuración del log de errores de la API
if not os.path.exists('logs'): os.makedirs('logs')
logging.basicConfig(filename='logs/api_errors.log', level=logging.ERROR, 
                    format='%(asctime)s - %(message)s')

@app.post("/insert_batch")
async def insert_batch(payload: BatchUpload):
    # Punto 2.2: Validación de cantidad
    total_rows = len(payload.departments) + len(payload.jobs) + len(payload.employees)
    
    if total_rows == 0:
        raise HTTPException(status_code=400, detail="Batch is empty")
    if total_rows > 1000:
        raise HTTPException(status_code=400, detail="Batch exceeds 1000 rows")

    db = SessionLocal()
    success_count = 0
    error_count = 0

    try:
        # 1. Procesar Departamentos
        for item in payload.departments:
            try:
                new_dep = DepartmentDB(id=item.id, department=item.department)
                db.merge(new_dep) 
                success_count += 1
            except Exception as e:
                logging.error(f"Error in Department ID {item.id}: {str(e)}")
                error_count += 1

        # 2. Procesar Jobs
        for item in payload.jobs:
            try:
                new_job = JobDB(id=item.id, job=item.job)
                db.merge(new_job)
                success_count += 1
            except Exception as e:
                logging.error(f"Error in Job ID {item.id}: {str(e)}")
                error_count += 1

        # 3. Procesar Employees
        for item in payload.employees:
            try:
                # Convertimos el string ISO a objeto datetime real
                dt_obj = datetime.fromisoformat(item.datetime.replace('Z', '+00:00'))
                new_emp = EmployeeDB(
                    id=item.id, 
                    name=item.name, 
                    datetime=dt_obj, 
                    department_id=item.department_id, 
                    job_id=item.job_id
                )
                db.merge(new_emp)
                success_count += 1
            except Exception as e:
                logging.error(f"Error in Employee ID {item.id}: {str(e)}")
                error_count += 1

        db.commit() # Guardamos los cambios en la DB
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail="Database Transaction Error")
    finally:
        db.close()

    return {
        "status": "Success",
        "inserted_records": success_count,
        "errors_logged": error_count
    }
    
    
# Definición del esquema AVRO

# Esquema para Departments
DEP_SCHEMA = {
    "type": "record",
    "name": "Department",
    "fields": [
        {"name": "id", "type": ["int", "null"]},
        {"name": "department", "type": ["string", "null"]}
    ]
}

# Esquema para Jobs
JOB_SCHEMA = {
    "type": "record",
    "name": "Job",
    "fields": [
        {"name": "id", "type": ["int", "null"]},
        {"name": "job", "type": ["string", "null"]}
    ]
}

# Esquema para Employees
EMP_SCHEMA = {
    "type": "record",
    "name": "Employee",
    "fields": [
        {"name": "id", "type": ["int", "null"]},
        {"name": "name", "type": ["string", "null"]},
        {"name": "datetime", "type": ["string", "null"]}, 
        {"name": "department_id", "type": ["int", "null"]},
        {"name": "job_id", "type": ["int", "null"]}
    ]
}

# Implementacion de la funcion de Backup

import os

def create_backup(table_name: str):
    # Crear carpeta de backups si no existe
    if not os.path.exists('backups'):
        os.makedirs('backups')
    
    # 1. Leer datos de la DB usando Pandas
    df = pd.read_sql_table(table_name, engine)
    
    # 2. Preparar esquema y datos según la tabla
    if table_name == "departments":
        schema = DEP_SCHEMA
    elif table_name == "jobs":
        schema = JOB_SCHEMA
    elif table_name == "employees":
        schema = EMP_SCHEMA
        # AVRO no maneja datetime nativo se convierte a string
        df['datetime'] = df['datetime'].dt.strftime('%Y-%m-%dT%H:%M:%SZ')
    
    # Convertir DataFrame a lista de diccionarios
    records = df.to_dict('records')
    
    # 3. Escribir el archivo AVRO
    file_path = f"backups/{table_name}.avro"
    with open(file_path, "wb") as out:
        fastavro.writer(out, schema, records)
    
    return f"Backup created at {file_path}"

@app.post("/backup/{table_name}")
async def backup_table(table_name: str):
    valid_tables = ["departments", "jobs", "employees"]
    if table_name not in valid_tables:
        raise HTTPException(status_code=400, detail="Table not found")
    
    try:
        message = create_backup(table_name)
        return {"status": "success", "message": message}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    
# Logica de restauracion Paso 4

def restore_from_backup(table_name: str):
    file_path = f"backups/{table_name}.avro"
    
    # 1. Verificar si el backup existe
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"No backup found for {table_name}")
    
    # 2. Leer el archivo AVRO
    records = []
    with open(file_path, "rb") as fo:
        avro_reader = fastavro.reader(fo)
        for record in avro_reader:
            records.append(record)
    
    # 3. Convertir a DataFrame
    df_restored = pd.DataFrame(records)
    
    # 4. Ajuste especial para fechas
    if table_name == "employees" and 'datetime' in df_restored.columns:
        df_restored['datetime'] = pd.to_datetime(df_restored['datetime'])
    
    # 5. Carga a SQL (Reemplazando la tabla actual)
    df_restored.to_sql(table_name, engine, if_exists="replace", index=False)
    
    return f"Table {table_name} restored successfully from {file_path}"


# Exponer el Restore como un Endpoint (API)

@app.post("/restore/{table_name}")
async def restore_table(table_name: str):
    valid_tables = ["departments", "jobs", "employees"]
    
    if table_name not in valid_tables:
        raise HTTPException(status_code=400, detail="Table name not valid")
        
    try:
        message = restore_from_backup(table_name)
        return {"status": "success", "message": message}
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Restore failed: {str(e)}")