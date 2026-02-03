"""Database connection"""
import mysql.connector
from contextlib import contextmanager
from mcp_server.config import Config
import sys


@contextmanager
def get_db_connection():
    """Get database connection with auto cleanup"""
    conn = None
    try:
        print(f"[DB] Connecting to {Config.MYSQL_HOST}:{Config.MYSQL_PORT}", file=sys.stderr)
        
        conn = mysql.connector.connect(
            host=Config.MYSQL_HOST,
            port=Config.MYSQL_PORT,
            database=Config.MYSQL_DATABASE,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
            autocommit=False
        )
        
        print("[DB] Connected successfully", file=sys.stderr)
        yield conn
        
    except Exception as e:
        print(f"[DB ERROR] Connection failed: {e}", file=sys.stderr)
        raise
        
    finally:
        if conn and conn.is_connected():
            conn.close()
            print("[DB] Connection closed", file=sys.stderr)