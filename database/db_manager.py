import sqlite3
import os
from contextlib import contextmanager

DB_NAME = "taskflow.db"

class DBManager:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(DBManager, cls).__new__(cls)
            cls._instance._init_db()
        return cls._instance

    def _init_db(self):
        self.db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", DB_NAME)
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Tabla de Tareas
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    task_type TEXT NOT NULL,
                    target_path TEXT NOT NULL,
                    schedule_type TEXT NOT NULL,
                    schedule_value TEXT,
                    is_active INTEGER DEFAULT 1,
                    run_as_admin INTEGER DEFAULT 0,
                    run_hidden INTEGER DEFAULT 0,
                    delay_seconds INTEGER DEFAULT 0,
                    retry_on_fail INTEGER DEFAULT 0,
                    max_duration INTEGER DEFAULT 0,
                    req_internet INTEGER DEFAULT 0,
                    req_low_cpu INTEGER DEFAULT 0,
                    next_run TEXT,
                    last_run TEXT,
                    last_result TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Tabla de Historial
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS task_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id INTEGER NOT NULL,
                    run_time DATETIME DEFAULT CURRENT_TIMESTAMP,
                    end_time DATETIME,
                    exit_code INTEGER,
                    output TEXT,
                    error TEXT,
                    FOREIGN KEY (task_id) REFERENCES tasks (id) ON DELETE CASCADE
                )
            """)
            conn.commit()

    @contextmanager
    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        # Habilitar soporte para foreign keys
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

# Exportar una instancia global para fácil acceso
db = DBManager()
