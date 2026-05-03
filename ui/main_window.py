from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                               QPushButton, QLabel, QLineEdit, QScrollArea,
                               QStackedWidget, QFrame, QGridLayout, QSizePolicy,
                               QSpacerItem, QMessageBox, QGraphicsOpacityEffect, QApplication,
                               QCheckBox)
from PySide6.QtCore import Qt, QSize, QPropertyAnimation, QEasingCurve, QTimer
from PySide6.QtGui import QIcon, QCursor
import qtawesome as qta
import os

from models.task_model import TaskModel
from ui.task_dialog import TaskDialog
from services.scheduler_engine import scheduler_engine
from datetime import datetime

def load_stylesheet(app):
    style_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ui", "styles.qss")
    if os.path.exists(style_path):
        with open(style_path, "r", encoding="utf-8") as f:
            app.setStyleSheet(f.read())

class TaskCard(QFrame):
    def __init__(self, task, parent_window):
        super().__init__()
        self.task = task
        self.parent_window = parent_window
        self.setObjectName("TaskCard")
        self.setMinimumHeight(120)
        
        # Apply hover animation manually via QSS isn't as smooth, but QPropertyAnimation works on opacity/pos
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 16)
        
        # Header: Title + Badges
        header_layout = QHBoxLayout()
        title = QLabel(task.name)
        title.setObjectName("CardTitle")
        
        badge_status = QLabel("Activa" if task.is_active else "Pausada")
        badge_status.setObjectName("BadgeActive" if task.is_active else "BadgeInactive")
        
        badge_type = QLabel(task.task_type.upper())
        badge_type.setObjectName("BadgeType")
        
        header_layout.addWidget(title)
        header_layout.addWidget(badge_type)
        header_layout.addWidget(badge_status)
        header_layout.addStretch()
        
        # Actions in header
        self.btn_run = QPushButton(qta.icon("fa5s.play", color="#10B981"), "")
        self.btn_run.setObjectName("ActionRun")
        self.btn_run.setToolTip("Ejecutar Ahora")
        self.btn_run.setFixedSize(32, 32)
        self.btn_run.clicked.connect(lambda: self.parent_window.run_task_now_by_id(self.task.id))
        
        self.btn_edit = QPushButton(qta.icon("fa5s.pen", color="#3B82F6"), "")
        self.btn_edit.setObjectName("ActionEdit")
        self.btn_edit.setToolTip("Editar Tarea")
        self.btn_edit.setFixedSize(32, 32)
        self.btn_edit.clicked.connect(lambda: self.parent_window.edit_task_by_id(self.task.id))
        
        self.btn_pause = QPushButton(qta.icon("fa5s.pause" if task.is_active else "fa5s.play", color="#F59E0B"), "")
        self.btn_pause.setObjectName("ActionPause")
        self.btn_pause.setToolTip("Pausar/Reanudar")
        self.btn_pause.setFixedSize(32, 32)
        self.btn_pause.clicked.connect(lambda: self.parent_window.toggle_task_status(self.task.id))
        
        self.btn_delete = QPushButton(qta.icon("fa5s.trash", color="#EF4444"), "")
        self.btn_delete.setObjectName("ActionDelete")
        self.btn_delete.setToolTip("Eliminar")
        self.btn_delete.setFixedSize(32, 32)
        self.btn_delete.clicked.connect(lambda: self.parent_window.delete_task_by_id(self.task.id))
        
        for btn in [self.btn_run, self.btn_edit, self.btn_pause, self.btn_delete]:
            btn.setCursor(Qt.PointingHandCursor)
            header_layout.addWidget(btn)
            
        # Middle: Schedule info
        info_layout = QHBoxLayout()
        icon_clock = QLabel()
        icon_clock.setPixmap(qta.icon("fa5s.clock", color="#94A3B8").pixmap(16, 16))
        lbl_schedule = QLabel(f" Frecuencia: {task.schedule_type} ({task.schedule_value})")
        lbl_schedule.setObjectName("SmallText")
        
        icon_history = QLabel()
        icon_history.setPixmap(qta.icon("fa5s.history", color="#94A3B8").pixmap(16, 16))
        lbl_last_run = QLabel(f" Última ejecución: {task.last_result or 'Nunca'}")
        lbl_last_run.setObjectName("SmallText")
        
        info_layout.addWidget(icon_clock)
        info_layout.addWidget(lbl_schedule)
        info_layout.addSpacing(20)
        info_layout.addWidget(icon_history)
        info_layout.addWidget(lbl_last_run)
        info_layout.addStretch()
        
        # Bottom: Target path
        path_layout = QHBoxLayout()
        lbl_target = QLabel(f"Ruta: {task.target_path}")
        lbl_target.setObjectName("SmallText")
        path_layout.addWidget(lbl_target)
        
        layout.addLayout(header_layout)
        layout.addLayout(info_layout)
        layout.addLayout(path_layout)


