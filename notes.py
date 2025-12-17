import sys
import json
import os
from datetime import datetime
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLineEdit, QPushButton, QListWidget, QListWidgetItem,
    QComboBox, QCheckBox, QLabel, QFrame, QSizePolicy
)
from PyQt6.QtCore import (
    Qt, QSize, QTimer, pyqtSignal, QPoint, QRect
)
from PyQt6.QtGui import (
    QFont, QColor, QPalette, QLinearGradient, QBrush,
    QPainter, QPen, QCursor
)

# 数据存储路径
DATA_FILE = "todo_data.json"
# 调整大小的边缘宽度
RESIZE_MARGIN = 8

class TodoItemWidget(QWidget):
    """代办事项项组件"""
    status_changed = pyqtSignal()  # 状态改变信号
    delete_clicked = pyqtSignal(str)  # 删除点击信号

    def __init__(self, text, is_completed=False, repeat="不重复", item_id=None, parent=None):
        super().__init__(parent)
        self.item_id = item_id or datetime.now().strftime("%Y%m%d%H%M%S%f")
        self.is_completed = is_completed
        self.repeat = repeat
        
        # 主布局
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(12, 10, 12, 10)
        main_layout.setSpacing(12)
        
        # 完成复选框
        self.checkbox = QCheckBox()
        self.checkbox.setChecked(is_completed)
        self.checkbox.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.checkbox.setStyleSheet("""
            QCheckBox {
                width: 22px;
                height: 22px;
                margin: 0;
            }
            QCheckBox::indicator {
                width: 22px;
                height: 22px;
                border-radius: 11px;
                border: 2px solid #2196F3;
                background-color: white;
                transition: all 0.2s ease;
            }
            QCheckBox::indicator:hover {
                border-color: #42A5F5;
                background-color: #f0f8ff;
            }
            QCheckBox::indicator:checked {
                background-color: #2196F3;
                border-color: #2196F3;
            }
            QCheckBox::indicator:checked::after {
                content: "✓";
                color: white;
                font-size: 14px;
                font-weight: bold;
                position: absolute;
                top: 1px;
                left: 5px;
            }
        """)
        self.checkbox.stateChanged.connect(self.on_checkbox_changed)
        
        # 事项文本
        self.text_label = QLabel(text)
        self.text_label.setFont(QFont("Microsoft YaHei", 11))
        self.text_label.setMinimumHeight(24)
        if is_completed:
            self.text_label.setStyleSheet("""
                QLabel {
                    color: #888888;
                    text-decoration: line-through;
                    background-color: transparent;
                }
            """)
        else:
            self.text_label.setStyleSheet("""
                QLabel {
                    color: #2d3748;
                    background-color: transparent;
                }
            """)
        self.text_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        
        # 重复标签
        self.repeat_label = QLabel(f" {repeat} ")
        self.repeat_label.setFont(QFont("Microsoft YaHei", 9))
        self.repeat_label.setStyleSheet("""
            QLabel {
                color: #4a5568;
                background-color: #e8f4f8;
                padding: 3px 10px;
                border-radius: 12px;
                border: 1px solid #dee2e6;
            }
        """)
        self.repeat_label.setMinimumWidth(60)
        self.repeat_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        # 删除按钮
        self.delete_btn = QPushButton("×")
        self.delete_btn.setFixedSize(26, 26)
        self.delete_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.delete_btn.setStyleSheet("""
            QPushButton {
                background-color: #f56565;
                color: white;
                border: none;
                border-radius: 13px;
                font-size: 15px;
                font-weight: bold;
                font-family: Arial;
            }
            QPushButton:hover {
                background-color: #fc8181;
                transform: scale(1.05);
            }
            QPushButton:pressed {
                background-color: #e53e3e;
                transform: scale(0.95);
            }
        """)
        self.delete_btn.clicked.connect(lambda: self.delete_clicked.emit(self.item_id))
        
        # 添加组件到布局
        main_layout.addWidget(self.checkbox)
        main_layout.addWidget(self.text_label)
        main_layout.addWidget(self.repeat_label)
        main_layout.addWidget(self.delete_btn)
        
        self.setLayout(main_layout)
        self.setStyleSheet("""
            QWidget {
                background-color: white;
                border-radius: 12px;
            }
            QWidget:hover {
                background-color: #f8f9fa;
            }
        """)
    
    def on_checkbox_changed(self, state):
        """复选框状态改变 - 触发信号"""
        self.is_completed = state == Qt.CheckState.Checked.value
        if self.is_completed:
            self.text_label.setStyleSheet("""
                QLabel {
                    color: #888888;
                    text-decoration: line-through;
                    background-color: transparent;
                }
            """)
        else:
            self.text_label.setStyleSheet("""
                QLabel {
                    color: #2d3748;
                    background-color: transparent;
                }
            """)
        # 触发状态改变信号（核心：通知主窗口更新统计+保存）
        self.status_changed.emit()

