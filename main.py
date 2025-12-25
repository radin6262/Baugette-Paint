import sys
import random
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                               QHBoxLayout, QPushButton, QColorDialog, QSlider, 
                               QLabel, QFileDialog, QFrame, QInputDialog, QScrollArea)
from PyQt5.QtGui import QPainter, QPen, QPixmap, QColor, QFont, QImage, QPalette
from PyQt5.QtCore import Qt, QPoint, QRect

# --- QSS STYLESHEET ---
BAQUETTE_STYLE = """
QMainWindow { background-color: #1a1a1a; }
QFrame#Sidebar {
    background-color: #262626;
    border-right: 2px solid #d4a373;
    min-width: 160px;
}
QLabel { color: #faedcd; font-weight: bold; font-size: 11px; margin-top: 10px; }
QPushButton {
    background-color: #333333; color: #ffffff; border: 1px solid #555555;
    border-radius: 4px; padding: 10px; margin: 2px;
}
QPushButton:hover { background-color: #d4a373; color: #000000; }
QPushButton:checked { background-color: #d4a373; color: #000000; font-weight: bold; border: 1px solid white; }
QSlider::handle:horizontal { background: #d4a373; border-radius: 7px; width: 14px; height: 14px; }
"""

class Canvas(QWidget):
    def __init__(self):
        super().__init__()
        # Optimized size for performance
        self.setFixedSize(1200, 1200)
        self.image = QPixmap(self.size())
        self.image.fill(Qt.white)
        
        self.tool = "brush"
        self.brush_size = 10
        self.brush_color = QColor("#000000")
        self.drawing = False
        self.start_point = QPoint()
        self.current_point = QPoint()
        self.history = [] 

    def save_state(self):
        if len(self.history) > 30: self.history.pop(0)
        self.history.append(self.image.copy())

    def undo(self):
        if self.history:
            self.image = self.history.pop()
            self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.drawPixmap(0, 0, self.image)
        if self.drawing and self.tool in ["rect", "ellipse", "line"]:
            painter.setPen(QPen(self.brush_color, self.brush_size, Qt.DashLine))
            self.draw_preview(painter)
        painter.end()

    def draw_preview(self, painter):
        rect = QRect(self.start_point, self.current_point)
        if self.tool == "rect": painter.drawRect(rect)
        elif self.tool == "ellipse": painter.drawEllipse(rect)
        elif self.tool == "line": painter.drawLine(self.start_point, self.current_point)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.save_state()
            self.start_point = event.pos()
            self.drawing = True
            
            if self.tool == "fill":
                QApplication.setOverrideCursor(Qt.WaitCursor)
                self.flood_fill_fast(self.start_point)
                QApplication.restoreOverrideCursor()
            elif self.tool == "stamp":
                self.draw_baguette_stamp(self.start_point)
            elif self.tool == "text":
                text, ok = QInputDialog.getText(self, "Text Tool", "Enter text:")
                if ok and text:
                    p = QPainter(self.image)
                    p.setPen(self.brush_color)
                    p.setFont(QFont("Arial", self.brush_size * 2))
                    p.drawText(event.pos(), text)
                    p.end()
                    self.update()

    def mouseMoveEvent(self, event):
        self.current_point = event.pos()
        if event.buttons() & Qt.LeftButton:
            if self.tool in ["brush", "eraser"]:
                p = QPainter(self.image)
                col = Qt.white if self.tool == "eraser" else self.brush_color
                p.setPen(QPen(col, self.brush_size, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                p.drawLine(self.start_point, self.current_point)
                p.end()
                self.start_point = self.current_point
                self.update()
            elif self.tool == "spray":
                self.spray_can(self.current_point)
                self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            if self.tool in ["rect", "ellipse", "line"]:
                p = QPainter(self.image)
                p.setPen(QPen(self.brush_color, self.brush_size))
                self.draw_preview(p)
                p.end()
            self.drawing = False
            self.update()

    def flood_fill_fast(self, point):
        """Ultra-optimized Scanline Fill using raw integers"""
        img = self.image.toImage()
        w, h = img.width(), img.height()
        target_rgba = img.pixel(point.x(), point.y())
        fill_rgba = self.brush_color.rgb()
        
        if target_rgba == fill_rgba: return

        stack = [(point.x(), point.y())]
        while stack:
            x, y = stack.pop()
            while x >= 0 and img.pixel(x, y) == target_rgba:
                x -= 1
            x += 1
            s_up = s_down = False
            while x < w and img.pixel(x, y) == target_rgba:
                img.setPixel(x, y, fill_rgba)
                if y > 0:
                    if not s_up and img.pixel(x, y-1) == target_rgba:
                        stack.append((x, y-1)); s_up = True
                    elif s_up and img.pixel(x, y-1) != target_rgba: s_up = False
                if y < h-1:
                    if not s_down and img.pixel(x, y+1) == target_rgba:
                        stack.append((x, y+1)); s_down = True
                    elif s_down and img.pixel(x, y+1) != target_rgba: s_down = False
                x += 1
        self.image = QPixmap.fromImage(img)
        self.update()

    def draw_baguette_stamp(self, point):
        p = QPainter(self.image)
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(QColor("#D4A373"))
        p.setPen(QPen(QColor("#8B4513"), 2))
        p.drawRoundedRect(point.x()-40, point.y()-15, 80, 30, 15, 15)
        p.setPen(QColor("#8B4513"))
        for i in range(-20, 30, 20):
            p.drawLine(point.x()+i, point.y()-10, point.x()+i-10, point.y()+10)
        p.end()
        self.update()

    def spray_can(self, point):
        p = QPainter(self.image)
        p.setPen(self.brush_color)
        for _ in range(30):
            xo = random.randint(-self.brush_size*2, self.brush_size*2)
            yo = random.randint(-self.brush_size*2, self.brush_size*2)
            p.drawPoint(point.x() + xo, point.y() + yo)
        p.end()

class BaguettePaint(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Baguette-Paint Ultra (PyQt5)")
        self.setStyleSheet(BAQUETTE_STYLE)
        
        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.canvas = Canvas()
        self.scroll = QScrollArea()
        self.scroll.setWidget(self.canvas)
        self.scroll.setBackgroundRole(QPalette.Dark)
        
        self.sidebar = QFrame(); self.sidebar.setObjectName("Sidebar")
        self.side_layout = QVBoxLayout(self.sidebar)
        
        self.tool_widgets = {} 
        self.setup_ui()
        
        layout.addWidget(self.sidebar)
        layout.addWidget(self.scroll, 1)
        self.set_tool("brush")

    def setup_ui(self):
        self.side_layout.addWidget(QLabel("Tools"))
        tools = [("🖌 Brush", "brush"), ("🧽 Eraser", "eraser"), ("🪣 Fill", "fill"), 
                 ("💨 Spray", "spray"), ("⬜ Rect", "rect"), ("⭕ Circle", "ellipse"), 
                 ("📏 Line", "line"), ("🥖 Stamp", "stamp"), ("T Text", "text")]
        
        for name, tid in tools:
            btn = QPushButton(name); btn.setCheckable(True)
            btn.clicked.connect(lambda chk, t=tid: self.set_tool(t))
            self.side_layout.addWidget(btn)
            self.tool_widgets[tid] = btn

        self.side_layout.addWidget(QLabel("Size"))
        slider = QSlider(Qt.Horizontal); slider.setRange(1, 150); slider.setValue(10)
        slider.valueChanged.connect(lambda v: setattr(self.canvas, 'brush_size', v))
        self.side_layout.addWidget(slider)
        self.side_layout.addStretch()

        color_btn = QPushButton("🎨 Color"); color_btn.clicked.connect(self.pick_color)
        self.side_layout.addWidget(color_btn)
        undo_btn = QPushButton("↩ Undo"); undo_btn.clicked.connect(self.canvas.undo)
        self.side_layout.addWidget(undo_btn)
        save_btn = QPushButton("💾 Save"); save_btn.clicked.connect(self.save_art)
        self.side_layout.addWidget(save_btn)

    def set_tool(self, tid):
        self.canvas.tool = tid
        for t_id, btn in self.tool_widgets.items(): btn.setChecked(t_id == tid)

    def pick_color(self):
        c = QColorDialog.getColor(self.canvas.brush_color)
        if c.isValid(): self.canvas.brush_color = c
    
    def save_art(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save Art", "", "PNG Files (*.png)")
        if path: self.canvas.image.save(path)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = BaguettePaint()
    window.showMaximized()
    sys.exit(app.exec_())