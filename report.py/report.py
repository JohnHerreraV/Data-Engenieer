import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from sqlalchemy import create_engine, text
import os
from fastapi import FastAPI

# 1. Configuración de conexión
DB_PATH = os.path.join(os.getcwd(), "challenge.db")
database_url = f'sqlite:///{DB_PATH}'
engine = create_engine(database_url)

# 2. Ejecutar la consulta y cargar en un DataFrame
employees_hired_2021 = text("""
    SELECT 
        d.department, 
        j.job,
        SUM(CASE WHEN strftime('%m', e.datetime) BETWEEN '01' AND '03' THEN 1 ELSE 0 END) AS Q1,
        SUM(CASE WHEN strftime('%m', e.datetime) BETWEEN '04' AND '06' THEN 1 ELSE 0 END) AS Q2,
        SUM(CASE WHEN strftime('%m', e.datetime) BETWEEN '07' AND '09' THEN 1 ELSE 0 END) AS Q3,
        SUM(CASE WHEN strftime('%m', e.datetime) BETWEEN '10' AND '12' THEN 1 ELSE 0 END) AS Q4
    FROM employees e
    JOIN departments d ON e.department_id = d.id
    JOIN jobs j ON e.job_id = j.id
    WHERE strftime('%Y', e.datetime) = '2021'
    GROUP BY d.department, j.job
    ORDER BY d.department ASC, j.job ASC;
""")

with engine.connect() as connection:
    df = pd.read_sql_query(employees_hired_2021 , connection)

# DF original que ya viene con Q1, Q2, Q3, Q4
df_heatmap = df.set_index(['department', 'job'])

# Top 10 
df_heatmap['total'] = df_heatmap.sum(axis=1)
df_heatmap = df_heatmap.nlargest(10, 'total').drop(columns='total')

# 2. Configuración
plt.figure(figsize=(10, 8))
sns.set_theme(style="white")

# Crear el heatmap
ax = sns.heatmap(
    df_heatmap, 
    annot=True,         
    fmt="d",           
    cmap="Blues", 
    linewidths=.5,   
    cbar_kws={'label': 'Hired'}
)

# 3. Refinamiento de etiquetas
plt.title('Employees Hired per Quarter (2021)', fontsize=16, pad=20, fontweight='bold')
plt.xlabel('Quarter', fontsize=12)
plt.ylabel('Department / Job', fontsize=12)

# Limpiar bordes
plt.tight_layout()
plt.show()

# 2
consulta_superior_media = text("""
    WITH dept_counts AS (
        SELECT 
            d.id, 
            d.department, 
            COUNT(e.id) as hired
        FROM employees e
        JOIN departments d ON e.department_id = d.id
        WHERE strftime('%Y', e.datetime) = '2021'
        GROUP BY d.id, d.department
    ),
    promedio_global AS (
        SELECT AVG(hired) as mean_hired FROM dept_counts
    )
    SELECT id, department, hired
    FROM dept_counts
    WHERE hired > (SELECT mean_hired FROM promedio_global)
    ORDER BY hired DESC;
""")

with engine.connect() as connection:
    df_top_depts = pd.read_sql_query(consulta_superior_media, connection)

# 2. Visualización: Gráfico de Barras
plt.figure(figsize=(10, 6))
sns.set_theme(style="whitegrid")

# Crear el gráfico de barras
ax = sns.barplot(
    data=df_top_depts, 
    x='hired', 
    y='department', 
    palette='viridis'
)

# 3. Promedio para la línea de referencia (visual)
with engine.connect() as connection:
    media_total = connection.execute(text("""
        SELECT AVG(hired) FROM (
            SELECT COUNT(e.id) as hired 
            FROM employees e 
            WHERE strftime('%Y', e.datetime) = '2021' 
            GROUP BY department_id
        )
    """)).scalar()

# Añadir línea de la media para contexto
plt.axvline(media_total, color='red', linestyle='--', label=f'Mean ({media_total:.2f})')

# Títulos y etiquetas
plt.title('Departments with Hires Above 2021 Mean', fontsize=14, fontweight='bold', pad=15)
plt.xlabel('Employees Hired', fontsize=12)
plt.ylabel('Department', fontsize=12)
plt.legend()

# Añadir los números sobre las barras
for i in ax.containers:
    ax.bar_label(i, padding=5, fontweight='bold')

plt.tight_layout()
plt.show()
