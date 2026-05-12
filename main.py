import sys
import psutil
import keyboard
import threading
import time
import webbrowser
import os
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLabel, QProgressBar, QFrame, QStackedWidget,
                             QPushButton, QTableWidget, QTableWidgetItem, QHeaderView, 
                             QGridLayout, QLineEdit, QMessageBox, QMenu, QScrollArea,
                             QGraphicsDropShadowEffect, QSlider)
from PySide6.QtCore import QTimer, Qt, QPoint, Signal, QObject, QThread, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QFont, QColor, QAction, QPainter, QPen, QBrush, QLinearGradient, QPolygonF
from monitor_logic import SystemMonitor

# Cyber-Tech 2.0 Colors
COLOR_BG = "#05070A"
COLOR_CARD = "#0D1117"
COLOR_CYAN = "#00F2FF"
COLOR_MAGENTA = "#FF00E5"
COLOR_GREEN = "#00FF95"
COLOR_YELLOW = "#FFD700"
COLOR_RED = "#FF3131"
COLOR_TEXT = "#E6EDF3"

class ModernCard(QFrame):
    def __init__(self, title, color, parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {COLOR_CARD};
                border: 1px solid {color}33;
                border-radius: 12px;
            }}
        """)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(15, 15, 15, 15)
        
        self.title_lbl = QLabel(title.upper())
        self.title_lbl.setStyleSheet(f"color: {color}; font-family: 'Consolas'; font-size: 11px; font-weight: bold; border: none;")
        self.layout.addWidget(self.title_lbl)
        
        # Shadow effect
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0, 0, 0, 150))
        shadow.setOffset(0, 5)
        self.setGraphicsEffect(shadow)

class HistoryGraph(QWidget):
    def __init__(self, label, color, parent=None):
        super().__init__(parent)
        self.label = label
        self.color = QColor(color)
        self.data = []
        self.setMinimumHeight(150)
        
    def setData(self, data):
        self.data = data
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = self.rect().adjusted(10, 10, -10, -10)
        
        # Draw Grid
        pen = QPen(QColor(255, 255, 255, 20))
        pen.setWidth(1)
        painter.setPen(pen)
        for i in range(5):
            y = rect.top() + i * rect.height() / 4
            painter.drawLine(rect.left(), y, rect.right(), y)
            
        if not self.data: return
        
        # Draw Line
        path = QPolygonF()
        step = rect.width() / 59
        for i, val in enumerate(self.data):
            x = rect.left() + i * step
            y = rect.bottom() - (val / 100 * rect.height())
            path.append(QPoint(x, y))
            
        pen = QPen(self.color)
        pen.setWidth(2)
        painter.setPen(pen)
        painter.drawPolyline(path)
        
        # Draw Area Gradient
        grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        fill_color = QColor(self.color)
        fill_color.setAlpha(50)
        grad.setColorAt(0, fill_color)
        grad.setColorAt(1, Qt.transparent)
        
        area_path = QPolygonF(path)
        area_path.append(QPoint(path[-1].x(), rect.bottom()))
        area_path.append(QPoint(path[0].x(), rect.bottom()))
        painter.setBrush(QBrush(grad))
        painter.setPen(Qt.NoPen)
        painter.drawPolygon(area_path)
        
        # Label
        painter.setPen(self.color)
        painter.setFont(QFont("Consolas", 9, QFont.Bold))
        painter.drawText(rect.adjusted(5, 5, 0, 0), Qt.AlignTop | Qt.AlignLeft, self.label)

class CircularGauge(QWidget):
    def __init__(self, label, color, parent=None):
        super().__init__(parent)
        self.label = label
        self.base_color = QColor(color)
        self.color = self.base_color
        self.value = 0
        self.setMinimumSize(180, 180)
        
    def setValue(self, value, is_alert=False):
        self.value = value
        self.color = QColor(COLOR_RED) if is_alert else self.base_color
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = self.rect().adjusted(15, 15, -15, -15)
        center = rect.center()
        radius = min(rect.width(), rect.height()) / 2
        
        # Background Track
        pen = QPen(QColor(30, 35, 45, 150))
        pen.setWidth(10)
        painter.setPen(pen)
        painter.drawEllipse(center, radius, radius)
        
        # Value Arc with Gradient
        grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
        grad.setColorAt(0, self.color)
        grad.setColorAt(1, self.color.lighter(150))
        
        pen = QPen()
        pen.setBrush(QBrush(grad))
        pen.setWidth(12)
        pen.setCapStyle(Qt.RoundCap)
        painter.setPen(pen)
        span_angle = -int(self.value * 3.6 * 16)
        painter.drawArc(rect, 90 * 16, span_angle)
        
        # Text
        painter.setPen(QColor(COLOR_TEXT))
        painter.setFont(QFont("Consolas", 20, QFont.Bold))
        painter.drawText(rect, Qt.AlignCenter, f"{int(self.value)}%")
        
        painter.setFont(QFont("Consolas", 10))
        painter.setPen(self.color)
        painter.drawText(rect.adjusted(0, 55, 0, 0), Qt.AlignCenter, self.label)

class DataWorker(QThread):
    stats_ready = Signal(dict)
    def __init__(self, monitor):
        super().__init__()
        self.monitor = monitor
        self.running = True
        self.interval = 0.1
    def run(self):
        while self.running:
            stats = self.monitor.get_all_stats()
            self.stats_ready.emit(stats)
            time.sleep(self.interval)
    def stop(self): self.running = False

class MiniWidget(QWidget):
    def __init__(self, parent_ui):
        super().__init__()
        self.parent_ui = parent_ui
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.old_pos = None
        self.init_ui()

    def init_ui(self):
        self.setFixedSize(200, 150)
        layout = QVBoxLayout(self)
        self.container = QFrame()
        self.container.setStyleSheet(f"""
            background: rgba(13, 17, 23, 220); 
            border: 1px solid {COLOR_CYAN}55; 
            border-radius: 15px;
        """)
        cont_layout = QVBoxLayout(self.container)
        cont_layout.setContentsMargins(15, 15, 15, 15)
        
        self.fps_lbl = QLabel("FPS: 0")
        self.cpu_lbl = QLabel("CPU: 0%")
        self.ram_lbl = QLabel("RAM: 0%")
        self.gpu_lbl = QLabel("GPU: 0%")
        self.alert_lbl = QLabel("")
        self.alert_lbl.setStyleSheet(f"color: {COLOR_RED}; font-family: 'Consolas'; font-size: 10px; font-weight: bold;")
        
        for lbl, color in [(self.fps_lbl, COLOR_YELLOW), (self.cpu_lbl, COLOR_CYAN), 
                           (self.ram_lbl, COLOR_MAGENTA), (self.gpu_lbl, COLOR_RED)]:
            lbl.setStyleSheet(f"color: {color}; font-family: 'Consolas'; font-size: 13px; font-weight: bold; border: none;")
            cont_layout.addWidget(lbl)
        cont_layout.addWidget(self.alert_lbl)
        layout.addWidget(self.container)

    def set_alert(self, alerts):
        if alerts:
            self.alert_lbl.setText(alerts[0])
            self.container.setStyleSheet(f"background: rgba(255, 49, 49, 120); border: 2px solid {COLOR_RED}; border-radius: 15px;")
        else:
            self.alert_lbl.setText("")
            self.container.setStyleSheet(f"background: rgba(13, 17, 23, 220); border: 1px solid {COLOR_CYAN}55; border-radius: 15px;")

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton: self.old_pos = event.globalPosition().toPoint()
    def mouseMoveEvent(self, event):
        if self.old_pos:
            delta = QPoint(event.globalPosition().toPoint() - self.old_pos)
            self.move(self.x() + delta.x(), self.y() + delta.y())
            self.old_pos = event.globalPosition().toPoint()
    def mouseReleaseEvent(self, event): self.old_pos = None
    def contextMenuEvent(self, event):
        menu = QMenu(self)
        menu.addAction("BACK TO MAIN UI", self.back_to_main)
        menu.addAction("EXIT APP", QApplication.instance().quit)
        menu.exec(event.globalPos())
    def back_to_main(self):
        self.hide()
        self.parent_ui.show()

class CPUPsnapUltra(QMainWindow):
    def __init__(self):
        super().__init__()
        self.monitor = SystemMonitor()
        self.init_ui()
        self.mini_widget = MiniWidget(self)
        self.worker = DataWorker(self.monitor)
        self.worker.stats_ready.connect(self.handle_stats)
        self.worker.start()
        keyboard.add_hotkey('ctrl+alt+s', self.toggle_mini_mode)
        self.alert_flash = False
        self.flash_timer = QTimer()
        self.flash_timer.timeout.connect(self.toggle_flash)
        self.flash_timer.start(500)

    def toggle_flash(self):
        self.alert_flash = not self.alert_flash

    def init_ui(self):
        self.setWindowTitle("CPU-PSnap | Cyber-Tech 2.0")
        self.resize(1280, 850)
        self.setStyleSheet(f"QMainWindow {{ background-color: {COLOR_BG}; }}")
        central = QWidget()
        self.setCentralWidget(central)
        self.main_layout = QVBoxLayout(central)
        self.main_layout.setContentsMargins(20, 20, 20, 20)
        self.main_layout.setSpacing(20)

        # Header Section
        header = QFrame()
        header.setFixedHeight(100)
        header.setStyleSheet(f"background: {COLOR_CARD}; border: 1px solid {COLOR_CYAN}22; border-radius: 15px;")
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(25, 0, 25, 0)
        
        self.title = QLabel("CPU-PSNAP // SYSTEM MONITOR")
        self.title.setFont(QFont("Consolas", 24, QFont.Bold))
        self.title.setStyleSheet(f"color: {COLOR_CYAN}; letter-spacing: 4px; border: none;")
        h_layout.addWidget(self.title)
        
        self.fps_lbl = QLabel("FPS: 0")
        self.fps_lbl.setStyleSheet(f"color: {COLOR_YELLOW}; font-family: Consolas; font-size: 18px; font-weight: bold; margin-left: 40px; border: 1px solid {COLOR_YELLOW}44; padding: 5px 15px; border-radius: 5px;")
        h_layout.addWidget(self.fps_lbl)
        h_layout.addStretch()
        
        self.tab_btns = []
        tab_names = ["OVERVIEW", "HISTORY", "PROCESSOR", "GRAPHICS", "MEMORY", "PROCESSES", "SETTINGS"]
        for name in tab_names:
            btn = QPushButton(name)
            btn.setCheckable(True)
            btn.setFixedSize(110, 40)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setStyleSheet(f"""
                QPushButton {{ 
                    background: transparent; 
                    color: {COLOR_TEXT}aa; 
                    border: 1px solid {COLOR_CYAN}22; 
                    border-radius: 8px;
                    font-size: 9px; 
                    font-weight: bold;
                }} 
                QPushButton:hover {{
                    background: {COLOR_CYAN}11;
                    border: 1px solid {COLOR_CYAN}55;
                }}
                QPushButton:checked {{ 
                    background: {COLOR_CYAN}; 
                    color: {COLOR_BG}; 
                }}
            """)
            btn.clicked.connect(self.switch_tab)
            h_layout.addWidget(btn)
            self.tab_btns.append(btn)
        self.tab_btns[0].setChecked(True)
        
        mini_btn = QPushButton("WIDGET")
        mini_btn.setFixedSize(80, 40)
        mini_btn.setStyleSheet(f"""
            background: {COLOR_MAGENTA}22; 
            color: {COLOR_MAGENTA}; 
            border: 1px solid {COLOR_MAGENTA}; 
            border-radius: 8px;
            font-size: 10px;
            font-weight: bold;
        """)
        mini_btn.clicked.connect(self.toggle_mini_mode)
        h_layout.addWidget(mini_btn)
        self.main_layout.addWidget(header)

        # Content Section
        self.stack = QStackedWidget()
        self.main_layout.addWidget(self.stack)
        
        self.pages = {}
        for name in tab_names:
            page = QWidget()
            layout = QVBoxLayout(page)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(20)
            self.stack.addWidget(page)
            self.pages[name] = layout

        self._init_overview()
        self._init_history()
        self._init_processor()
        self._init_graphics()
        self._init_memory()
        self._init_processes()
        self._init_settings()

    def _init_overview(self):
        layout = self.pages["OVERVIEW"]
        gauge_row = QHBoxLayout()
        self.cpu_gauge = CircularGauge("CPU LOAD", COLOR_CYAN)
        self.ram_gauge = CircularGauge("RAM LOAD", COLOR_MAGENTA)
        self.gpu_gauge = CircularGauge("GPU LOAD", COLOR_RED)
        gauge_row.addWidget(self.cpu_gauge)
        gauge_row.addWidget(self.ram_gauge)
        gauge_row.addWidget(self.gpu_gauge)
        layout.addLayout(gauge_row)
        
        self.info_card = ModernCard("System Identity", COLOR_CYAN)
        self.hw_info = QLabel("SCANNING SYSTEM...")
        self.hw_info.setStyleSheet(f"color: {COLOR_TEXT}; font-family: Consolas; font-size: 15px; line-height: 1.5;")
        self.info_card.layout.addWidget(self.hw_info)
        layout.addWidget(self.info_card)
        
        self.alert_card = ModernCard("Security Alerts", COLOR_RED)
        self.alert_box = QLabel("SYSTEM SECURE")
        self.alert_box.setStyleSheet(f"color: {COLOR_GREEN}; font-family: Consolas; font-size: 16px; font-weight: bold;")
        self.alert_card.layout.addWidget(self.alert_box)
        layout.addWidget(self.alert_card)

    def _init_history(self):
        layout = self.pages["HISTORY"]
        self.cpu_graph = HistoryGraph("CPU USAGE HISTORY (%)", COLOR_CYAN)
        self.ram_graph = HistoryGraph("RAM USAGE HISTORY (%)", COLOR_MAGENTA)
        self.gpu_graph = HistoryGraph("GPU USAGE HISTORY (%)", COLOR_RED)
        
        layout.addWidget(self.cpu_graph)
        layout.addWidget(self.ram_graph)
        layout.addWidget(self.gpu_graph)

    def _init_processor(self):
        layout = self.pages["PROCESSOR"]
        card = ModernCard("Processor Details", COLOR_CYAN)
        self.proc_details = QLabel("STREAMING...")
        self.proc_details.setStyleSheet(f"color: {COLOR_TEXT}; font-family: Consolas; font-size: 18px; line-height: 1.8;")
        card.layout.addWidget(self.proc_details)
        layout.addWidget(card)
        layout.addStretch()

    def _init_graphics(self):
        layout = self.pages["GRAPHICS"]
        card = ModernCard("Graphics Engine", COLOR_RED)
        self.gpu_details = QLabel("STREAMING...")
        self.gpu_details.setStyleSheet(f"color: {COLOR_TEXT}; font-family: Consolas; font-size: 18px; line-height: 1.8;")
        card.layout.addWidget(self.gpu_details)
        layout.addWidget(card)
        layout.addStretch()

    def _init_memory(self):
        layout = self.pages["MEMORY"]
        card = ModernCard("Memory Matrix", COLOR_MAGENTA)
        self.mem_details = QLabel("STREAMING...")
        self.mem_details.setStyleSheet(f"color: {COLOR_TEXT}; font-family: Consolas; font-size: 18px; line-height: 1.8;")
        card.layout.addWidget(self.mem_details)
        layout.addWidget(card)
        layout.addStretch()

    def _init_processes(self):
        layout = self.pages["PROCESSES"]
        card = ModernCard("Active Processes", COLOR_CYAN)
        self.proc_table = QTableWidget(0, 4)
        self.proc_table.setHorizontalHeaderLabels(["NAME", "PID", "CPU %", "RAM (MB)"])
        self.proc_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.proc_table.setShowGrid(False)
        self.proc_table.setAlternatingRowColors(True)
        self.proc_table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.proc_table.customContextMenuRequested.connect(self.show_proc_menu)
        self.proc_table.setStyleSheet(f"""
            QTableWidget {{ 
                background: transparent; 
                color: {COLOR_TEXT}; 
                border: none;
                gridline-color: transparent;
            }} 
            QTableWidget::item {{ padding: 10px; }}
            QHeaderView::section {{ 
                background: #161B22; 
                color: {COLOR_CYAN}; 
                border: none;
                font-weight: bold;
                padding: 10px;
            }}
        """)
        card.layout.addWidget(self.proc_table)
        layout.addWidget(card)

    def _init_settings(self):
        layout = self.pages["SETTINGS"]
        card = ModernCard("Configuration Panel", COLOR_YELLOW)
        
        # CPU Temp Threshold
        layout.addWidget(QLabel("CPU TEMP ALERT THRESHOLD (C)"))
        self.cpu_temp_slider = QSlider(Qt.Horizontal)
        self.cpu_temp_slider.setRange(50, 100)
        self.cpu_temp_slider.setValue(self.monitor.thresholds['cpu_temp'])
        self.cpu_temp_lbl = QLabel(f"{self.cpu_temp_slider.value()} C")
        self.cpu_temp_slider.valueChanged.connect(lambda v: [self.cpu_temp_lbl.setText(f"{v} C"), self.update_thresholds()])
        row1 = QHBoxLayout()
        row1.addWidget(self.cpu_temp_slider); row1.addWidget(self.cpu_temp_lbl)
        card.layout.addLayout(row1)
        
        # RAM Usage Threshold
        layout.addWidget(QLabel("RAM USAGE ALERT THRESHOLD (%)"))
        self.ram_usage_slider = QSlider(Qt.Horizontal)
        self.ram_usage_slider.setRange(50, 99)
        self.ram_usage_slider.setValue(self.monitor.thresholds['ram_usage'])
        self.ram_usage_lbl = QLabel(f"{self.ram_usage_slider.value()} %")
        self.ram_usage_slider.valueChanged.connect(lambda v: [self.ram_usage_lbl.setText(f"{v} %"), self.update_thresholds()])
        row2 = QHBoxLayout()
        row2.addWidget(self.ram_usage_slider); row2.addWidget(self.ram_usage_lbl)
        card.layout.addLayout(row2)
        
        # Update Frequency
        layout.addWidget(QLabel("UPDATE FREQUENCY (HZ)"))
        self.freq_slider = QSlider(Qt.Horizontal)
        self.freq_slider.setRange(1, 20)
        self.freq_slider.setValue(10)
        self.freq_lbl = QLabel(f"{self.freq_slider.value()} Hz")
        self.freq_slider.valueChanged.connect(self.update_freq)
        row3 = QHBoxLayout()
        row3.addWidget(self.freq_slider); row3.addWidget(self.freq_lbl)
        card.layout.addLayout(row3)
        
        layout.addWidget(card)
        layout.addStretch()

    def update_thresholds(self):
        self.monitor.thresholds['cpu_temp'] = self.cpu_temp_slider.value()
        self.monitor.thresholds['ram_usage'] = self.ram_usage_slider.value()

    def update_freq(self, val):
        self.freq_lbl.setText(f"{val} Hz")
        self.worker.interval = 1.0 / val

    def show_proc_menu(self, pos):
        item = self.proc_table.itemAt(pos)
        if not item: return
        row = item.row()
        pid = int(self.proc_table.item(row, 1).text())
        name = self.proc_table.item(row, 0).text()
        
        menu = QMenu(self)
        kill_act = menu.addAction("TERMINATE PROCESS")
        search_act = menu.addAction("SEARCH ONLINE")
        loc_act = menu.addAction("OPEN FILE LOCATION")
        
        action = menu.exec(self.proc_table.viewport().mapToGlobal(pos))
        if action == kill_act:
            try: psutil.Process(pid).terminate()
            except: pass
        elif action == search_act:
            webbrowser.open(f"https://www.google.com/search?q={name}+process")
        elif action == loc_act:
            try:
                path = psutil.Process(pid).exe()
                os.startfile(os.path.dirname(path))
            except: pass

    def switch_tab(self):
        btn = self.sender()
        target_idx = self.tab_btns.index(btn)
        if target_idx == self.stack.currentIndex(): return
        
        for b in self.tab_btns: b.setChecked(False)
        btn.setChecked(True)
        
        # Fade animation
        self.anim = QPropertyAnimation(self.stack, b"windowOpacity")
        self.anim.setDuration(300)
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(1.0)
        self.anim.setEasingCurve(QEasingCurve.InOutQuad)
        
        self.stack.setCurrentIndex(target_idx)
        self.anim.start()

    def toggle_mini_mode(self):
        if self.mini_widget.isVisible(): self.mini_widget.hide(); self.show()
        else: self.hide(); self.mini_widget.show()

    def handle_stats(self, stats):
        has_alerts = len(stats['alerts']) > 0
        
        if self.mini_widget.isVisible():
            self.mini_widget.fps_lbl.setText(f"FPS: {int(stats['fps'])}")
            self.mini_widget.cpu_lbl.setText(f"CPU: {stats['cpu']['usage']:.1f}%")
            self.mini_widget.ram_lbl.setText(f"RAM: {stats['ram']['percent']:.1f}%")
            gpu_load = stats['gpus'][0]['load'] if stats['gpus'] else 0
            self.mini_widget.gpu_lbl.setText(f"GPU: {gpu_load:.1f}%")
            self.mini_widget.set_alert(stats['alerts'])
            return

        # Visual Alert Flashing
        if has_alerts and self.alert_flash:
            self.alert_box.setText(" !!! ".join(stats['alerts']))
            self.alert_box.setStyleSheet(f"color: {COLOR_RED}; font-family: Consolas; font-size: 16px; font-weight: bold;")
            self.alert_card.setStyleSheet(f"background-color: {COLOR_RED}33; border: 2px solid {COLOR_RED}; border-radius: 12px;")
        else:
            self.alert_box.setText("SYSTEM SECURE" if not has_alerts else " !!! ".join(stats['alerts']))
            self.alert_box.setStyleSheet(f"color: {COLOR_GREEN if not has_alerts else COLOR_RED}; font-family: Consolas; font-size: 16px; font-weight: bold;")
            self.alert_card.setStyleSheet(f"background-color: {COLOR_CARD}; border: 1px solid {COLOR_RED if has_alerts else COLOR_CYAN}33; border-radius: 12px;")

        self.fps_lbl.setText(f"FPS: {int(stats['fps'])}")
        self.cpu_gauge.setValue(stats['cpu']['usage'], is_alert=(stats['cpu']['temp'] > self.monitor.thresholds['cpu_temp']))
        self.ram_gauge.setValue(stats['ram']['percent'], is_alert=(stats['ram']['percent'] > self.monitor.thresholds['ram_usage']))
        
        gpu_load = stats['gpus'][0]['load'] if stats['gpus'] else 0
        gpu_temp = stats['gpus'][0]['temperature'] if stats['gpus'] else 0
        self.gpu_gauge.setValue(gpu_load, is_alert=(gpu_temp > self.monitor.thresholds['gpu_temp']))
        
        # Update Graphs
        self.cpu_graph.setData(stats['history']['cpu'])
        self.ram_graph.setData(stats['history']['ram'])
        self.gpu_graph.setData(stats['history']['gpu'])
        
        # Overview Info
        id_info = f"PROCESSOR: {stats['identity']['cpu_name']}\nOS PLATFORM: {stats['identity']['os_version']}\n"
        for drv in stats['identity']['driver_info']: id_info += f"GRAPHICS DRIVER: {drv}\n"
        self.hw_info.setText(id_info)
        
        # Tab Specific Updates
        curr_idx = self.stack.currentIndex()
        if curr_idx == 2: # Processor
            cpu = stats['cpu']
            self.proc_details.setText(f"BRAND: {cpu['brand']}\nCORES: {cpu['cores_physical']} Physical / {cpu['cores_logical']} Logical\nCLOCK: {cpu['freq_current']:.0f} MHz\nUSAGE: {cpu['usage']:.1f}%\nTEMPERATURE: {cpu['temp']}C")
        elif curr_idx == 3: # Graphics
            gpu_text = ""
            for gpu in stats['gpus']:
                gpu_text += f"NAME: {gpu['name']}\nLOAD: {gpu['load']:.1f}%\nTEMP: {gpu['temperature']}C\nVRAM: {gpu['memory_used']:.0f} / {gpu['memory_total']:.0f} MB\n\n"
            self.gpu_details.setText(gpu_text)
        elif curr_idx == 4: # Memory
            ram = stats['ram']
            self.mem_details.setText(f"TOTAL CAPACITY: {ram['total']:.2f} GB\nUSED CAPACITY: {ram['used']:.2f} GB\nUSAGE PERCENT: {ram['percent']:.1f}%")
        elif curr_idx == 5: # Processes
            self.proc_table.setRowCount(len(stats['processes']))
            for i, proc in enumerate(stats['processes']):
                self.proc_table.setItem(i, 0, QTableWidgetItem(proc['name'].upper()))
                self.proc_table.setItem(i, 1, QTableWidgetItem(str(proc['pid'])))
                self.proc_table.setItem(i, 2, QTableWidgetItem(f"{proc['cpu']:.1f}%"))
                self.proc_table.setItem(i, 3, QTableWidgetItem(f"{int(proc['mem'])}"))

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = CPUPsnapUltra()
    window.show()
    sys.exit(app.exec())
