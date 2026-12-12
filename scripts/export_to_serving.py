import duckdb
import pandas as pd
import os
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()

print("Connexion à DuckDB...")
duck = duckdb.connect('data/warehouse.duckdb', read_only=True)

# Création de l'URL de connexion SQLAlchemy pour PostgreSQL
db_url = f"postgresql+psycopg://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}@localhost:{os.getenv('POSTGRES_PORT')}/{os.getenv('POSTGRES_DB')}"
engine = create_engine(db_url)

# Création du schéma analytics
with engine.begin() as conn:
    conn.execute(text("CREATE SCHEMA IF NOT EXISTS analytics;"))

tables = [
    "dim_customer", "dim_seller", "dim_product", 
    "dim_date", "fact_order_items", "mart_dashboard_sales"
]

for table in tables:
    print(f"Export de {table}...")
    
    # 1. Lire depuis DuckDB dans un DataFrame Pandas
    df = duck.execute(f"SELECT * FROM {table}").df()
    
    # 2. Envoyer le DataFrame vers PostgreSQL (Pandas crée la table tout seul)
    df.to_sql(
        name=table, 
        con=engine, 
        schema='analytics', 
        if_exists='replace', 
        index=False
    )
    print(f"   -> {table} exporté avec succès !")

print("\nToutes les tables ont été exportées vers PostgreSQL (schéma: analytics) !")
duck.close()