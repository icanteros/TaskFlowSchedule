from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel,
                               QLineEdit, QComboBox, QCheckBox, QPushButton,
                               QSpinBox, QFileDialog, QFormLayout, QFrame, QMessageBox)
from PySide6.QtCore import Qt
from models.task_model import TaskModel

class TaskDialog(QDialog):
    def __init__(self, parent=None, task=None):
        super().__init__(parent)
        self.task = task
        self.setWindowTitle("Nueva Tarea" if not task else "Editar Tarea")
        self.resize(550, 650)
        self.setup_ui()
        if self.task:
            self.load_task()

    def setup_ui(self):
        self.setObjectName("TaskDialog")
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(30, 30, 30, 30)
        main_layout.setSpacing(20)

        header = QLabel("Configuración de Tarea")
        header.setObjectName("TitleLabel")
        subheader = QLabel("Define los parámetros de ejecución y frecuencia.")
        subheader.setObjectName("SubtitleLabel")
        main_layout.addWidget(header)
        main_layout.addWidget(subheader)

        # Form Container
        form_frame = QFrame()
        form_frame.setStyleSheet("background-color: #F2F2F7; border-radius: 12px; border: 1px solid #E5E5E5;")
        form_layout = QFormLayout(form_frame)
        form_layout.setContentsMargins(20, 20, 20, 20)
        form_layout.setSpacing(15)
        form_layout.setLabelAlignment(Qt.AlignRight)

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Nombre descriptivo")
        form_layout.addRow("Nombre:", self.name_input)

        self.type_combo = QComboBox()
        self.type_combo.addItems([
            "exe", "bat", "ps1", "python", 
            "open_folder", "open_url", "restart_pc", "shutdown_pc", "custom"
        ])
        form_layout.addRow("Tipo de Acción:", self.type_combo)

        # Target Path Layout
        path_widget = QFrame()
        path_layout = QHBoxLayout(path_widget)
        path_layout.setContentsMargins(0, 0, 0, 0)
        self.path_input = QLineEdit()
        self.path_input.setPlaceholderText("Ruta al archivo o comando...")
        self.browse_btn = QPushButton("Examinar")
        self.browse_btn.setCursor(Qt.PointingHandCursor)
        self.browse_btn.clicked.connect(self.browse_target)
        path_layout.addWidget(self.path_input)
        path_layout.addWidget(self.browse_btn)
        form_layout.addRow("Objetivo:", path_widget)

        self.schedule_combo = QComboBox()
        self.schedule_combo.addItems([
            "once", "interval_minutes", "interval_hours", 
            "daily", "weekly", "monthly", "startup", "continuous"
        ])
        form_layout.addRow("Programación:", self.schedule_combo)

        self.schedule_val_input = QLineEdit()
        self.schedule_val_input.setPlaceholderText("HH:MM o Valor numérico")
        form_layout.addRow("Valor Programado:", self.schedule_val_input)

        self.is_active_check = QCheckBox("Habilitar esta tarea inmediatamente")
        self.is_active_check.setChecked(True)
        form_layout.addRow("Estado:", self.is_active_check)

        main_layout.addWidget(form_frame)

        # Options Section
        options_header = QLabel("OPCIONES AVANZADAS")
        options_header.setObjectName("MetricLabel")
        main_layout.addWidget(options_header)

        options_grid = QFrame()
        options_grid_layout = QGridLayout(options_grid)
        options_grid_layout.setContentsMargins(0, 0, 0, 0)
        options_grid_layout.setSpacing(10)

        self.admin_check = QCheckBox("Modo Admin")
        self.admin_check.setEnabled(False)
        self.hidden_check = QCheckBox("Ejecutar Oculto")
        self.internet_check = QCheckBox("Requiere Red")
        self.low_cpu_check = QCheckBox("Esperar CPU Baja")
        self.retry_check = QCheckBox("Auto-reintento")
        
        options_grid_layout.addWidget(self.admin_check, 0, 0)
        options_grid_layout.addWidget(self.hidden_check, 0, 1)
        options_grid_layout.addWidget(self.internet_check, 1, 0)
        options_grid_layout.addWidget(self.low_cpu_check, 1, 1)
        options_grid_layout.addWidget(self.retry_check, 2, 0)

        main_layout.addWidget(options_grid)

        # Spinboxes in a row
        spins_layout = QHBoxLayout()
        self.delay_spin = QSpinBox()
        self.delay_spin.setMaximum(3600)
        self.delay_spin.setSuffix("s")
        spins_layout.addWidget(QLabel("Retraso:"))
        spins_layout.addWidget(self.delay_spin)
        
        self.max_dur_spin = QSpinBox()
        self.max_dur_spin.setMaximum(86400)
        self.max_dur_spin.setSuffix("s")
        spins_layout.addWidget(QLabel("Máx Duración:"))
        spins_layout.addWidget(self.max_dur_spin)
        
        main_layout.addLayout(spins_layout)

        main_layout.addStretch()

        # Buttons
        btn_layout = QHBoxLayout()
        self.save_btn = QPushButton("Guardar Tarea")
        self.save_btn.setObjectName("PrimaryButton")
        self.save_btn.setCursor(Qt.PointingHandCursor)
        self.cancel_btn = QPushButton("Cancelar")
        self.cancel_btn.setCursor(Qt.PointingHandCursor)
        
        self.save_btn.clicked.connect(self.validate_and_save)
        self.cancel_btn.clicked.connect(self.reject)
        
        btn_layout.addStretch()
        btn_layout.addWidget(self.cancel_btn)
        btn_layout.addWidget(self.save_btn)
        
        main_layout.addLayout(btn_layout)

    def browse_target(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Seleccionar Archivo")
        if file_path:
            self.path_input.setText(file_path)

    def validate_and_save(self):
        """Valida los campos requeridos antes de guardar"""
        name = self.name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "Campo requerido", "El nombre de la tarea es obligatorio")
            return

        target = self.path_input.text().strip()
        task_type = self.type_combo.currentText()

        # Tipos que requieren ruta
        if task_type in ["exe", "bat", "ps1", "python", "open_folder"]:
            if not target:
                QMessageBox.warning(self, "Campo requerido", "La ruta del archivo es obligatoria para este tipo de tarea")
                return

        # Tipos que requieren valor de programación
        schedule_type = self.schedule_combo.currentText()
        schedule_value = self.schedule_val_input.text().strip()
        if schedule_type in ["once", "interval_minutes", "interval_hours", "daily", "weekly", "monthly"]:
            if not schedule_value:
                QMessageBox.warning(self, "Campo requerido",
                    f"El valor de programación es obligatorio para frecuencia '{schedule_type}'")
                return

        self.accept()

    def load_task(self):
        self.name_input.setText(self.task.name)
        self.type_combo.setCurrentText(self.task.task_type)
        self.path_input.setText(self.task.target_path)
        self.schedule_combo.setCurrentText(self.task.schedule_type)
        self.schedule_val_input.setText(self.task.schedule_value)
        self.is_active_check.setChecked(bool(self.task.is_active))
        self.admin_check.setChecked(bool(self.task.run_as_admin))
        self.hidden_check.setChecked(bool(self.task.run_hidden))
        self.internet_check.setChecked(bool(self.task.req_internet))
        self.low_cpu_check.setChecked(bool(self.task.req_low_cpu))
        self.retry_check.setChecked(bool(self.task.retry_on_fail))
        self.delay_spin.setValue(self.task.delay_seconds)
        self.max_dur_spin.setValue(self.task.max_duration)

    def get_task_data(self):
        return {
            "name": self.name_input.text(),
            "task_type": self.type_combo.currentText(),
            "target_path": self.path_input.text(),
            "schedule_type": self.schedule_combo.currentText(),
            "schedule_value": self.schedule_val_input.text(),
            "is_active": 1 if self.is_active_check.isChecked() else 0,
            "run_as_admin": 1 if self.admin_check.isChecked() else 0,
            "run_hidden": 1 if self.hidden_check.isChecked() else 0,
            "req_internet": 1 if self.internet_check.isChecked() else 0,
            "req_low_cpu": 1 if self.low_cpu_check.isChecked() else 0,
            "retry_on_fail": 1 if self.retry_check.isChecked() else 0,
            "delay_seconds": self.delay_spin.value(),
            "max_duration": self.max_dur_spin.value(),
        }
