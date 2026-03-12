Data Engineering Challenge #1 - PoC 🚀
Este proyecto es una Prueba de Concepto (PoC) para una migración de datos masiva hacia un nuevo sistema de base de datos SQL. Incluye procesos de ETL, una API REST para ingesta de datos, y un sistema de Backup/Restore en formato AVRO.

🛠️ Stack Tecnológico
---
Lenguaje: Python 3.9+

Framework Web: FastAPI

ORM: SQLAlchemy (SQLite como base de datos)

Procesamiento de Datos: Pandas

Formato de Serialización: Apache AVRO (fastavro)

📋 Requerimientos del Challenge
---
Migración de Datos Históricos: Carga masiva desde CSV a SQL con validación de reglas de negocio (sin nulos, sin duplicados, integridad referencial).

API REST para Nuevos Datos:

Soporte para transacciones en lote (1 a 1000 filas).

Validación estricta mediante diccionarios de datos (Pydantic).

Log de errores para transacciones fallidas.

Backup Feature: Exportación de tablas a formato binario AVRO.

Restore Feature: Recuperación de tablas desde archivos AVRO.

🚀 Instalación y Uso
---
1. Clonar el repositorio

git clone https://github.com/JohnHerreraV/GLOBANT.git

2. Instalar dependencias
pip install -r requirements.txt

3. Ejecutar el ETL Inicial (Carga de Históricos)
Este script procesará los CSV locales, generará logs en /logs y creará la base de datos challenge.db.
python main.py

4. Levantar el Servicio API
uvicorn main:app --reload

La documentación interactiva estará disponible en: http://127.0.0.1:8000/doc

🛡️ Reglas de Datos (Data Quality)

-Integridad: No se permiten campos nulos en ninguna tabla.

-Unicidad: Los IDs de cada tabla deben ser únicos.

-Referencia: No se puede insertar un empleado si su department_id o job_id no existen en las tablas maestras.

-Logs: Cualquier fila que falle estas reglas se guarda en logs/api_errors.log o logs/rejected_data.csv.

📂 Estructura del Proyecto
---

├── csv/                  # Archivos fuente originales

├── logs/                 # Logs de errores de ETL y API

├── backups/              # Archivos .avro generados

├── main.py               # Código principal (ETL + API + Backup)

├── requirements.txt      # Librerías necesarias

└── README.md           # Esta documentación
