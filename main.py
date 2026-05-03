import sys
import os
from PySide6.QtWidgets import QApplication
from ui.main_window import MainWindow
from services.scheduler_engine import scheduler_engine

def load_stylesheet(app):
    style_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ui", "styles.qss")
    if os.path.exists(style_path):
        with open(style_path, "r", encoding="utf-8") as f:
            app.setStyleSheet(f.read())

def setup_autostart():
    # TODO: Implementar registro en HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run
    # usando el módulo `winreg` de python.
    pass

def main():
    app = QApplication(sys.argv)
    
    # Cargar estilos modernos
    load_stylesheet(app)
    
    # Iniciar motor de tareas
    scheduler_engine.start()
    
    # Opcional: configurar autostart si el usuario lo activó en una hipotética configuración global
    # setup_autostart()
    
    # Iniciar UI
    window = MainWindow()
    window.show()
    
    # Loop de la aplicación
    exit_code = app.exec()
    
    # Limpieza al cerrar
    scheduler_engine.shutdown()
    sys.exit(exit_code)

if __name__ == "__main__":
    main()
