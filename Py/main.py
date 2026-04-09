import sys
import datetime
import time
import pandas as pd
import networkx as nx
from PyQt5.QtWidgets import (QApplication, QGraphicsView, QGraphicsScene,
                             QGraphicsEllipseItem, QGraphicsTextItem,
                             QMainWindow, QVBoxLayout, QHBoxLayout,
                             QWidget, QLineEdit, QPushButton, QLabel,
                             QDialog, QMessageBox)
from PyQt5.QtCore import Qt, QPointF, QEvent
from PyQt5.QtGui import QPen, QBrush, QColor, QPainter


class LoginDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("系统登录 - 安全认证")
        self.resize(300, 150)
        self.attempts = 0
        layout = QVBoxLayout()
        self.label = QLabel("请输入管理员密码（剩余尝试次数：3）")
        layout.addWidget(self.label)
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.Password)
        layout.addWidget(self.password_input)
        self.login_btn = QPushButton("登录")
        self.login_btn.clicked.connect(self.check_password)
        layout.addWidget(self.login_btn)
        self.setLayout(layout)

    def check_password(self):
        # 密码设置为 1
        if self.password_input.text() == "1":
            self.accept()
        else:
            self.attempts += 1
            remaining = 3 - self.attempts
            if remaining > 0:
                QMessageBox.warning(self, "错误", f"密码错误！还剩 {remaining} 次机会。")
            else:
                QMessageBox.critical(self, "警告", "尝试次数过多，系统已锁定。")
                self.reject()


class CustomGraphicsView(QGraphicsView):
    """自定义视图类，独立处理缩放功能，解决拦截问题"""

    def __init__(self, scene, parent=None):
        super().__init__(scene, parent)
        self.parent_window = parent
        self.zoom_factor = 1.0
        self.min_zoom = 0.1
        self.max_zoom = 10.0

    def wheelEvent(self, event):
        """核心修复：直接在视图层处理滚轮事件"""
        start_t = time.perf_counter()

        # 计算缩放倍率
        angle = event.angleDelta().y()
        factor = 1.15 if angle > 0 else 0.85

        # 检查缩放范围限制
        new_zoom = self.zoom_factor * factor
        if self.min_zoom <= new_zoom <= self.max_zoom:
            self.scale(factor, factor)
            self.zoom_factor = new_zoom

            # 性能数据反馈到状态栏
            ms = (time.perf_counter() - start_t) * 1000
            if self.parent_window:
                self.parent_window.statusBar().showMessage(
                    f"【缩放】比例: {self.zoom_factor:.2f}x | 响应时间: {ms:.2f} ms"
                )
        # 必须确保事件不被进一步传递导致冲突
        event.accept()


