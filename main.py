import sys
import os
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QFileDialog, QListWidget, QListWidgetItem,
    QLabel, QSplitter, QStatusBar, QStyle, QSizePolicy, QStackedWidget
)
from PyQt6.QtGui import QIcon, QPixmap, QFont, QTransform, QColor, qGray, QImage
from PyQt6.QtCore import Qt, QSize, QVariant

# --- 現代深色主題樣式表 (QSS) ---
DARK_THEME_STYLESHEET = """
QWidget {
    background-color: #2c3e50;
    color: #ecf0f1;
    font-family: "Segoe UI", "Microsoft YaHei", "Arial";
    font-size: 10pt;
}
QMainWindow, QStatusBar {
    background-color: #233140;
}
QStatusBar {
    font-size: 9pt;
}
QPushButton {
    background-color: #3498db;
    color: #ffffff;
    border: none;
    padding: 8px 16px;
    border-radius: 4px;
}
QPushButton:hover {
    background-color: #5dade2;
}
QPushButton:pressed {
    background-color: #217dbb;
}
QPushButton:disabled {
    background-color: #566573;
    color: #95a5a6;
}
QListWidget {
    background-color: #34495e;
    border: 1px solid #2c3e50;
    border-radius: 4px;
    padding: 5px;
}
QListWidget::item {
    background-color: #34495e;
    color: #ecf0f1;
    padding: 5px;
    margin: 2px;
    border-radius: 4px;
}
QListWidget::item:hover {
    background-color: #4a627a;
}
QListWidget::item:selected {
    background-color: #3498db;
    color: #ffffff;
}
QScrollBar:vertical {
    background: #2c3e50;
    width: 12px;
    margin: 0px 0px 0px 0px;
}
QScrollBar::handle:vertical {
    background: #566573;
    min-height: 20px;
    border-radius: 6px;
}
QScrollBar::handle:vertical:hover {
    background: #95a5a6;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
QScrollBar:horizontal {
    background: #2c3e50;
    height: 12px;
    margin: 0px 0px 0px 0px;
}
QScrollBar::handle:horizontal {
    background: #566573;
    min-width: 20px;
    border-radius: 6px;
}
QScrollBar::handle:horizontal:hover {
    background: #95a5a6;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}
QSplitter::handle {
    background: #566573;
    width: 2px;
}
QSplitter::handle:hover {
    background: #3498db;
}
QLabel {
    color: #ecf0f1;
    padding: 5px;
}
"""

class ImageManagerApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("圖片管理應用程式 (Image Management App)")
        self.setGeometry(100, 100, 1200, 800)
        
        self.root_path = None
        self.current_path = None
        self.original_pixmap = None
        self.working_pixmap = None
        self.current_image_path = None

        # 套用深色主題
        self.setStyleSheet(DARK_THEME_STYLESHEET)

        # 主佈局
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)

        # 頂部按鈕佈局
        top_button_layout = QHBoxLayout()
        top_button_layout.setSpacing(10)
        self.open_folder_btn = QPushButton("選擇根資料夾")
        self.open_folder_btn.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_DirOpenIcon))
        self.open_folder_btn.clicked.connect(self.open_folder_dialog)
        top_button_layout.addWidget(self.open_folder_btn)

        self.up_button = QPushButton("回到上一層")
        self.up_button.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_ArrowUp))
        self.up_button.clicked.connect(self.go_up_to_parent)
        self.up_button.setEnabled(False)
        top_button_layout.addWidget(self.up_button)
        top_button_layout.addStretch()
        main_layout.addLayout(top_button_layout)

        # QSplitter 來分隔縮圖列表和圖片預覽
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        main_layout.addWidget(self.splitter)

        # 左側：檔案與資料夾列表
        self.image_list_widget = QListWidget()
        self.image_list_widget.setViewMode(QListWidget.ViewMode.ListMode)
        self.image_list_widget.setIconSize(QSize(48, 48))
        self.image_list_widget.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.image_list_widget.setSpacing(5)
        self.image_list_widget.itemClicked.connect(self.on_item_clicked)
        self.image_list_widget.setWordWrap(True)
        self.splitter.addWidget(self.image_list_widget)

        # 右側：圖片預覽與編輯控制項
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(10, 0, 10, 10)
        right_layout.setSpacing(10)

        # Stacked widget for image preview and loading
        self.image_display_stack = QStackedWidget()
        right_layout.addWidget(self.image_display_stack, 1) # Give more stretch to the stack

        self.image_preview_label = QLabel("請先選擇一個根資料夾")
        self.image_preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_preview_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        font = QFont("Segoe UI", 12)
        self.image_preview_label.setFont(font)
        self.image_display_stack.addWidget(self.image_preview_label) # Add as first page

        self.loading_label = QLabel("載入中...")
        self.loading_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.loading_label.setStyleSheet("QLabel { background-color: rgba(44, 62, 80, 180); color: white; border-radius: 10px; padding: 15px; font-size: 14pt; }")
        self.image_display_stack.addWidget(self.loading_label) # Add as second page
        self.image_display_stack.setCurrentWidget(self.image_preview_label) # Show image preview by default
    
        # 編輯按鈕
        edit_button_layout = QHBoxLayout()
        edit_button_layout.setSpacing(10)        
        
        self.rotate_left_btn = QPushButton("向左旋轉")
        self.rotate_right_btn = QPushButton("向右旋轉")
        self.grayscale_btn = QPushButton("灰階")
        self.sepia_btn = QPushButton("復古")
        self.revert_btn = QPushButton("復原")
        self.save_btn = QPushButton("另存新檔")

        self.edit_buttons = [
            self.rotate_left_btn, self.rotate_right_btn, self.grayscale_btn, 
            self.sepia_btn, self.revert_btn, self.save_btn
        ]

        self.rotate_left_btn.clicked.connect(lambda: self.rotate_image(-90))
        self.rotate_right_btn.clicked.connect(lambda: self.rotate_image(90))
        self.grayscale_btn.clicked.connect(self.apply_grayscale_filter)
        self.sepia_btn.clicked.connect(self.apply_sepia_filter)
        self.revert_btn.clicked.connect(self.revert_changes)
        self.save_btn.clicked.connect(self.save_image)

        edit_button_layout.addStretch()
        for btn in self.edit_buttons:
            edit_button_layout.addWidget(btn)
            btn.setEnabled(False)
        edit_button_layout.addStretch()
        
        right_layout.addLayout(edit_button_layout)

        self.splitter.addWidget(right_panel)
        
        self.splitter.setSizes([450, 750])
        self.setStatusBar(QStatusBar())
    def open_folder_dialog(self):
        folder_path = QFileDialog.getExistingDirectory(self, "選擇資料夾", "")
        if folder_path:
            self.root_path = folder_path
            self.load_items_in_folder(folder_path)

    def load_items_in_folder(self, folder_path):
        self.image_list_widget.clear()
        self.current_path = folder_path
        self.statusBar().showMessage(f"目前位置: {self.current_path}")
        self.up_button.setEnabled(self.current_path.lower() != self.root_path.lower() and self.root_path is not None)
        self.original_pixmap = None
        self.working_pixmap = None
        self.current_image_path = None
        for btn in self.edit_buttons:
            btn.setEnabled(False)
        self.update_scaled_image()
        self.image_preview_label.setText("請選擇一張圖片")

        try:
            items = os.listdir(folder_path)
        except OSError as e:
            self.image_preview_label.setText(f"無法讀取資料夾:\n{e}")
            return
            
        supported_formats = [".png", ".jpg", ".jpeg", ".bmp", ".gif"]
        folder_icon = self.style().standardIcon(QStyle.StandardPixmap.SP_DirIcon)

        folders, images = [], []
        for name in sorted(items, key=lambda x: x.lower()):
            path = os.path.join(folder_path, name)
            if os.path.isdir(path):
                folders.append((name, path))
            elif os.path.isfile(path) and os.path.splitext(name)[1].lower() in supported_formats:
                images.append((name, path))

        for name, path in folders:
            item = QListWidgetItem(folder_icon, name)
            item.setData(Qt.ItemDataRole.UserRole, {"is_dir": True, "path": path})
            self.image_list_widget.addItem(item)
        for name, path in images:
            icon = QIcon(path)
            item = QListWidgetItem(icon, name)
            item.setData(Qt.ItemDataRole.UserRole, {"is_dir": False, "path": path})
            self.image_list_widget.addItem(item)
                
        if not folders and not images:
             self.image_preview_label.setText("此資料夾為空")

    def on_item_clicked(self, item):
        item_data = item.data(Qt.ItemDataRole.UserRole)
        if not item_data: return

        if item_data["is_dir"]:
            self.original_pixmap = None
            self.working_pixmap = None
            self.current_image_path = None
            for btn in self.edit_buttons:
                btn.setEnabled(False)
            self.update_scaled_image()
            self.image_preview_label.setText("請選擇一張圖片")
            self.load_items_in_folder(item_data["path"])
        else:
            self.display_image(item)

    def display_image(self, item):
        """從檔案載入圖片到記憶體，並設定編輯狀態"""
        item_data = item.data(Qt.ItemDataRole.UserRole)
        self.current_image_path = item_data.get("path")
        
        if self.current_image_path:
            self.image_display_stack.setCurrentWidget(self.loading_label) # Show loading while processing
            QApplication.processEvents() # Update UI

            self.original_pixmap = QPixmap(self.current_image_path)
            if self.original_pixmap.isNull():
                self.original_pixmap = None
                self.working_pixmap = None
                self.current_image_path = None
                self.image_preview_label.setText("無法載入圖片")
                self.statusBar().showMessage(f"錯誤: 無法載入 {item_data.get('path')}")
                for btn in self.edit_buttons:
                    btn.setEnabled(False)
                self.image_display_stack.setCurrentWidget(self.image_preview_label) # Show preview label on error
            else:
                self.working_pixmap = self.original_pixmap.copy()
                self.statusBar().showMessage(f"目前顯示: {self.current_image_path}")
                for btn in self.edit_buttons:
                    btn.setEnabled(True)
                self.update_scaled_image()
                self.image_display_stack.setCurrentWidget(self.image_preview_label) # Show image preview

    def update_scaled_image(self):
        """根據標籤大小縮放並顯示 self.working_pixmap"""
        if self.working_pixmap is None:
            self.image_preview_label.setPixmap(QPixmap()) # 清除圖片
            return

        scaled_pixmap = self.working_pixmap.scaled(
            self.image_preview_label.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        self.image_preview_label.setPixmap(scaled_pixmap)

    def go_up_to_parent(self):
        if self.current_path and self.root_path and self.current_path.lower() != self.root_path.lower():
            parent_path = os.path.dirname(self.current_path)
            self.original_pixmap = None
            self.working_pixmap = None
            self.current_image_path = None
            for btn in self.edit_buttons:
                btn.setEnabled(False)
            self.update_scaled_image()
            self.image_preview_label.setText("請選擇一張圖片")
            self.load_items_in_folder(parent_path)

    def rotate_image(self, angle):
        if self.working_pixmap is None:
            return
        self.image_display_stack.setCurrentWidget(self.loading_label)
        QApplication.processEvents()

        transform = QTransform().rotate(angle)
        self.working_pixmap = self.working_pixmap.transformed(transform, Qt.TransformationMode.SmoothTransformation)
        self.update_scaled_image()
        self.image_display_stack.setCurrentWidget(self.image_preview_label)

    def apply_grayscale_filter(self):
        if self.working_pixmap is None:
            return
        self.image_display_stack.setCurrentWidget(self.loading_label)
        QApplication.processEvents()

        image = self.working_pixmap.toImage().convertToFormat(QImage.Format.Format_ARGB32)
        if image.isNull():
            self.statusBar().showMessage("錯誤: 無法轉換圖片格式以套用濾鏡。", 5000)
            self.image_display_stack.setCurrentWidget(self.image_preview_label)
            return
        
        for i in range(image.width()):
            for j in range(image.height()):
                gray = qGray(image.pixel(i, j))
                image.setPixel(i, j, QColor(gray, gray, gray).rgb())
        self.working_pixmap = QPixmap.fromImage(image)
        self.update_scaled_image()
        self.image_display_stack.setCurrentWidget(self.image_preview_label)

    def apply_sepia_filter(self):
        if self.working_pixmap is None:
            return
        self.image_display_stack.setCurrentWidget(self.loading_label)
        QApplication.processEvents()

        image = self.working_pixmap.toImage().convertToFormat(QImage.Format.Format_ARGB32)
        if image.isNull():
            self.statusBar().showMessage("錯誤: 無法轉換圖片格式以套用濾鏡。", 5000)
            self.image_display_stack.setCurrentWidget(self.image_preview_label)
            return

        for i in range(image.width()):
            for j in range(image.height()):
                p = image.pixel(i, j)
                color = QColor(p)
                r, g, b = color.red(), color.green(), color.blue()
                
                tr = int(0.393 * r + 0.769 * g + 0.189 * b)
                tg = int(0.349 * r + 0.686 * g + 0.168 * b)
                tb = int(0.272 * r + 0.534 * g + 0.131 * b)
                image.setPixel(i, j, QColor(min(255, tr), min(255, tg), min(255, tb)).rgb())
        self.working_pixmap = QPixmap.fromImage(image)
        self.update_scaled_image()
        self.image_display_stack.setCurrentWidget(self.image_preview_label)

    def revert_changes(self):
        if self.original_pixmap is None:
            return
        self.working_pixmap = self.original_pixmap.copy()
        self.update_scaled_image()

    def save_image(self):
        if self.working_pixmap:
            file_path, _ = QFileDialog.getSaveFileName(
                self, "另存新檔", 
                self.current_image_path if self.current_image_path else "",
                "Images (*.png *.jpg *.jpeg *.bmp *.gif)"
            )
            if file_path:
                self.working_pixmap.save(file_path)
                self.statusBar().showMessage(f"已儲存變更至: {file_path}", 5000)
                self.load_items_in_folder(os.path.dirname(file_path))



    def resizeEvent(self, event):
        """處理視窗大小改變事件，以重新縮放預覽圖片"""
        super().resizeEvent(event)
        self.update_scaled_image()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    main_win = ImageManagerApp()
    main_win.show()
    sys.exit(app.exec())