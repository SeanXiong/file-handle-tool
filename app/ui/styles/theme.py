from __future__ import annotations


def build_app_qss(is_dark: bool) -> str:
    if is_dark:
        return _DARK_QSS
    return _LIGHT_QSS


_DARK_QSS = """
QMainWindow {
    background: #0f131a;
}

QFrame#TopBar {
    border-radius: 14px;
    background: rgba(32, 40, 55, 230);
    border: 1px solid rgba(255, 255, 255, 30);
}

QFrame#CardPanel, QFrame#CenterRail, QFrame#ConfigPanel {
    border-radius: 16px;
    background: rgba(26, 33, 46, 230);
    border: 1px solid rgba(255, 255, 255, 24);
}

QLabel#TitleLabel {
    color: #f3f7ff;
    font-size: 20px;
    font-weight: 700;
}

QLabel#SectionTitle {
    color: #edf4ff;
    font-size: 14px;
    font-weight: 700;
}

QLabel, QCheckBox {
    color: rgba(228, 237, 252, 200);
}

QLabel#HintLabel {
    color: rgba(206, 221, 246, 175);
    font-size: 12px;
}

QPushButton {
    border: 1px solid rgba(255, 255, 255, 28);
    border-radius: 10px;
    background: rgba(255, 255, 255, 12);
    color: #edf4ff;
    padding: 8px 12px;
    font-weight: 600;
}

QPushButton:hover {
    background: rgba(255, 255, 255, 22);
}

QPushButton:pressed {
    background: rgba(255, 255, 255, 34);
}

QPushButton#RailActionBtn {
    min-height: 68px;
    font-size: 15px;
}

QPushButton#PrimaryActionBtn {
    min-height: 52px;
    font-size: 16px;
    background: rgba(67, 133, 255, 155);
    border: 1px solid rgba(141, 191, 255, 200);
}

QPushButton#PrimaryActionBtn:hover {
    background: rgba(91, 148, 255, 175);
}

QLineEdit, QSpinBox {
    border: 1px solid rgba(255, 255, 255, 28);
    border-radius: 10px;
    background: rgba(255, 255, 255, 10);
    color: #edf4ff;
    padding: 7px 10px;
}

QLineEdit:focus, QSpinBox:focus {
    border: 1px solid rgba(135, 194, 255, 160);
}

QTableWidget {
    border: 1px solid rgba(255, 255, 255, 24);
    border-radius: 12px;
    background: rgba(19, 25, 36, 230);
    alternate-background-color: rgba(28, 35, 48, 230);
    color: #edf4ff;
    gridline-color: rgba(255, 255, 255, 18);
    selection-background-color: rgba(102, 167, 255, 82);
}

QHeaderView::section {
    border: none;
    border-bottom: 1px solid rgba(255, 255, 255, 22);
    background: rgba(255, 255, 255, 8);
    color: rgba(226, 237, 255, 195);
    padding: 8px;
}

QSplitter::handle {
    background: transparent;
}
"""

_LIGHT_QSS = """
QMainWindow {
    background: #f3f6fb;
}

QFrame#TopBar {
    border-radius: 14px;
    background: rgba(255, 255, 255, 240);
    border: 1px solid rgba(17, 31, 53, 25);
}

QFrame#CardPanel, QFrame#CenterRail, QFrame#ConfigPanel {
    border-radius: 16px;
    background: rgba(255, 255, 255, 242);
    border: 1px solid rgba(17, 31, 53, 22);
}

QLabel#TitleLabel {
    color: #1b2638;
    font-size: 20px;
    font-weight: 700;
}

QLabel#SectionTitle {
    color: #243349;
    font-size: 14px;
    font-weight: 700;
}

QLabel, QCheckBox {
    color: rgba(32, 48, 75, 210);
}

QLabel#HintLabel {
    color: rgba(56, 77, 112, 180);
    font-size: 12px;
}

QPushButton {
    border: 1px solid rgba(29, 45, 70, 30);
    border-radius: 10px;
    background: rgba(248, 251, 255, 240);
    color: #1f3048;
    padding: 8px 12px;
    font-weight: 600;
}

QPushButton:hover {
    background: rgba(233, 242, 255, 250);
}

QPushButton:pressed {
    background: rgba(214, 230, 252, 250);
}

QPushButton#RailActionBtn {
    min-height: 68px;
    font-size: 15px;
}

QPushButton#PrimaryActionBtn {
    min-height: 52px;
    font-size: 16px;
    background: rgba(64, 130, 249, 230);
    border: 1px solid rgba(76, 136, 248, 250);
    color: #ffffff;
}

QPushButton#PrimaryActionBtn:hover {
    background: rgba(44, 116, 242, 235);
}

QLineEdit, QSpinBox {
    border: 1px solid rgba(25, 44, 70, 30);
    border-radius: 10px;
    background: rgba(255, 255, 255, 255);
    color: #20334f;
    padding: 7px 10px;
}

QLineEdit:focus, QSpinBox:focus {
    border: 1px solid rgba(70, 133, 246, 180);
}

QTableWidget {
    border: 1px solid rgba(20, 36, 61, 25);
    border-radius: 12px;
    background: rgba(250, 252, 255, 255);
    alternate-background-color: rgba(242, 247, 255, 255);
    color: #1f3150;
    gridline-color: rgba(20, 36, 61, 16);
    selection-background-color: rgba(94, 154, 255, 96);
}

QHeaderView::section {
    border: none;
    border-bottom: 1px solid rgba(17, 31, 53, 20);
    background: rgba(245, 248, 254, 255);
    color: rgba(46, 67, 98, 220);
    padding: 8px;
}

QSplitter::handle {
    background: transparent;
}
"""