class GraphVisualizer(QMainWindow):
    def __init__(self, csv_path):
        super().__init__()
        self.setWindowTitle("图数据可视化查询系统 V1.5 - 简体版")
        self.resize(1100, 850)
        self.node_items = {}
        self.csv_path = csv_path
        self.current_layout = "spring"

        # --- UI 布局 ---
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QVBoxLayout(main_widget)

        toolbar = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("输入节点名称...")

        search_btn = QPushButton("查询")
        search_btn.clicked.connect(self.highlight_node)

        self.layout_btn = QPushButton("切换圆形布局")
        self.layout_btn.clicked.connect(self.toggle_layout)

        export_btn = QPushButton("导出数据")
        export_btn.clicked.connect(self.export_data)

        clear_btn = QPushButton("隐藏/重置")
        clear_btn.clicked.connect(self.clear_canvas)

        reset_zoom_btn = QPushButton("重置视图")
        reset_zoom_btn.clicked.connect(self.reset_zoom)

        toolbar.addWidget(QLabel("搜索:"))
        toolbar.addWidget(self.search_input)
        toolbar.addWidget(search_btn)
        toolbar.addWidget(self.layout_btn)
        toolbar.addWidget(export_btn)
        toolbar.addWidget(clear_btn)
        toolbar.addWidget(reset_zoom_btn)
        layout.addLayout(toolbar)

        # 画布设置 - 使用自定义视图
        self.scene = QGraphicsScene()
        self.scene.setSceneRect(-2500, -2500, 5000, 5000)
        self.view = CustomGraphicsView(self.scene, self)
        self.view.setRenderHint(QPainter.Antialiasing)
        self.view.setDragMode(QGraphicsView.ScrollHandDrag)
        self.view.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.view.setResizeAnchor(QGraphicsView.AnchorUnderMouse)

        # 安装过滤器仅用于监测“拖拽”性能
        self.view.viewport().installEventFilter(self)
        layout.addWidget(self.view)

        self.load_graph(self.csv_path, self.current_layout)

    def load_graph(self, path, layout_type):
        """数据导入与建模 [模块1 & 2]"""
        self.scene.clear()
        self.node_items = {}
        try:
            start_time = time.time()
            df = pd.read_csv(path, encoding='utf-8-sig')
            G = nx.DiGraph()
            for _, row in df.iterrows():
                G.add_edge(row['Source'], row['Target'], relation=row['Relation'])

            if layout_type == "circular":
                pos = nx.circular_layout(G)
            else:
                pos = nx.spring_layout(G, k=1.5, seed=42)

            scale = 400
            # 绘制边
            for u, v, data in G.edges(data=True):
                p1 = QPointF(pos[u][0] * scale, pos[u][1] * scale)
                p2 = QPointF(pos[v][0] * scale, pos[v][1] * scale)
                line = self.scene.addLine(p1.x(), p1.y(), p2.x(), p2.y(),
                                          QPen(QColor(180, 180, 180), 1))
                line.setZValue(0)

            # 绘制节点
            for node, p in pos.items():
                x, y = p[0] * scale, p[1] * scale
                ellipse = self.scene.addEllipse(x - 18, y - 18, 36, 36,
                                                QPen(Qt.black), QBrush(QColor(100, 149, 237)))
                ellipse.setFlag(QGraphicsEllipseItem.ItemIsMovable)
                ellipse.setZValue(1)
                self.node_items[str(node)] = ellipse
                label = self.scene.addText(str(node))
                label.setPos(x - 10, y - 45)
                label.setZValue(2)

            duration = time.time() - start_time
            self.statusBar().showMessage(
                f"布局: {layout_type} | 节点数: {len(G.nodes)} | 绘制耗时: {duration:.2f}s"
            )
        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载数据失败: {str(e)}")

    def toggle_layout(self):
        """切换布局算法"""
        if self.current_layout == "spring":
            self.current_layout = "circular"
            self.layout_btn.setText("切换力导向布局")
        else:
            self.current_layout = "spring"
            self.layout_btn.setText("切换圆形布局")
        self.load_graph(self.csv_path, self.current_layout)

    def reset_zoom(self):
        """一键重置视图位置和缩放"""
        self.view.resetTransform()
        self.view.zoom_factor = 1.0
        self.statusBar().showMessage("视图已重置")

    def export_data(self):
        """保存系统数据 [模块5]"""
        try:
            export_path = f"export_{int(time.time())}.csv"
            df = pd.DataFrame({"节点名称": list(self.node_items.keys())})
            df.to_csv(export_path, index=False, encoding='utf-8-sig')
            QMessageBox.information(self, "成功", f"数据已导出至: {export_path}")
        except Exception as e:
            QMessageBox.warning(self, "失败", f"导出失败: {str(e)}")

    def clear_canvas(self):
        """基本操作：重置画布显示"""
        self.load_graph(self.csv_path, self.current_layout)
        self.statusBar().showMessage("画布已重置")

    def eventFilter(self, source, event):
        """监测拖动操作的性能"""
        if event.type() == QEvent.MouseMove and source is self.view.viewport():
            if event.buttons() & Qt.LeftButton:
                t_start = time.perf_counter()
                res = super().eventFilter(source, event)
                ms = (time.perf_counter() - t_start) * 1000
                self.statusBar().showMessage(f"【拖动性能】响应时间: {ms:.2f} ms")
                return res
        return super().eventFilter(source, event)

    def highlight_node(self):
        """查询与挖掘模块 [模块3]"""
        search_term = self.search_input.text().strip()
        found = False
        for name, item in self.node_items.items():
            if search_term == name:
                item.setBrush(QBrush(QColor(255, 69, 0)))  # 匹配则变橙红色
                self.view.centerOn(item)  # 自动定位到视野中心
                found = True
            else:
                item.setBrush(QBrush(QColor(100, 149, 237)))  # 未匹配保持蓝色

        if not found:
            self.statusBar().showMessage(f"未找到节点: {search_term}")
        else:
            self.statusBar().showMessage(f"查询成功: {search_term}")

        # 记录操作日志
        try:
            with open("operation_log.txt", "a", encoding="utf-8") as f:
                now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                f.write(f"[{now}] 用户执行查询: {search_term}\n")
        except:
            pass


if __name__ == "__main__":
    app = QApplication(sys.argv)
    login = LoginDialog()
    if login.exec_() == QDialog.Accepted:
        # 请确保 edges_1000.csv 在同一目录下
        window = GraphVisualizer("edges_1000.csv")
        window.show()
        sys.exit(app.exec_())