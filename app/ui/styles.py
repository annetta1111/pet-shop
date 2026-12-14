"""Единая чёрно-белая тема оформления (QSS)."""

APP_QSS = """
* {
    font-family: "Segoe UI";
    font-size: 13px;
    color: #1a1a1a;
}
QMainWindow, QWidget, QDialog {
    background: #ffffff;
}
QFrame#Header {
    background: #ffffff;
    border-bottom: 1px solid #dcdcdc;
}
QLabel#Logo {
    font-size: 17px;
    font-weight: 700;
    letter-spacing: 1px;
}
QLabel#SectionTitle {
    font-size: 17px;
    font-weight: 600;
}
QLabel#RoleLabel {
    color: #6b6b6b;
}
QFrame#Sidebar {
    background: #fafafa;
    border-right: 1px solid #dcdcdc;
}
QPushButton {
    background: #ffffff;
    border: 1px solid #cfcfcf;
    border-radius: 6px;
    padding: 8px 14px;
}
QPushButton:hover {
    background: #f4f4f4;
}
QPushButton:pressed {
    background: #e9e9e9;
}
QPushButton:disabled {
    color: #a0a0a0;
    border-color: #e2e2e2;
    background: #fafafa;
}
QPushButton#Primary {
    background: #111111;
    color: #ffffff;
    border: 1px solid #111111;
    font-weight: 600;
}
QPushButton#Primary:hover {
    background: #2c2c2c;
}
QPushButton#Primary:disabled {
    background: #9a9a9a;
    border-color: #9a9a9a;
}
QPushButton#Secondary {
    background: #ffffff;
    border: 1px solid #111111;
}
QPushButton#Small {
    padding: 5px 9px;
    font-size: 12px;
    border-radius: 5px;
}
QPushButton#SmallDanger {
    padding: 5px 9px;
    font-size: 12px;
    border-radius: 5px;
    border: 1px solid #111111;
    color: #111111;
    background: #ffffff;
}
QPushButton#SmallDanger:hover {
    background: #111111;
    color: #ffffff;
}
QPushButton#NavButton {
    text-align: left;
    padding: 9px 14px;
    border: 2px solid transparent;
    border-radius: 6px;
    background: transparent;
    font-size: 13px;
}
QPushButton#NavButton:hover {
    background: #efefef;
}
QPushButton#NavButton[active="true"] {
    border: 2px solid #111111;
    background: #ffffff;
    font-weight: 700;
}
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit, QTextEdit {
    background: #ffffff;
    border: 1px solid #cfcfcf;
    border-radius: 6px;
    padding: 7px 10px;
    selection-background-color: #111111;
    selection-color: #ffffff;
}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus,
QDateEdit:focus, QTextEdit:focus {
    border: 1px solid #111111;
}
QComboBox::drop-down {
    border: none;
    width: 24px;
}
QComboBox QAbstractItemView {
    background: #ffffff;
    border: 1px solid #cfcfcf;
    selection-background-color: #111111;
    selection-color: #ffffff;
    outline: none;
}
QTableWidget {
    background: #ffffff;
    border: 1px solid #e2e2e2;
    border-radius: 8px;
    alternate-background-color: #fafafa;
    gridline-color: #eeeeee;
    outline: none;
}
QTableWidget::item {
    padding: 6px;
}
QTableWidget::item:selected {
    background: #e8e8e8;
    color: #111111;
}
QHeaderView::section {
    background: #f5f5f5;
    border: none;
    border-bottom: 1px solid #e2e2e2;
    padding: 8px;
    font-weight: 600;
}
QTableCornerButton::section {
    background: #f5f5f5;
    border: none;
}
QFrame#Card, QFrame#Panel {
    background: #ffffff;
    border: 1px solid #dedede;
    border-radius: 10px;
}
QLabel#CardTitle {
    color: #6b6b6b;
    font-size: 12px;
}
QLabel#CardValue {
    font-size: 26px;
    font-weight: 700;
}
QLabel#PanelTitle {
    font-size: 14px;
    font-weight: 600;
}
QLabel#Muted {
    color: #6b6b6b;
}
QLabel#Error {
    color: #a40000;
    font-weight: 600;
}
QLabel#DialogTitle {
    font-size: 16px;
    font-weight: 700;
}
QFrame#LoginCard {
    background: #ffffff;
    border: 1px solid #dedede;
    border-radius: 14px;
}
QPushButton#ReportTab {
    padding: 8px 18px;
    border: 1px solid #111111;
    border-radius: 6px;
    background: #ffffff;
}
QPushButton#ReportTab:checked {
    background: #111111;
    color: #ffffff;
    font-weight: 600;
}
QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 2px;
}
QScrollBar::handle:vertical {
    background: #c9c9c9;
    border-radius: 4px;
    min-height: 24px;
}
QScrollBar::handle:vertical:hover {
    background: #a8a8a8;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    height: 0px;
    background: transparent;
}
QScrollBar:horizontal {
    background: transparent;
    height: 10px;
    margin: 2px;
}
QScrollBar::handle:horizontal {
    background: #c9c9c9;
    border-radius: 4px;
    min-width: 24px;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal,
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
    width: 0px;
    background: transparent;
}
QToolTip {
    background: #111111;
    color: #ffffff;
    border: none;
    padding: 4px;
}
"""
