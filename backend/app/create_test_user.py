"""
Crée un utilisateur de test pour pouvoir essayer le chat avant que l'authentification soit prête.

Usage:
    python -m app.create_test_user
"""

from app.db import get_connection, get_dict_cursor

TEST_EMAIL = "test@example.com"


def create_test_user():
    conn = get_connection()
    cur = get_dict_cursor(conn)
    try:
        cur.execute("SELECT id FROM users WHERE email = %s", (TEST_EMAIL,))
        row = cur.fetchone()
        if row:
            print(f"Utilisateur de test déjà existant, id = {row['id']}")
            return row["id"]

        cur.execute(
            """INSERT INTO users (email, password_hash, full_name, role, school_level)
               VALUES (%s, 'temporaire', 'Élève Test', 'student', '1ere')
               RETURNING id""",
            (TEST_EMAIL,),
        )
        user_id = cur.fetchone()["id"]
        conn.commit()
        print(f"Utilisateur de test créé, id = {user_id}")
        return user_id
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    create_test_user()