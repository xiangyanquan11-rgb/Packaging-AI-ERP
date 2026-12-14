import sys, sqlite3, math
from datetime import datetime
from PySide6.QtWidgets import *
from PySide6.QtCore import Qt

DB = "packaging_erp.db"

def connect():
    return sqlite3.connect(DB)

def init_db():
    with connect() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS quotes_v2(
        id INTEGER PRIMARY KEY AUTOINCREMENT, quote_no TEXT, customer TEXT, product TEXT,
        length REAL, width REAL, height REAL, blank_w REAL, blank_h REAL,
        quantity INTEGER, sheet_w REAL, sheet_h REAL, paper_price REAL, waste REAL,
        sheets INTEGER, pieces_per_sheet INTEGER, paper_cost REAL, print_cost REAL,
        plate_cost REAL, finishing_cost REAL, die_cost REAL, glue_cost REAL,
        packing_cost REAL, other_cost REAL, total_cost REAL, margin REAL,
        unit_price REAL, total_price REAL, created_at TEXT)""")

class QuoteWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("彩盒印刷包装 AI 智能 ERP · V2 智能报价引擎")
        self.resize(1280, 900)
        root = QWidget(); self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        title = QLabel("彩盒 AI 智能报价引擎")
        title.setStyleSheet("font-size:26px;font-weight:bold;color:#17324d;padding:8px;")
        outer.addWidget(title)
        desc = QLabel("当前按常见直插式彩盒进行展开尺寸估算；报价结果为辅助核价，正式报价前请以刀模图、实际拼版及供应商价格复核。")
        desc.setWordWrap(True); desc.setStyleSheet("color:#8a4b08;background:#fff5df;padding:10px;border-radius:5px;")
        outer.addWidget(desc)

        scroll = QScrollArea(); scroll.setWidgetResizable(True)
        body = QWidget(); scroll.setWidget(body); outer.addWidget(scroll)
        layout = QHBoxLayout(body)
        left = QVBoxLayout(); right = QVBoxLayout()
        layout.addLayout(left, 3); layout.addLayout(right, 2)

        def group(parent, name):
            g=QGroupBox(name); f=QFormLayout(g); parent.addWidget(g); return f
        def num(form, label, val, decimals=1, suffix=""):
            x=QDoubleSpinBox(); x.setRange(0, 100000000); x.setDecimals(decimals); x.setValue(val); x.setSuffix(suffix); form.addRow(label,x); return x
        def integer(form,label,val):
            x=QSpinBox(); x.setRange(1,100000000); x.setValue(val); form.addRow(label,x); return x
        f=group(left,"① 产品与客户")
        self.customer=QLineEdit(); self.product=QLineEdit("彩盒")
        f.addRow("客户名称",self.customer); f.addRow("产品名称",self.product)
        self.L=num(f,"盒长 L",100,1," mm"); self.W=num(f,"盒宽 W",60,1," mm"); self.H=num(f,"盒高 H",150,1," mm")
        self.qty=integer(f,"订单数量",5000)

        f=group(left,"② 展开尺寸与纸张拼版")
        self.glueflap=num(f,"糊口宽度",15,1," mm")
        self.tuck=num(f,"上下插舌/摇盖预留",18,1," mm")
        self.blank_w=QLabel("—"); self.blank_h=QLabel("—")
        f.addRow("估算展开宽度",self.blank_w); f.addRow("估算展开高度",self.blank_h)
        self.sheet_w=num(f,"纸张宽度",787,1," mm"); self.sheet_h=num(f,"纸张高度",1092,1," mm")
        self.paper_price=num(f,"纸张单价",0.85,4," 元/张")
        self.waste=num(f,"纸张损耗率",8,2," %")
        self.calc_layout=QPushButton("计算展开尺寸与拼版"); f.addRow(self.calc_layout)
        self.calc_layout.clicked.connect(self.update_layout)

        f=group(left,"③ 印刷及后道成本")
        self.print_per_thousand=num(f,"印刷加工费",180,2," 元/千张")
        self.plate=num(f,"制版/CTP费用",300,2," 元")
        self.finishing=num(f,"覆膜/烫金/UV等总费用",0,2," 元")
        self.die=num(f,"刀模费用",500,2," 元")
        self.glue=num(f,"模切/糊盒加工总费用",0,2," 元")
        self.packing=num(f,"包装运输等费用",0,2," 元")
        self.other=num(f,"其他费用",0,2," 元")

        f=group(right,"④ 报价策略")
        self.margin=num(f,"目标毛利率",25,2," %")
        self.rounding=QComboBox(); self.rounding.addItems(["不取整","单价向上取整到分","单价向上取整到角"])
        f.addRow("报价取整方式",self.rounding)
        self.run=QPushButton("智能核算报价"); self.save=QPushButton("保存报价记录")
        self.run.clicked.connect(self.calculate); self.save.clicked.connect(self.save_quote)
        f.addRow(self.run); f.addRow(self.save)

        self.result=QTextEdit(); self.result.setReadOnly(True)
        self.result.setMinimumHeight(380); right.addWidget(QLabel("⑤ 成本分析与报价结果")); right.addWidget(self.result)
        self.history=QTableWidget(0,8)
        self.history.setHorizontalHeaderLabels(["报价单号","客户","产品","数量","纸张张数","总成本","单价","总报价"])
        self.history.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        right.addWidget(QLabel("最近报价记录")); right.addWidget(self.history)
        self.statusBar().showMessage("本地单机版 · 数据保存在 packaging_erp.db")
        self.update_layout(); self.load_history()
        self.setStyleSheet("""
        QMainWindow{background:#f4f6fa;} QGroupBox{font-weight:bold;border:1px solid #ccd6e0;border-radius:7px;margin-top:12px;padding:10px;background:white;}
        QGroupBox::title{subcontrol-origin:margin;left:10px;padding:0 5px;}
        QPushButton{background:#1769aa;color:white;border:0;border-radius:5px;padding:9px;font-weight:bold;}
        QPushButton:hover{background:#0e568f;} QLineEdit,QDoubleSpinBox,QSpinBox,QComboBox{padding:6px;border:1px solid #cbd5e1;border-radius:4px;background:white;}
        QTextEdit{background:white;border:1px solid #ccd6e0;padding:10px;}
        """)

    def update_layout(self):
        # 简化直插式盒估算：四面围长 + 糊口；盒身高度 + 上下插舌预留
        bw = 2*(self.L.value()+self.W.value()) + self.glueflap.value()
        bh = self.H.value() + 2*self.W.value() + 2*self.tuck.value()
        self.blank_w.setText(f"{bw:.1f} mm")
        self.blank_h.setText(f"{bh:.1f} mm")
        self.blankW, self.blankH = bw, bh
        across = math.floor(self.sheet_w.value()/bw) if bw else 0
        down = math.floor(self.sheet_h.value()/bh) if bh else 0
        rotated_across = math.floor(self.sheet_w.value()/bh) if bh else 0
        rotated_down = math.floor(self.sheet_h.value()/bw) if bw else 0
        normal = across*down; rotated = rotated_across*rotated_down
        self.pps=max(normal,rotated)
        self.layout_text=f"常规排版 {across}×{down}={normal} 只/张；旋转排版 {rotated_across}×{rotated_down}={rotated} 只/张。系统暂取较大值 {self.pps} 只/张。"
        self.statusBar().showMessage(self.layout_text)

    def calculate(self):
        self.update_layout()
        if not self.customer.text().strip() or not self.product.text().strip():
            QMessageBox.warning(self,"资料不完整","请填写客户名称和产品名称。"); return
        if self.pps < 1:
            QMessageBox.warning(self,"无法拼版","当前盒型估算展开尺寸大于纸张尺寸，请调整纸张规格或展开尺寸。"); return
        qty=self.qty.value()
        base_sheets=math.ceil(qty/self.pps)
        sheets=math.ceil(base_sheets*(1+self.waste.value()/100))
        paper=sheets*self.paper_price.value()
        printing=sheets*self.print_per_thousand.value()/1000
        plate=self.plate.value(); finishing=self.finishing.value(); die=self.die.value()
        glue=self.glue.value(); packing=self.packing.value(); other=self.other.value()
        total=paper+printing+plate+finishing+die+glue+packing+other
        unit=total/qty
        margin=min(self.margin.value(),95)/100
        price=unit/(1-margin) if margin < 1 else unit
        if self.rounding.currentIndex()==1: price=math.ceil(price*100)/100
        elif self.rounding.currentIndex()==2: price=math.ceil(price*10)/10
        total_price=price*qty
        self.last=dict(sheets=sheets,paper=paper,printing=printing,plate=plate,finishing=finishing,die=die,
                       glue=glue,packing=packing,other=other,total=total,unit=unit,price=price,total_price=total_price)
        self.result.setPlainText(
            f"【拼版估算】\n{self.layout_text}\n估算展开尺寸：{self.blankW:.1f} × {self.blankH:.1f} mm\n"
            f"订单数量：{qty:,} 只；含损耗纸张：{sheets:,} 张（损耗 {self.waste.value():.2f}%）\n\n"
            f"【成本明细】\n纸张成本：¥{paper:,.2f}\n印刷加工：¥{printing:,.2f}\n制版/CTP：¥{plate:,.2f}\n"
            f"表面工艺：¥{finishing:,.2f}\n刀模：¥{die:,.2f}\n模切/糊盒：¥{glue:,.2f}\n"
            f"包装运输：¥{packing:,.2f}\n其他费用：¥{other:,.2f}\n"
            f"总成本：¥{total:,.2f}\n单位成本：¥{unit:.4f}/只\n\n"
            f"【建议报价】\n目标毛利率：{self.margin.value():.2f}%\n建议单价：¥{price:.4f}/只\n"
            f"建议总报价：¥{total_price:,.2f}\n\n"
            "注意：本版使用简化直插式盒型公式及矩形旋转拼版估算，不等同于专业刀模展开/拼版软件。"
            "未自动识别咬口、叼口、出血、模切安全边、纸纹方向及特殊结构。正式报价需由报价员核对。"
        )

    def save_quote(self):
        if not hasattr(self,"last"):
            self.calculate()
            if not hasattr(self,"last"): return
        d=self.last; no="CB"+datetime.now().strftime("%Y%m%d%H%M%S")
        with connect() as c:
            c.execute("""INSERT INTO quotes_v2(quote_no,customer,product,length,width,height,blank_w,blank_h,
            quantity,sheet_w,sheet_h,paper_price,waste,sheets,pieces_per_sheet,paper_cost,print_cost,plate_cost,
            finishing_cost,die_cost,glue_cost,packing_cost,other_cost,total_cost,margin,unit_price,total_price,created_at)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (no,self.customer.text(),self.product.text(),self.L.value(),self.W.value(),self.H.value(),
             self.blankW,self.blankH,self.qty.value(),self.sheet_w.value(),self.sheet_h.value(),self.paper_price.value(),
             self.waste.value(),d["sheets"],self.pps,d["paper"],d["printing"],d["plate"],d["finishing"],d["die"],
             d["glue"],d["packing"],d["other"],d["total"],self.margin.value(),d["price"],d["total_price"],
             datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        self.load_history()
        QMessageBox.information(self,"保存成功",f"报价记录已保存：{no}")

    def load_history(self):
        with connect() as c:
            rows=c.execute("SELECT quote_no,customer,product,quantity,sheets,total_cost,unit_price,total_price FROM quotes_v2 ORDER BY id DESC LIMIT 30").fetchall()
        self.history.setRowCount(len(rows))
        for i,row in enumerate(rows):
            for j,val in enumerate(row):
                self.history.setItem(i,j,QTableWidgetItem(str(val)))

if __name__=="__main__":
    init_db()
    app=QApplication(sys.argv)
    w=QuoteWindow(); w.show()
    sys.exit(app.exec())
