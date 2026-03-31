# SmartLedger — 智能财务数据分析平台

> 一站式财务数据管理、智能分类、报表生成与可视化分析工具，帮助财务人员大幅提升工作效率。

## ✨ 功能特性

### 📊 智能仪表盘
- 收入/支出/净利润实时汇总
- 月度收支趋势图表
- 费用分类占比分析
- 关键财务指标自动计算（净利润率、收入支出比、环比增长等）
- 异常交易自动预警

### 📁 数据管理
- 支持上传 Excel (.xlsx/.xls) 和 CSV 文件
- 智能识别列映射（日期、描述、金额、借贷方等）
- 自动支持 UTF-8 / GBK 编码
- 基于关键词的智能交易分类（15+ 内置分类规则）
- 交易记录搜索、筛选、分页浏览
- 一键生成演示数据

### 📑 财务报表
- **利润表** — 收入/支出分类汇总，净利润计算
- **费用明细表** — 逐笔费用记录与分类统计
- **月度收支汇总** — 全年12个月收支对比
- 报表内嵌 ECharts 可视化图表
- 一键导出 Excel 文件

### 🔍 智能分析
- 基于关键词匹配的自动交易分类
- 异常金额检测（3σ 统计方法）
- 重复记录识别
- 财务健康度指标评估

## 🛠️ 技术栈

| 层级 | 技术 |
|------|------|
| 后端框架 | Python FastAPI |
| 数据库 | SQLite + SQLAlchemy ORM |
| 数据处理 | Pandas + NumPy |
| 前端渲染 | Jinja2 模板 |
| 数据可视化 | Apache ECharts 5 |
| UI 图标 | Remix Icon |
| 报表导出 | XlsxWriter |

## 🚀 快速开始

### 环境要求
- Python 3.10+

### 安装步骤

```bash
# 1. 克隆仓库
git clone https://github.com/your-username/SmartLedger.git
cd SmartLedger

# 2. 创建虚拟环境
python -m venv venv
source venv/bin/activate   # Linux/Mac
venv\Scripts\activate      # Windows

# 3. 安装依赖
pip install -r requirements.txt

# 4. 启动应用
python run.py
```

启动后访问 http://127.0.0.1:8000

### 快速体验

首次访问仪表盘页面，点击右上角 **"生成演示数据"** 按钮，系统会自动生成全年 300 条模拟财务数据，即可体验完整功能。

## 📁 项目结构

```
SmartLedger/
├── app/
│   ├── main.py                 # FastAPI 应用入口
│   ├── database.py             # 数据库配置
│   ├── models.py               # 数据模型
│   ├── routers/
│   │   ├── dashboard.py        # 仪表盘路由
│   │   ├── upload.py           # 数据上传路由
│   │   └── reports.py          # 报表路由
│   ├── services/
│   │   ├── classifier.py       # 智能分类服务
│   │   ├── report_generator.py # 报表生成服务
│   │   └── analyzer.py         # 数据分析服务
│   ├── templates/              # Jinja2 HTML模板
│   │   ├── base.html
│   │   ├── dashboard.html
│   │   ├── upload.html
│   │   └── reports.html
│   └── static/
│       ├── css/style.css       # 全局样式
│       └── js/
│           ├── dashboard.js    # 仪表盘交互
│           └── upload.js       # 上传页交互
├── requirements.txt
├── run.py                      # 启动脚本
└── README.md
```

## 📋 支持的数据格式

上传的 Excel/CSV 文件应包含以下列（系统会自动识别列名）：

| 列名 | 是否必需 | 说明 |
|------|----------|------|
| 描述/摘要 | ✅ 必需 | 交易描述，用于智能分类 |
| 金额 | 建议 | 交易金额，支持借方/贷方双列 |
| 日期 | 建议 | 交易日期 |
| 账户/科目 | 可选 | 会计科目 |
| 备注 | 可选 | 附加说明 |

## 📄 License

MIT License
