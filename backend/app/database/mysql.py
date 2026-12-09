
import os
import mysql.connector
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[3]

load_dotenv(PROJECT_ROOT / ".env", override=True)


def get_db_connection():
    try:
        ca_path = Path(os.getenv("DB_SSL_CA", ""))

        if not ca_path.is_absolute():
            ca_path = PROJECT_ROOT / ca_path

        connection = mysql.connector.connect(
            host=os.getenv("DB_HOST"),
            port=int(os.getenv("DB_PORT", 4000)),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME"),
            ssl_ca=str(ca_path),
            ssl_verify_cert=True,
            ssl_verify_identity=True,
            use_pure=True,
            connection_timeout=15
        )

        return connection

    except mysql.connector.Error as error:
        print(f"MySQL connection error: {error}")
        return None