class TodoMainWindow(QMainWindow):
    """主窗口 - 完整功能版"""
    def __init__(self):
        super().__init__()
        self.todo_items = []
        
        # 窗口交互变量
        self._is_dragging = False          # 是否在移动窗口
        self._is_resizing = False          # 是否在调整大小
        self._drag_start_pos = QPoint()    # 移动起始位置
        self._resize_start_pos = QPoint()  # 调整大小起始位置
        self._resize_direction = None      # 调整大小的方向
        
        self.init_ui()
        self.load_todo_data()
        
        # 定时保存
        self.save_timer = QTimer()
        self.save_timer.setInterval(30000)
        self.save_timer.timeout.connect(self.save_todo_data)
        self.save_timer.start()
    
    def init_ui(self):
        """初始化界面"""
        # 窗口设置
        self.setWindowTitle("桌面代办事项")
        self.setMinimumSize(450, 500)
        self.resize(500, 600)
        self.setWindowFlags(
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowMinimizeButtonHint
        )
        
        # 渐变背景
        self.set_gradient_background()
        
        # 中心部件
        central_widget = QWidget()
        central_widget.setStyleSheet("background-color: transparent;")
        self.setCentralWidget(central_widget)
        
        # 主布局
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)
        
        # 标题栏
        title_bar = QWidget()
        title_bar.setFixedHeight(50)
        title_bar.setStyleSheet("background-color: transparent;")
        title_layout = QHBoxLayout(title_bar)
        title_layout.setContentsMargins(0, 0, 0, 0)
        title_layout.setSpacing(15)
        
        # 标题文字
        title_label = QLabel("📋 桌面代办事项")
        title_label.setFont(QFont("Microsoft YaHei", 18, QFont.Weight.Bold))
        title_label.setStyleSheet("color: #2196F3;")
        
        # 置顶按钮（修复文本）
        self.top_btn = QPushButton("📌 已置顶")
        self.top_btn.setCheckable(True)
        self.top_btn.setChecked(True)
        self.top_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.top_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                border-radius: 18px;
                padding: 6px 12px;
                font-size: 12px;
                font-family: Microsoft YaHei;
            }
            QPushButton:checked {
                background-color: #1976D2;
            }
            QPushButton:unchecked {
                background-color: #718096;
            }
            QPushButton:hover {
                padding: 6px 14px;
            }
        """)
        self.top_btn.clicked.connect(self.toggle_top)
        
        title_layout.addWidget(title_label)
        title_layout.addStretch()
        title_layout.addWidget(self.top_btn)
        main_layout.addWidget(title_bar)
        
        # 分割线
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("""
            QFrame {
                background-color: #e0e0e0;
                height: 2px;
                border-radius: 1px;
            }
        """)
        main_layout.addWidget(line)
        
        # 添加事项区域
        add_widget = QWidget()
        add_widget.setStyleSheet("""
            QWidget {
                background-color: white;
                border-radius: 15px;
                padding: 15px;
                box-shadow: 0 2px 8px rgba(0,0,0,0.08);
            }
        """)
        add_layout = QVBoxLayout(add_widget)
        add_layout.setContentsMargins(0, 0, 0, 0)
        add_layout.setSpacing(12)
        
        # 输入行
        input_layout = QHBoxLayout()
        input_layout.setSpacing(10)
        
        self.todo_input = QLineEdit()
        self.todo_input.setPlaceholderText("请输入代办事项...")
        self.todo_input.setCursor(QCursor(Qt.CursorShape.IBeamCursor))
        self.todo_input.setStyleSheet("""
            QLineEdit {
                padding: 12px 18px;
                border: 2px solid #e8f4f8;
                border-radius: 22px;
                font-size: 13px;
                font-family: Microsoft YaHei;
                background-color: white;
                color: #2d3748;
            }
            QLineEdit:focus {
                border-color: #2196F3;
                outline: none;
                box-shadow: 0 0 0 3px rgba(33, 150, 243, 0.1);
            }
            QLineEdit::placeholder {
                color: #a0aec0;
            }
        """)
        
        # 重复选择
        self.repeat_combo = QComboBox()
        self.repeat_combo.addItems(["不重复", "每日", "每周", "每月"])
        self.repeat_combo.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.repeat_combo.setStyleSheet("""
            QComboBox {
                padding: 10px 15px;
                border: 2px solid #e8f4f8;
                border-radius: 22px;
                font-size: 12px;
                font-family: Microsoft YaHei;
                background-color: white;
                color: #2d3748;
                min-width: 90px;
            }
            QComboBox:focus {
                border-color: #2196F3;
                outline: none;
                box-shadow: 0 0 0 3px rgba(33, 150, 243, 0.1);
            }
            QComboBox::drop-down {
                border: none;
                width: 30px;
            }
            QComboBox::down-arrow {
                image: none;
                content: "▼";
                font-size: 8px;
                color: #718096;
            }
            QComboBox QAbstractItemView {
                border: 2px solid #e8f4f8;
                border-radius: 10px;
                padding: 5px;
                background-color: white;
                selection-background-color: #e8f4f8;
                selection-color: #2196F3;
            }
        """)
        
        # 添加按钮
        add_btn = QPushButton("添加")
        add_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        add_btn.setStyleSheet("""
            QPushButton {
                background-color: #48bb78;
                color: white;
                border: none;
                border-radius: 22px;
                padding: 12px 24px;
                font-size: 13px;
                font-weight: bold;
                font-family: Microsoft YaHei;
            }
            QPushButton:hover {
                background-color: #68d391;
                padding: 12px 26px;
            }
            QPushButton:pressed {
                background-color: #38a169;
                padding: 12px 22px;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                padding: 12px 24px;
            }
        """)
        add_btn.clicked.connect(self.add_todo_item)
        
        input_layout.addWidget(self.todo_input)
        input_layout.addWidget(self.repeat_combo)
        input_layout.addWidget(add_btn)
        add_layout.addLayout(input_layout)
        main_layout.addWidget(add_widget)
        
        # 事项列表
        self.todo_list = QListWidget()
        self.todo_list.setStyleSheet("""
            QListWidget {
                border: none;
                background-color: transparent;
                padding: 8px;
                spacing: 10px;
            }
            QListWidget::item {
                margin-bottom: 10px;
                padding: 0;
            }
            QListWidget::item:hover {
                background-color: transparent;
            }
            QListWidget::verticalScrollBar {
                width: 8px;
                background-color: transparent;
            }
            QListWidget::verticalScrollBar::handle {
                background-color: #e0e0e0;
                border-radius: 4px;
            }
            QListWidget::verticalScrollBar::handle:hover {
                background-color: #2196F3;
            }
        """)
        main_layout.addWidget(self.todo_list)
        
        # 底部统计（核心：确保实时更新）
        self.stats_label = QLabel("待办事项: 0 | 已完成: 0 | 总计: 0")
        self.stats_label.setFont(QFont("Microsoft YaHei", 11))
        self.stats_label.setStyleSheet("""
            QLabel {
                color: #718096;
                background-color: white;
                padding: 8px;
                border-radius: 10px;
                box-shadow: 0 2px 8px rgba(0,0,0,0.05);
            }
        """)
        self.stats_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(self.stats_label)
        
        self.update_stats()
    
    def set_gradient_background(self):
        """设置渐变背景"""
        palette = self.palette()
        gradient = QLinearGradient(0, 0, 0, self.height())
        gradient.setColorAt(0, QColor(248, 250, 252))
        gradient.setColorAt(1, QColor(240, 248, 255))
        palette.setBrush(QPalette.ColorRole.Window, QBrush(gradient))
        self.setPalette(palette)
    
    def resizeEvent(self, event):
        """窗口大小改变时更新渐变背景"""
        self.set_gradient_background()
        super().resizeEvent(event)
    
    # ========== 置顶功能（修复） ==========
    def toggle_top(self, checked):
        if checked:
            self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowStaysOnTopHint)
            self.top_btn.setText("📌 已置顶")
        else:
            self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowStaysOnTopHint)
            self.top_btn.setText("🔓 取消置顶")
        self.show()
    
    # ========== 窗口移动+调整大小 ==========
    def get_resize_direction(self, pos):
        """判断鼠标位置对应的调整方向"""
        rect = self.rect()
        left = pos.x() < RESIZE_MARGIN
        right = pos.x() > rect.width() - RESIZE_MARGIN
        top = pos.y() < RESIZE_MARGIN
        bottom = pos.y() > rect.height() - RESIZE_MARGIN

        if left and top:
            return Qt.CursorShape.SizeFDiagCursor
        elif right and bottom:
            return Qt.CursorShape.SizeFDiagCursor
        elif right and top:
            return Qt.CursorShape.SizeBDiagCursor
        elif left and bottom:
            return Qt.CursorShape.SizeBDiagCursor
        elif left:
            return Qt.CursorShape.SizeHorCursor
        elif right:
            return Qt.CursorShape.SizeHorCursor
        elif top:
            return Qt.CursorShape.SizeVerCursor
        elif bottom:
            return Qt.CursorShape.SizeVerCursor
        return None
    
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._resize_direction = self.get_resize_direction(event.pos())
            if self._resize_direction:
                self._is_resizing = True
                self._resize_start_pos = event.globalPosition().toPoint()
                self._resize_start_rect = self.frameGeometry()
            else:
                self._is_dragging = True
                self._drag_start_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
                self.setCursor(QCursor(Qt.CursorShape.ClosedHandCursor))
            event.accept()
    
    def mouseMoveEvent(self, event):
        global_pos = event.globalPosition().toPoint()
        
        if self._is_resizing and self._resize_direction:
            delta = global_pos - self._resize_start_pos
            new_rect = QRect(self._resize_start_rect)
            
            if self._resize_direction in [Qt.CursorShape.SizeFDiagCursor, Qt.CursorShape.SizeBDiagCursor]:
                if self._resize_direction == Qt.CursorShape.SizeFDiagCursor:
                    if event.pos().x() < RESIZE_MARGIN and event.pos().y() < RESIZE_MARGIN:
                        new_rect.setLeft(self._resize_start_rect.left() + delta.x())
                        new_rect.setTop(self._resize_start_rect.top() + delta.y())
                    else:
                        new_rect.setWidth(max(self.minimumWidth(), self._resize_start_rect.width() + delta.x()))
                        new_rect.setHeight(max(self.minimumHeight(), self._resize_start_rect.height() + delta.y()))
                else:
                    if event.pos().x() > self.width() - RESIZE_MARGIN and event.pos().y() < RESIZE_MARGIN:
                        new_rect.setRight(self._resize_start_rect.right() + delta.x())
                        new_rect.setTop(self._resize_start_rect.top() + delta.y())
                    else:
                        new_rect.setLeft(self._resize_start_rect.left() + delta.x())
                        new_rect.setBottom(self._resize_start_rect.bottom() + delta.y())
            elif self._resize_direction == Qt.CursorShape.SizeHorCursor:
                if event.pos().x() < RESIZE_MARGIN:
                    new_rect.setLeft(self._resize_start_rect.left() + delta.x())
                else:
                    new_rect.setWidth(max(self.minimumWidth(), self._resize_start_rect.width() + delta.x()))
            elif self._resize_direction == Qt.CursorShape.SizeVerCursor:
                if event.pos().y() < RESIZE_MARGIN:
                    new_rect.setTop(self._resize_start_rect.top() + delta.y())
                else:
                    new_rect.setHeight(max(self.minimumHeight(), self._resize_start_rect.height() + delta.y()))
            
            self.setGeometry(new_rect)
            event.accept()
        
        elif self._is_dragging:
            self.move(global_pos - self._drag_start_pos)
            event.accept()
        
        elif not self._is_resizing and not self._is_dragging:
            direction = self.get_resize_direction(event.pos())
            if direction:
                self.setCursor(QCursor(direction))
            else:
                self.setCursor(QCursor(Qt.CursorShape.ArrowCursor))
    
    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._is_dragging = False
            self._is_resizing = False
            self._resize_direction = None
            self.setCursor(QCursor(Qt.CursorShape.ArrowCursor))
            event.accept()
    
    def leaveEvent(self, event):
        self.setCursor(QCursor(Qt.CursorShape.ArrowCursor))
        super().leaveEvent(event)
    
    # ========== 核心功能（修复统计更新） ==========
    def add_todo_item(self):
        """添加代办事项"""
        text = self.todo_input.text().strip()
        if not text:
            return
        
        repeat = self.repeat_combo.currentText()
        item_widget = TodoItemWidget(text, False, repeat)
        
        # 关键：同时连接保存和统计更新信号
        item_widget.status_changed.connect(self.save_todo_data)
        item_widget.status_changed.connect(self.update_stats)  # 新增：统计更新
        item_widget.delete_clicked.connect(self.delete_todo_item)
        
        list_item = QListWidgetItem()
        list_item.setSizeHint(QSize(self.todo_list.width() - 20, 60))
        self.todo_list.addItem(list_item)
        self.todo_list.setItemWidget(list_item, item_widget)
        
        self.todo_input.clear()
        self.save_todo_data()
        self.update_stats()
    
    def delete_todo_item(self, item_id):
        """删除代办事项"""
        # 从列表中移除
        for i in range(self.todo_list.count()):
            list_item = self.todo_list.item(i)
            widget = self.todo_list.itemWidget(list_item)
            if widget.item_id == item_id:
                self.todo_list.takeItem(i)
                break
        
        self.save_todo_data()
        self.update_stats()  # 删除后立即更新统计
    
    def load_todo_data(self):
        """加载本地数据"""
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, "r", encoding="utf-8") as f:
                    self.todo_items = json.load(f)
                
                # 加载到列表
                for item in self.todo_items:
                    item_widget = TodoItemWidget(
                        text=item["text"],
                        is_completed=item["completed"],
                        repeat=item["repeat"],
                        item_id=item["id"]
                    )
                    # 关键：加载的数据也要连接统计更新信号
                    item_widget.status_changed.connect(self.save_todo_data)
                    item_widget.status_changed.connect(self.update_stats)
                    item_widget.delete_clicked.connect(self.delete_todo_item)
                    
                    list_item = QListWidgetItem()
                    list_item.setSizeHint(QSize(self.todo_list.width() - 20, 60))
                    self.todo_list.addItem(list_item)
                    self.todo_list.setItemWidget(list_item, item_widget)
                
                self.update_stats()
            except Exception as e:
                print(f"加载数据失败: {e}")
    
    def save_todo_data(self):
        """保存数据到本地"""
        try:
            self.todo_items = []
            for i in range(self.todo_list.count()):
                list_item = self.todo_list.item(i)
                widget = self.todo_list.itemWidget(list_item)
                if hasattr(widget, 'item_id'):
                    self.todo_items.append({
                        "id": widget.item_id,
                        "text": widget.text_label.text(),
                        "completed": widget.is_completed,
                        "repeat": widget.repeat
                    })
            
            os.makedirs(os.path.dirname(DATA_FILE) or ".", exist_ok=True)
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump(self.todo_items, f, ensure_ascii=False, indent=4)
        except Exception as e:
            print(f"保存数据失败: {e}")
    
    def update_stats(self):
        """更新统计信息（强化版：防错）"""
        total = self.todo_list.count()
        completed = 0
        
        # 增加异常处理，避免空组件导致报错
        for i in range(total):
            try:
                widget = self.todo_list.itemWidget(self.todo_list.item(i))
                if widget and widget.is_completed:
                    completed += 1
            except:
                continue
        
        pending = total - completed
        # 实时更新统计文本
        self.stats_label.setText(f"待办事项: {pending} | 已完成: {completed} | 总计: {total}")
    
    def closeEvent(self, event):
        """关闭窗口时保存数据"""
        self.save_todo_data()
        self.save_timer.stop()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet("""
        QApplication {
            font-family: Microsoft YaHei;
        }
    """)
    
    window = TodoMainWindow()
    window.show()
    
    sys.exit(app.exec())