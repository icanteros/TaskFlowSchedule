from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.date import DateTrigger
from models.task_model import TaskModel
from modules.task_runner import execute_task
import datetime

class SchedulerEngine:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(SchedulerEngine, cls).__new__(cls)
            cls._instance.scheduler = BackgroundScheduler()
        return cls._instance

    def start(self):
        if not self.scheduler.running:
            self.scheduler.start()
            self.reload_all_tasks()

    def shutdown(self):
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)

    def reload_all_tasks(self):
        # Limpiar trabajos actuales
        self.scheduler.remove_all_jobs()
        
        # Cargar tareas activas
        tasks = TaskModel.get_all()
        for task in tasks:
            if task.is_active:
                self.add_job_for_task(task)

    def add_job_for_task(self, task):
        job_id = str(task.id)
        
        # Remover si ya existe (para evitar duplicados al recargar una sola tarea)
        if self.scheduler.get_job(job_id):
            self.scheduler.remove_job(job_id)

        if not task.is_active:
            return

        trigger = None
        
        try:
            if task.schedule_type == 'once':
                if not task.schedule_value.strip():
                    raise ValueError("El valor de frecuencia está vacío.")
                # format: "YYYY-MM-DD HH:MM:SS"
                run_date = datetime.datetime.strptime(task.schedule_value.strip(), "%Y-%m-%d %H:%M:%S")
                trigger = DateTrigger(run_date=run_date)
            
            elif task.schedule_type == 'interval_minutes':
                mins = int(task.schedule_value)
                trigger = IntervalTrigger(minutes=mins)
                
            elif task.schedule_type == 'interval_hours':
                hours = int(task.schedule_value)
                trigger = IntervalTrigger(hours=hours)
                
            elif task.schedule_type == 'daily':
                if not task.schedule_value.strip():
                    raise ValueError("El valor de frecuencia está vacío.")
                # format: "HH:MM"
                hours, minutes = map(int, task.schedule_value.strip().split(':'))
                trigger = CronTrigger(hour=hours, minute=minutes)
                
            elif task.schedule_type == 'weekly':
                # format: "day_of_week HH:MM" e.g. "mon 14:30"
                parts = task.schedule_value.split(' ')
                dow = parts[0]
                hours, minutes = map(int, parts[1].split(':'))
                trigger = CronTrigger(day_of_week=dow, hour=hours, minute=minutes)
                
            elif task.schedule_type == 'monthly':
                # format: "day HH:MM" e.g. "1 14:30" (first of month)
                parts = task.schedule_value.split(' ')
                day = int(parts[0])
                hours, minutes = map(int, parts[1].split(':'))
                trigger = CronTrigger(day=day, hour=hours, minute=minutes)
                
            elif task.schedule_type == 'startup':
                # Las tareas de startup normalmente las gestionamos externamente con el registry de windows
                # o las ejecutamos inmediatamente al arrancar el engine.
                # Por ahora, las ejecutamos X segundos después de iniciar la app.
                trigger = DateTrigger(run_date=datetime.datetime.now() + datetime.timedelta(seconds=10))
                
            elif task.schedule_type == 'continuous':
                # Ejecutar y volver a ejecutar en loop (ej, cada 1 segundo)
                trigger = IntervalTrigger(seconds=1)

            if trigger:
                self.scheduler.add_job(
                    func=execute_task,
                    trigger=trigger,
                    args=[task.id],
                    id=job_id,
                    name=task.name,
                    replace_existing=True
                )
                print(f"Loaded job {job_id}: {task.name} with trigger {task.schedule_type}")
            else:
                print(f"Trigger type {task.schedule_type} not implemented yet for task {task.id}")
                
        except Exception as e:
            print(f"Error loading task {task.id}: {e}")

# Instancia global
scheduler_engine = SchedulerEngine()
