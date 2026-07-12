import pg8000

try:
    conn = pg8000.connect(
        host="127.0.0.1",
        port=5432,
        database="mathbot",
        user="postgres",
        password="motdepasse123",
    )
    print("CONNEXION OK")
    conn.close()
except Exception as e:
    import traceback
    traceback.print_exc()