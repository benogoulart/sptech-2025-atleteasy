import os

db_config = {
    'hostname': os.getenv('DB_HOST', 'localhost'),
    'database': os.getenv('DB_NAME', 'AtletEasy'),
    'port': int(os.getenv('DB_PORT', '3306')),
    'username': os.getenv('DB_USER', ''),
    'password': os.getenv('DB_PASSWORD', ''),
}

