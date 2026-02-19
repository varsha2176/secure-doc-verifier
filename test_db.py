from sqlalchemy import create_engine

DATABASE_URL = "postgresql://postgres:%40aaruna2176fri@localhost:5432/doc_verification"

engine = create_engine(DATABASE_URL)

try:
    connection = engine.connect()
    print("Connected successfully!")
    connection.close()
except Exception as e:
    print("Connection failed:", e)
