import sys
import os
import json
import logging
from PyQt6.QtCore import Qt, QUrl, QObject, pyqtSlot, pyqtSignal, QPoint, QSize, QTimer
from PyQt6.QtWidgets import QApplication, QMainWindow, QSizeGrip
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEngineSettings
from PyQt6.QtWebChannel import QWebChannel
from database import Database

def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)

class SplashScreen(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        self.browser = QWebEngineView()
        self.setCentralWidget(self.browser)
        
        # Transparent background for the webview itself
        self.browser.page().setBackgroundColor(Qt.GlobalColor.transparent)
        
        path = resource_path("splash.html")
        self.browser.setUrl(QUrl.fromLocalFile(path))
        
        self.resize(500, 400)
        
        # Center splash screen
        screen = QApplication.primaryScreen().availableGeometry()
        x = (screen.width() - self.width()) // 2
        y = (screen.height() - self.height()) // 2
        self.move(x, y)

class Bridge(QObject):
    tasks_updated = pyqtSignal()

    def __init__(self, main_window, db):
        super().__init__()
        self.main_window = main_window
        self.db = db

    @pyqtSlot(result=str)
    def getTasks(self):
        return json.dumps(self.db.get_tasks())

    @pyqtSlot(str)
    def addTask(self, task_json):
        print(f"Adding task: {task_json}")
        task = json.loads(task_json)
        self.db.add_task(task)
        self.tasks_updated.emit()

    @pyqtSlot(int)
    def toggleTask(self, task_id):
        self.db.toggle_task(task_id)
        self.tasks_updated.emit()

    @pyqtSlot(int)
    def deleteTask(self, task_id):
        self.db.delete_task(task_id)
        self.tasks_updated.emit()

    @pyqtSlot()
    def closeApp(self):
        print("Closing application...")
        QApplication.quit()

    @pyqtSlot()
    def minimizeApp(self):
        print("Minimizing...")
        self.main_window.showMinimized()

    @pyqtSlot()
    def maximizeApp(self):
        print("Maximizing/Restoring...")
        if self.main_window.isMaximized():
            self.main_window.showNormal()
        else:
            self.main_window.showMaximized()

    @pyqtSlot()
    def startDrag(self):
        if self.main_window.windowHandle():
            self.main_window.windowHandle().startSystemMove()
        else:
            print("Warning: Window handle not available for dragging")

    @pyqtSlot(result=str)
    def getAssignees(self):
        return json.dumps(self.db.get_assignees())

    @pyqtSlot(str)
    def addAssignee(self, name):
        self.db.add_assignee(name)
        self.tasks_updated.emit()

    @pyqtSlot(str)
    def deleteAssignee(self, name):
        self.db.delete_assignee(name)
        self.tasks_updated.emit()
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window | Qt.WindowType.NoDropShadowWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # Paths for bundling
        # Assets go in _MEIPASS (via resource_path)
        # Data (DB) goes in the EXE directory (not _MEIPASS)
        self.assets_dir = resource_path("")
        self.data_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
        
        db_path = os.path.join(self.data_dir, "tasks.db")
        self.db = Database(db_path)
        self.browser = QWebEngineView()
        
        # Add a small padding to allow the QMainWindow to catch edge events for resizing
        from PyQt6.QtWidgets import QWidget, QVBoxLayout
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(1, 1, 1, 1) # Tiny margin for resize detection
        layout.setSpacing(0)
        layout.addWidget(self.browser)
        self.setCentralWidget(container)

        self.bridge = Bridge(self, self.db)
        self.channel = QWebChannel()
        self.channel.registerObject("bridge", self.bridge)
        self.browser.page().setWebChannel(self.channel)

        # Enable local file access
        self.browser.settings().setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True)
        self.browser.settings().setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True)

        # Load the HTML file from assets
        path = resource_path("test.html")
        self.browser.setUrl(QUrl.fromLocalFile(path))

        self.resize(1100, 750)
        
        # Resizing logic (simple approach)
        self.setMouseTracking(True)
        self.resizing = False
        self.edge_margin = 10

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_pos = event.globalPosition().toPoint()
            # Determine if we are on an edge for resizing
            self.resize_edge = self.get_resize_edge(event.pos())
            if self.resize_edge:
                self.resizing = True
            else:
                # If not resizing, movement is handled by the bridge.startDrag in JS
                pass
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        # Update cursor shape based on position
        if not self.resizing:
            edge = self.get_resize_edge(event.pos())
            if edge == "left" or edge == "right":
                self.setCursor(Qt.CursorShape.SizeHorCursor)
            elif edge == "top" or edge == "bottom":
                self.setCursor(Qt.CursorShape.SizeVerCursor)
            elif edge in ["topleft", "bottomright"]:
                self.setCursor(Qt.CursorShape.SizeFDiagCursor)
            elif edge in ["topright", "bottomleft"]:
                self.setCursor(Qt.CursorShape.SizeBDiagCursor)
            else:
                self.setCursor(Qt.CursorShape.ArrowCursor)
        
        if self.resizing:
            handle = self.windowHandle()
            if handle:
                handle.startSystemResize(self.resize_edge_to_qt(self.resize_edge))
                self.resizing = False # startSystemResize takes over
            else:
                self.resizing = False
        super().mouseMoveEvent(event)

    def get_resize_edge(self, pos):
        w = self.width()
        h = self.height()
        m = self.edge_margin
        
        left = pos.x() < m
        right = pos.x() > w - m
        top = pos.y() < m
        bottom = pos.y() > h - m
        
        if top and left: return "topleft"
        if top and right: return "topright"
        if bottom and left: return "bottomleft"
        if bottom and right: return "bottomright"
        if left: return "left"
        if right: return "right"
        if top: return "top"
        if bottom: return "bottom"
        return None

    def resize_edge_to_qt(self, edge):
        mapping = {
            "top": Qt.Edge.TopEdge,
            "bottom": Qt.Edge.BottomEdge,
            "left": Qt.Edge.LeftEdge,
            "right": Qt.Edge.RightEdge,
            "topleft": Qt.Edge.TopEdge | Qt.Edge.LeftEdge,
            "topright": Qt.Edge.TopEdge | Qt.Edge.RightEdge,
            "bottomleft": Qt.Edge.BottomEdge | Qt.Edge.LeftEdge,
            "bottomright": Qt.Edge.BottomEdge | Qt.Edge.RightEdge,
        }
        return mapping.get(edge, Qt.Edge(0))

if __name__ == "__main__":
    # Enable remote debugging for the webengine
    os.environ["QTWEBENGINE_REMOTE_DEBUGGING"] = "9222"
    
    app = QApplication(sys.argv)
    
    # Show Splash
    splash = SplashScreen()
    splash.show()
    
    # Initialize Main Window (don't show yet)
    main_window = MainWindow()
    
    def launch_main():
        splash.close()
        main_window.show()
        
    # Launch main window after 3 seconds
    QTimer.singleShot(3000, launch_main)
    
    sys.exit(app.exec())