class MetricCard(QFrame):
    def __init__(self, title, value, icon_name, color):
        super().__init__()
        self.setObjectName("MetricCard")
        self.setFixedSize(200, 120)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        
        top_layout = QHBoxLayout()
        lbl_title = QLabel(title)
        lbl_title.setObjectName("MetricLabel")
        icon = QLabel()
        icon.setPixmap(qta.icon(icon_name, color=color).pixmap(24, 24))
        
        top_layout.addWidget(lbl_title)
        top_layout.addStretch()
        top_layout.addWidget(icon)
        
        self.lbl_value = QLabel(str(value))
        self.lbl_value.setObjectName("MetricValue")
        
        layout.addLayout(top_layout)
        layout.addWidget(self.lbl_value)
        layout.addStretch()

    def set_value(self, val):
        self.lbl_value.setText(str(val))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("TaskFlow Scheduler")
        self.resize(1100, 750)
        self.is_dark_mode = False
        self.setup_ui()
        self.load_data()

    def setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ---------------- SIDEBAR ----------------
        self.sidebar = QWidget()
        self.sidebar.setObjectName("Sidebar")
        self.sidebar.setFixedWidth(240)
        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setContentsMargins(10, 30, 10, 30)
        
        # Logo / Title
        logo_container = QWidget()
        logo_container_layout = QHBoxLayout(logo_container)
        logo_container_layout.setContentsMargins(15, 0, 15, 0)
        logo_container_layout.setSpacing(12)
        
        logo_icon_bg = QFrame()
        logo_icon_bg.setFixedSize(42, 42)
        logo_icon_bg.setStyleSheet("background-color: #007AFF; border-radius: 12px;")
        logo_icon_bg_layout = QVBoxLayout(logo_icon_bg)
        logo_icon_bg_layout.setContentsMargins(0, 0, 0, 0)
        logo_icon_bg_layout.setAlignment(Qt.AlignCenter)
        
        logo_icon = QLabel()
        logo_icon.setPixmap(qta.icon("fa5s.calendar-check", color="white").pixmap(20, 20))
        logo_icon_bg_layout.addWidget(logo_icon)
        
        title_info_layout = QVBoxLayout()
        title_info_layout.setSpacing(0)
        logo_text = QLabel("TaskFlow")
        logo_text.setStyleSheet("font-size: 18px; font-weight: 700; color: #1D1D1F; border: none; background: transparent;")
        logo_subtext = QLabel("PYTHON ENGINE")
        logo_subtext.setStyleSheet("font-size: 9px; font-weight: 800; color: #8E8E93; letter-spacing: 1px; border: none; background: transparent;")
        title_info_layout.addWidget(logo_text)
        title_info_layout.addWidget(logo_subtext)
        
        logo_container_layout.addWidget(logo_icon_bg)
        logo_container_layout.addLayout(title_info_layout)
        logo_container_layout.addStretch()
        sidebar_layout.addWidget(logo_container)
        sidebar_layout.addSpacing(25)
        
        # Nav Buttons
        self.nav_btns = []
        def create_nav_btn(text, icon_name):
            btn = QPushButton(qta.icon(icon_name, color="#8E8E93"), f"  {text}")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            sidebar_layout.addWidget(btn)
            self.nav_btns.append(btn)
            return btn

        self.btn_dash = create_nav_btn("Dashboard", "fa5s.chart-bar")
        self.btn_tasks = create_nav_btn("Tareas", "fa5s.folder-open")
        self.btn_history = create_nav_btn("Historial", "fa5s.history")
        self.btn_settings = create_nav_btn("Configuración", "fa5s.cog")
        
        sidebar_layout.addStretch()
        
        # Bottom Status
        self.lbl_status = QLabel("● Scheduler: Online")
        self.lbl_status.setStyleSheet("color: #2E7D32; font-weight: bold; font-size: 11px; margin-left: 15px; background: transparent;")
        sidebar_layout.addWidget(self.lbl_status)

        # ---------------- MAIN CONTENT AREA ----------------
        self.content_widget = QWidget()
        content_layout = QVBoxLayout(self.content_widget)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        # Top Bar
        top_bar = QWidget()
        top_bar.setObjectName("TopBar")
        top_bar.setFixedHeight(80)
        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(40, 0, 40, 0)
        
        # Search
        self.search_input = QLineEdit()
        self.search_input.setObjectName("SearchBar")
        self.search_input.setPlaceholderText("Buscar tareas...")
        self.search_input.setFixedWidth(300)
        # Search icon simulation by style could be done, or we use a layout inside lineEdit. Keep it simple.
        
        top_layout.addWidget(self.search_input)
        top_layout.addStretch()
        
        # Theme toggle
        self.btn_theme = QPushButton(qta.icon("fa5s.moon", color="#94A3B8"), "")
        self.btn_theme.setObjectName("IconButton")
        self.btn_theme.setFixedSize(40, 40)
        self.btn_theme.setCursor(Qt.PointingHandCursor)
        self.btn_theme.setToolTip("Cambiar Tema")
        self.btn_theme.clicked.connect(self.toggle_theme)
        
        # New Task Btn
        self.btn_new = QPushButton(qta.icon("fa5s.plus", color="white"), "  Nueva Tarea")
        self.btn_new.setObjectName("PrimaryButton")
        self.btn_new.setCursor(Qt.PointingHandCursor)
        self.btn_new.clicked.connect(self.create_task)
        
        top_layout.addWidget(self.btn_theme)
        top_layout.addSpacing(15)
        top_layout.addWidget(self.btn_new)

        content_layout.addWidget(top_bar)

        # Stacked Widget for pages
        self.stacked_widget = QStackedWidget()
        content_layout.addWidget(self.stacked_widget)
        
        self.setup_dashboard_page()
        self.setup_tasks_page()
        self.setup_history_page()
        self.setup_settings_page()

        main_layout.addWidget(self.sidebar)
        main_layout.addWidget(self.content_widget)

        # Connections
        self.btn_dash.clicked.connect(lambda: self.switch_page(0, self.btn_dash))
        self.btn_tasks.clicked.connect(lambda: self.switch_page(1, self.btn_tasks))
        self.btn_history.clicked.connect(lambda: self.switch_page(2, self.btn_history))
        self.btn_settings.clicked.connect(lambda: self.switch_page(3, self.btn_settings))
        
        self.switch_page(0, self.btn_dash)

    def setup_dashboard_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 30, 40, 40)
        
        title = QLabel("Dashboard")
        title.setObjectName("TitleLabel")
        subtitle = QLabel("Resumen de tu entorno de tareas automatizadas.")
        subtitle.setObjectName("SubtitleLabel")
        
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(30)
        
        # Metrics Grid
        metrics_layout = QHBoxLayout()
        self.metric_total = MetricCard("Total Tareas", "0", "fa5s.cubes", "#3B82F6")
        self.metric_active = MetricCard("Tareas Activas", "0", "fa5s.check-circle", "#10B981")
        self.metric_failed = MetricCard("Fallidas", "0", "fa5s.exclamation-circle", "#EF4444")
        self.metric_today = MetricCard("Ejecutadas Hoy", "0", "fa5s.calendar-day", "#F59E0B")
        
        metrics_layout.addWidget(self.metric_total)
        metrics_layout.addWidget(self.metric_active)
        metrics_layout.addWidget(self.metric_failed)
        metrics_layout.addWidget(self.metric_today)
        metrics_layout.addStretch()
        
        layout.addLayout(metrics_layout)
        layout.addStretch()
        self.stacked_widget.addWidget(page)

    def setup_tasks_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 30, 40, 40)
        
        header_layout = QHBoxLayout()
        title_layout = QVBoxLayout()
        title = QLabel("Tus Tareas")
        title.setObjectName("TitleLabel")
        subtitle = QLabel("Gestiona y programa tus tareas.")
        subtitle.setObjectName("SubtitleLabel")
        title_layout.addWidget(title)
        title_layout.addWidget(subtitle)
        
        header_layout.addLayout(title_layout)
        header_layout.addStretch()
        
        layout.addLayout(header_layout)
        layout.addSpacing(20)
        
        # Scroll area for tasks
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_content = QWidget()
        self.tasks_layout = QVBoxLayout(self.scroll_content)
        self.tasks_layout.setSpacing(15)
        self.tasks_layout.setAlignment(Qt.AlignTop)
        
        self.scroll_area.setWidget(self.scroll_content)
        layout.addWidget(self.scroll_area)
        
        self.stacked_widget.addWidget(page)

    def setup_history_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 30, 40, 40)

        title = QLabel("Historial")
        title.setObjectName("TitleLabel")
        subtitle = QLabel("Registro de ejecuciones de tareas.")
        subtitle.setObjectName("SubtitleLabel")

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(20)

        # Placeholder content
        empty_lbl = QLabel("El historial de ejecuciones estará disponible próximamente.")
        empty_lbl.setObjectName("SubtitleLabel")
        empty_lbl.setAlignment(Qt.AlignCenter)
        layout.addWidget(empty_lbl)
        layout.addStretch()

        self.stacked_widget.addWidget(page)

    def setup_settings_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 30, 40, 40)

        title = QLabel("Configuración")
        title.setObjectName("TitleLabel")
        subtitle = QLabel("Personaliza el comportamiento de TaskFlow.")
        subtitle.setObjectName("SubtitleLabel")

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(30)

        # Settings Form Container
        self.settings_form_frame = QFrame()
        form_layout = QVBoxLayout(self.settings_form_frame)
        form_layout.setContentsMargins(20, 20, 20, 20)
        form_layout.setSpacing(20)

        # Autostart Setting
        autostart_layout = QHBoxLayout()
        autostart_label = QLabel("Iniciar con Windows")
        autostart_desc = QLabel("Iniciar TaskFlow automáticamente al iniciar sesión")
        autostart_desc.setStyleSheet("color: #8E8E93; font-size: 12px;")
        autostart_info = QVBoxLayout()
        autostart_info.addWidget(autostart_label)
        autostart_info.addWidget(autostart_desc)
        autostart_info.addStretch()
        self.autostart_check = QCheckBox()
        self.autostart_check.setCursor(Qt.PointingHandCursor)
        autostart_layout.addLayout(autostart_info)
        autostart_layout.addWidget(self.autostart_check)
        form_layout.addLayout(autostart_layout)

        self.divider1 = QFrame()
        self.divider1.setFrameShape(QFrame.HLine)
        self.divider1.setStyleSheet("background-color: #E5E5E5;")
        form_layout.addWidget(self.divider1)

        # Notifications Setting
        notif_layout = QHBoxLayout()
        notif_label = QLabel("Mostrar Notificaciones")
        notif_desc = QLabel("Mostrar toast notifications al completar tareas")
        notif_desc.setStyleSheet("color: #8E8E93; font-size: 12px;")
        notif_info = QVBoxLayout()
        notif_info.addWidget(notif_label)
        notif_info.addWidget(notif_desc)
        notif_info.addStretch()
        self.notifications_check = QCheckBox()
        self.notifications_check.setChecked(True)
        self.notifications_check.setCursor(Qt.PointingHandCursor)
        notif_layout.addLayout(notif_info)
        notif_layout.addWidget(self.notifications_check)
        form_layout.addLayout(notif_layout)

        self.divider2 = QFrame()
        self.divider2.setFrameShape(QFrame.HLine)
        self.divider2.setStyleSheet("background-color: #E5E5E5;")
        form_layout.addWidget(self.divider2)

        # Confirm Delete Setting
        confirm_layout = QHBoxLayout()
        confirm_label = QLabel("Confirmar Eliminación")
        confirm_desc = QLabel("Pedir confirmación antes de eliminar tareas")
        confirm_desc.setStyleSheet("color: #8E8E93; font-size: 12px;")
        confirm_info = QVBoxLayout()
        confirm_info.addWidget(confirm_label)
        confirm_info.addWidget(confirm_desc)
        confirm_info.addStretch()
        self.confirm_delete_check = QCheckBox()
        self.confirm_delete_check.setChecked(True)
        self.confirm_delete_check.setCursor(Qt.PointingHandCursor)
        confirm_layout.addLayout(confirm_info)
        confirm_layout.addWidget(self.confirm_delete_check)
        form_layout.addLayout(confirm_layout)

        layout.addWidget(self.settings_form_frame)
        layout.addStretch()

        # Save Button
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        self.save_settings_btn = QPushButton("Guardar Configuración")
        self.save_settings_btn.setObjectName("PrimaryButton")
        self.save_settings_btn.setCursor(Qt.PointingHandCursor)
        self.save_settings_btn.setFixedWidth(200)
        self.save_settings_btn.clicked.connect(self.save_settings)
        btn_layout.addWidget(self.save_settings_btn)
        layout.addLayout(btn_layout)

        self.stacked_widget.addWidget(page)

        # Load saved settings (from file or registry in future)
        self.update_settings_form_style()
        self.load_settings()

    def save_settings(self):
        """Guarda la configuración en un archivo JSON"""
        import json
        settings = {
            "autostart": self.autostart_check.isChecked(),
            "notifications": self.notifications_check.isChecked(),
            "confirm_delete": self.confirm_delete_check.isChecked()
        }
        settings_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "settings.json")
        with open(settings_path, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2)
        self.show_toast("Configuración guardada")

    def load_settings(self):
        """Carga la configuración desde archivo JSON"""
        import json
        settings_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "settings.json")
        default_settings = {
            "autostart": False,
            "notifications": True,
            "confirm_delete": True
        }
        if os.path.exists(settings_path):
            try:
                with open(settings_path, "r", encoding="utf-8") as f:
                    settings = json.load(f)
            except:
                settings = default_settings
        else:
            settings = default_settings

        self.autostart_check.setChecked(settings.get("autostart", False))
        self.notifications_check.setChecked(settings.get("notifications", True))
        self.confirm_delete_check.setChecked(settings.get("confirm_delete", True))

    def update_settings_form_style(self):
        """Actualiza el estilo del formulario de configuración según el tema"""
        if self.is_dark_mode:
            self.settings_form_frame.setStyleSheet("background-color: #2C2C2E; border-radius: 12px; border: 1px solid #48484A;")
            self.divider1.setStyleSheet("background-color: #48484A;")
            self.divider2.setStyleSheet("background-color: #48484A;")
        else:
            self.settings_form_frame.setStyleSheet("background-color: #F2F2F7; border-radius: 12px; border: 1px solid #E5E5E5;")
            self.divider1.setStyleSheet("background-color: #E5E5E5;")
            self.divider2.setStyleSheet("background-color: #E5E5E5;")

    def toggle_theme(self):
        self.is_dark_mode = not self.is_dark_mode
        app = QApplication.instance()
        if self.is_dark_mode:
            app.setStyleSheet(self.get_dark_stylesheet())
            self.btn_theme.setIcon(qta.icon("fa5s.sun", color="#FDB813"))
        else:
            load_stylesheet(app)
            self.btn_theme.setIcon(qta.icon("fa5s.moon", color="#94A3B8"))
        self.update_settings_form_style()

    def switch_page(self, index, btn_active):
        for btn in self.nav_btns:
            btn.setChecked(False)
        btn_active.setChecked(True)

        # Simple fade effect
        self.stacked_widget.setCurrentIndex(index)

    def toggle_theme(self):
        self.is_dark_mode = not self.is_dark_mode
        app = QApplication.instance()
        if self.is_dark_mode:
            app.setStyleSheet(self.get_dark_stylesheet())
            self.btn_theme.setIcon(qta.icon("fa5s.sun", color="#FDB813"))
        else:
            load_stylesheet(app)
            self.btn_theme.setIcon(qta.icon("fa5s.moon", color="#94A3B8"))

    def get_dark_stylesheet(self):
        return """
/* TaskFlow Dark Theme */
* {
    font-family: "SF Pro Display", "Inter", "Segoe UI", sans-serif;
    color: #E5E5E5;
}

QWidget {
    background-color: #1C1C1E;
}

/* Scrollbars */
QScrollBar:vertical {
    border: none;
    background: transparent;
    width: 8px;
    margin: 0px;
}
QScrollBar::handle:vertical {
    background: #48484A;
    border-radius: 4px;
    min-height: 20px;
}
QScrollBar::handle:vertical:hover {
    background: #636366;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
QScrollBar:horizontal {
    border: none;
    background: transparent;
    height: 8px;
    margin: 0px;
}
QScrollBar::handle:horizontal {
    background: #48484A;
    border-radius: 4px;
    min-width: 20px;
}
QScrollBar::handle:horizontal:hover {
    background: #636366;
}

/* Sidebar */
#Sidebar {
    background-color: #2C2C2E;
    border-right: 1px solid #3A3A3C;
}

#Sidebar QPushButton {
    background-color: transparent;
    text-align: left;
    padding: 10px 16px;
    border: none;
    border-radius: 10px;
    margin: 2px 12px;
    font-size: 13px;
    font-weight: 500;
    color: #A1A1A6;
}

#Sidebar QPushButton:hover {
    background-color: #3A3A3C;
    color: #E5E5E5;
}

#Sidebar QPushButton:checked {
    background-color: #007AFF;
    color: #FFFFFF;
    font-weight: 600;
    border: 1px solid #007AFF;
}

/* Buttons */
QPushButton {
    background-color: #2C2C2E;
    border: 1px solid #48484A;
    border-radius: 8px;
    padding: 6px 14px;
    color: #E5E5E5;
    font-size: 13px;
    font-weight: 500;
}

QPushButton:hover {
    background-color: #3A3A3C;
}

QPushButton:pressed {
    background-color: #48484A;
}

QPushButton#PrimaryButton {
    background-color: #007AFF;
    color: #FFFFFF;
    border: none;
    font-weight: 600;
    padding: 8px 18px;
    border-radius: 20px;
}

QPushButton#PrimaryButton:hover {
    background-color: #0062CC;
}

QPushButton#IconButton {
    background-color: transparent;
    border: 1px solid #48484A;
    padding: 6px;
    border-radius: 20px;
}

QPushButton#IconButton:hover {
    background-color: #3A3A3C;
}

/* Action Buttons in Cards */
QPushButton#ActionRun, QPushButton#ActionEdit, QPushButton#ActionPause, QPushButton#ActionDelete {
    background-color: #2C2C2E;
    border: 1px solid #48484A;
    border-radius: 16px;
}

QPushButton#ActionRun:hover { background-color: #1A3D2E; border-color: #2E5D3E; }
QPushButton#ActionEdit:hover { background-color: #1A2D3D; border-color: #2E3E5D; }
QPushButton#ActionPause:hover { background-color: #3D2D1A; border-color: #5D3E2E; }
QPushButton#ActionDelete:hover { background-color: #3D1A1A; border-color: #5D2E2E; }

/* Inputs */
QLineEdit, QComboBox, QSpinBox, QDateTimeEdit {
    background-color: #2C2C2E;
    border: 1px solid #48484A;
    border-radius: 8px;
    padding: 8px 12px;
    color: #E5E5E5;
    font-size: 13px;
    selection-background-color: #007AFF;
}

QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDateTimeEdit:focus {
    border: 1px solid #007AFF;
    background-color: #3A3A3C;
}

/* Search Bar */
#SearchBar {
    background-color: #2C2C2E;
    border: 1px solid #48484A;
    border-radius: 18px;
    padding: 6px 16px;
    font-size: 13px;
}

#SearchBar:focus {
    border: 1px solid #007AFF;
    background-color: #3A3A3C;
}

/* Cards */
#TaskCard {
    background-color: #2C2C2E;
    border: 1px solid #48484A;
    border-radius: 16px;
}

#TaskCard:hover {
    border-color: #636366;
}

#MetricCard {
    background-color: #2C2C2E;
    border: 1px solid #48484A;
    border-radius: 20px;
}

/* Badges */
QLabel#BadgeActive {
    background-color: #1A3D2E;
    color: #4CD964;
    border-radius: 10px;
    padding: 2px 10px;
    font-weight: bold;
    font-size: 10px;
}

QLabel#BadgeInactive {
    background-color: #3D2D1A;
    color: #FF9500;
    border-radius: 10px;
    padding: 2px 10px;
    font-weight: bold;
    font-size: 10px;
}

QLabel#BadgeType {
    background-color: #3A3A3C;
    color: #A1A1A6;
    border-radius: 6px;
    padding: 2px 8px;
    font-size: 10px;
    font-weight: 700;
    text-transform: uppercase;
}

/* Labels */
QLabel {
    color: #E5E5E5;
}

QLabel#TitleLabel {
    font-size: 24px;
    font-weight: 700;
    color: #E5E5E5;
    letter-spacing: -0.5px;
}

QLabel#SubtitleLabel {
    font-size: 14px;
    color: #A1A1A6;
}

QLabel#CardTitle {
    font-size: 16px;
    font-weight: 600;
    color: #E5E5E5;
}

QLabel#MetricValue {
    font-size: 32px;
    font-weight: 700;
    color: #E5E5E5;
}

QLabel#MetricLabel {
    font-size: 13px;
    color: #A1A1A6;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

QLabel#SmallText {
    font-size: 12px;
    color: #A1A1A6;
}

/* TopBar */
#TopBar {
    background-color: #1C1C1E;
    border-bottom: 1px solid #3A3A3C;
}

/* Table overrides */
QTableWidget {
    background-color: transparent;
    border: none;
    gridline-color: #3A3A3C;
}
QHeaderView::section {
    background-color: #1C1C1E;
    color: #A1A1A6;
    padding: 8px;
    border: none;
    border-bottom: 1px solid #48484A;
    font-weight: 600;
    font-size: 11px;
    text-transform: uppercase;
}

/* Dialog */
QDialog {
    background-color: #1C1C1E;
}

QCheckBox::indicator {
    width: 20px;
    height: 20px;
    border-radius: 4px;
    border: 1px solid #48484A;
    background-color: #2C2C2E;
}

QCheckBox::indicator:checked {
    background-color: #007AFF;
    border-color: #007AFF;
}

/* Task Dialog Form */
QFrame {
    background-color: #2C2C2E;
    border-radius: 12px;
    border: 1px solid #48484A;
}

/* Settings divider */
QFrame[frameShape="4"] {
    background-color: #48484A;
    max-height: 1px;
}
"""

    def load_data(self):
        # Clear existing
        for i in reversed(range(self.tasks_layout.count())): 
            widget = self.tasks_layout.itemAt(i).widget()
            if widget is not None:
                widget.setParent(None)
                
        tasks = TaskModel.get_all()
        
        active_count = 0
        failed_count = 0
        
        if not tasks:
            empty_lbl = QLabel("No hay tareas creadas. ¡Comienza creando una!")
            empty_lbl.setObjectName("SubtitleLabel")
            empty_lbl.setAlignment(Qt.AlignCenter)
            self.tasks_layout.addWidget(empty_lbl)
        else:
            for task in tasks:
                if task.is_active:
                    active_count += 1
                # Simplified fail detection based on last_result
                if task.last_result and "error" in task.last_result.lower():
                    failed_count += 1
                    
                card = TaskCard(task, self)
                self.tasks_layout.addWidget(card)
                
        # Update Dashboard
        self.metric_total.set_value(len(tasks))
        self.metric_active.set_value(active_count)
        self.metric_failed.set_value(failed_count)

    def create_task(self):
        dialog = TaskDialog(self)
        if dialog.exec():
            data = dialog.get_task_data()
            task = TaskModel(**data)
            task.save()
            scheduler_engine.reload_all_tasks()
            self.load_data()
            self.show_toast("Tarea creada exitosamente")

    def edit_task_by_id(self, task_id):
        task = TaskModel.get_by_id(task_id)
        if task:
            dialog = TaskDialog(self, task)
            if dialog.exec():
                data = dialog.get_task_data()
                for key, value in data.items():
                    setattr(task, key, value)
                task.save()
                scheduler_engine.reload_all_tasks()
                self.load_data()
                self.show_toast("Tarea actualizada")

    def delete_task_by_id(self, task_id):
        reply = QMessageBox.question(self, "Confirmar Eliminación", 
                                     "¿Seguro que deseas eliminar esta tarea permanentemente?",
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        
        # The default QMessageBox isn't styled with our QSS completely unless we style it.
        # However, our QSS covers QWidget, QPushButton, so it should look okay.
        
        if reply == QMessageBox.Yes:
            task = TaskModel.get_by_id(task_id)
            if task:
                task.delete()
                scheduler_engine.reload_all_tasks()
                self.load_data()
                self.show_toast("Tarea eliminada")

    def toggle_task_status(self, task_id):
        task = TaskModel.get_by_id(task_id)
        if task:
            task.is_active = 1 if not task.is_active else 0
            task.save()
            scheduler_engine.reload_all_tasks()
            self.load_data()

    def run_task_now_by_id(self, task_id):
        job = scheduler_engine.scheduler.add_job(
            func=__import__('modules.task_runner').task_runner.execute_task,
            trigger='date',  # now
            args=[task_id],
            id=f"manual_run_{task_id}_{__import__('time').time()}"
        )
        self.show_toast("Tarea enviada para ejecución")

    def show_toast(self, message):
        # A simple non-blocking toast notification could be implemented here
        # For simplicity in this demo, we'll just use a small window or status bar, or simply do nothing
        # But let's make a real nice custom Toast!
        
        toast = QLabel(message, self)
        toast.setStyleSheet("""
            background-color: #10B981;
            color: white;
            padding: 10px 20px;
            border-radius: 8px;
            font-weight: bold;
            font-size: 14px;
        """)
        toast.adjustSize()
        toast.move(self.width() - toast.width() - 40, self.height() - toast.height() - 40)
        toast.show()
        
        # Animate opacity
        effect = QGraphicsOpacityEffect(toast)
        toast.setGraphicsEffect(effect)
        anim = QPropertyAnimation(effect, b"opacity")
        anim.setDuration(3000)
        anim.setStartValue(1.0)
        anim.setEndValue(0.0)
        anim.setEasingCurve(QEasingCurve.InQuint)
        anim.finished.connect(toast.deleteLater)
        anim.start()
        
        # We need to keep a reference to avoid GC
        self._current_toast_anim = anim
