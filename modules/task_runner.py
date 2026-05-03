import subprocess
import psutil
import requests
import datetime
import os
import shlex
import time
from models.task_model import TaskModel

def check_internet():
    try:
        requests.get("http://1.1.1.1", timeout=3)
        return True
    except (requests.ConnectionError, requests.Timeout):
        return False

def check_low_cpu(threshold=50.0):
    cpu_usage = psutil.cpu_percent(interval=1)
    return cpu_usage < threshold

def execute_task(task_id):
    """
    Función principal que ejecuta una tarea. 
    Diseñada para ser llamada por el scheduler o manualmente.
    """
    task = TaskModel.get_by_id(task_id)
    if not task:
        print(f"Task {task_id} not found.")
        return

    # Comprobaciones previas
    if task.req_internet and not check_internet():
        TaskModel.log_history(task_id, datetime.datetime.now(), datetime.datetime.now(), 1, "", "No internet connection")
        return

    if task.req_low_cpu and not check_low_cpu():
        TaskModel.log_history(task_id, datetime.datetime.now(), datetime.datetime.now(), 1, "", "CPU usage too high")
        return

    if task.delay_seconds > 0:
        time.sleep(task.delay_seconds)

    run_time = datetime.datetime.now()
    output = ""
    error = ""
    exit_code = -1

    cmd = []
    
    if task.task_type == "exe":
        cmd = [task.target_path]
    elif task.task_type == "bat":
        cmd = ["cmd.exe", "/c", task.target_path]
    elif task.task_type == "ps1":
        cmd = ["powershell.exe", "-ExecutionPolicy", "Bypass", "-File", task.target_path]
    elif task.task_type == "python":
        cmd = ["python", task.target_path]
    elif task.task_type == "open_folder":
        cmd = ["explorer.exe", task.target_path]
    elif task.task_type == "open_url":
        cmd = ["cmd.exe", "/c", "start", task.target_path]
    elif task.task_type == "restart_pc":
        cmd = ["shutdown", "/r", "/t", "0"]
    elif task.task_type == "shutdown_pc":
        cmd = ["shutdown", "/s", "/t", "0"]
    elif task.task_type == "custom":
        cmd = shlex.split(task.target_path)
    else:
        error = f"Unknown task type: {task.task_type}"
        TaskModel.log_history(task_id, run_time, datetime.datetime.now(), 1, output, error)
        return

    # Preparar el entorno de ejecución
    startupinfo = None
    creationflags = 0
    if task.run_hidden and os.name == 'nt':
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startupinfo.wShowWindow = subprocess.SW_HIDE
        creationflags = subprocess.CREATE_NO_WINDOW

    try:
        # TODO: Run as admin is complex in python, might require ShellExecute. 
        # For now, it will run with current privileges. 
        # Advanced run_as_admin would use ctypes.windll.shell32.ShellExecuteW
        
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            startupinfo=startupinfo,
            creationflags=creationflags
        )
        
        timeout = task.max_duration if task.max_duration > 0 else None
        stdout, stderr = process.communicate(timeout=timeout)
        
        output = stdout if stdout else ""
        error = stderr if stderr else ""
        exit_code = process.returncode

    except subprocess.TimeoutExpired:
        process.kill()
        stdout, stderr = process.communicate()
        error = f"Task timed out after {task.max_duration} seconds.\n" + (stderr if stderr else "")
        exit_code = 124 # Timeout code
    except Exception as e:
        error = str(e)
        exit_code = 1

    end_time = datetime.datetime.now()
    
    # Manejo de reintentos básicos
    if exit_code != 0 and task.retry_on_fail:
        # Aquí se podría encolar un reintento. Por ahora solo lo marcamos en el log.
        error += "\n(Task configured to retry, but retry logic is not fully implemented yet)"

    # Guardar en base de datos
    TaskModel.log_history(task_id, run_time, end_time, exit_code, output, error)

