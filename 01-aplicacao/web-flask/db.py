from contextlib import contextmanager

import mysql.connector

from config import db_config


@contextmanager
def get_db_connection():
    connection = None
    try:
        connection = mysql.connector.connect(**db_config)
        yield connection
    except Exception:
        if connection is not None and connection.is_connected():
            connection.rollback()
        raise
    finally:
        if connection is not None and connection.is_connected():
            connection.close()
