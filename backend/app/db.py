"""Connexion à la base de données pour l'API FastAPI."""

import psycopg2
import psycopg2.extras
from ingestion.config import settings


def get_connection():
    conn = psycopg2.connect(settings.DATABASE_URL)
    return conn


def get_dict_cursor(conn):
    return conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)