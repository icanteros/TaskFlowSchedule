from database.db_manager import db
import datetime

class TaskModel:
    def __init__(self, **kwargs):
        self.id = kwargs.get('id')
        self.name = kwargs.get('name', '')
        self.task_type = kwargs.get('task_type', '')
        self.target_path = kwargs.get('target_path', '')
        self.schedule_type = kwargs.get('schedule_type', '')
        self.schedule_value = kwargs.get('schedule_value', '')
        self.is_active = kwargs.get('is_active', 1)
        self.run_as_admin = kwargs.get('run_as_admin', 0)
        self.run_hidden = kwargs.get('run_hidden', 0)
        self.delay_seconds = kwargs.get('delay_seconds', 0)
        self.retry_on_fail = kwargs.get('retry_on_fail', 0)
        self.max_duration = kwargs.get('max_duration', 0)
        self.req_internet = kwargs.get('req_internet', 0)
        self.req_low_cpu = kwargs.get('req_low_cpu', 0)
        self.next_run = kwargs.get('next_run', '')
        self.last_run = kwargs.get('last_run', '')
        self.last_result = kwargs.get('last_result', '')
        self.created_at = kwargs.get('created_at', '')

    @classmethod
    def get_all(cls):
        with db.get_connection() as conn:
            cursor = conn.execute("SELECT * FROM tasks ORDER BY created_at DESC")
            rows = cursor.fetchall()
            return [cls(**dict(row)) for row in rows]

    @classmethod
    def get_by_id(cls, task_id):
        with db.get_connection() as conn:
            cursor = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
            row = cursor.fetchone()
            if row:
                return cls(**dict(row))
            return None

    def save(self):
        import datetime
        with db.get_connection() as conn:
            if self.id:
                # Update
                conn.execute("""
                    UPDATE tasks SET
                        name=?, task_type=?, target_path=?, schedule_type=?, schedule_value=?,
                        is_active=?, run_as_admin=?, run_hidden=?, delay_seconds=?, retry_on_fail=?,
                        max_duration=?, req_internet=?, req_low_cpu=?, next_run=?, last_run=?, last_result=?
                    WHERE id=?
                """, (
                    self.name, self.task_type, self.target_path, self.schedule_type, self.schedule_value,
                    self.is_active, self.run_as_admin, self.run_hidden, self.delay_seconds, self.retry_on_fail,
                    self.max_duration, self.req_internet, self.req_low_cpu, self.next_run, self.last_run, self.last_result,
                    self.id
                ))
            else:
                # Insert
                if not self.created_at:
                    self.created_at = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                cursor = conn.execute("""
                    INSERT INTO tasks (
                        name, task_type, target_path, schedule_type, schedule_value,
                        is_active, run_as_admin, run_hidden, delay_seconds, retry_on_fail,
                        max_duration, req_internet, req_low_cpu, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    self.name, self.task_type, self.target_path, self.schedule_type, self.schedule_value,
                    self.is_active, self.run_as_admin, self.run_hidden, self.delay_seconds, self.retry_on_fail,
                    self.max_duration, self.req_internet, self.req_low_cpu, self.created_at
                ))
                self.id = cursor.lastrowid
            conn.commit()

    def delete(self):
        if self.id:
            with db.get_connection() as conn:
                conn.execute("DELETE FROM tasks WHERE id = ?", (self.id,))
                conn.commit()

    @classmethod
    def log_history(cls, task_id, run_time, end_time, exit_code, output, error):
        with db.get_connection() as conn:
            conn.execute("""
                INSERT INTO task_history (task_id, run_time, end_time, exit_code, output, error)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (task_id, run_time, end_time, exit_code, output, error))
            
            # Actualizar last_run y last_result en task
            result_str = "Success" if exit_code == 0 else "Failed"
            conn.execute("UPDATE tasks SET last_run = ?, last_result = ? WHERE id = ?", (run_time, result_str, task_id))
            conn.commit()
