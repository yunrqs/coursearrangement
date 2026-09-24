# 智能校园课程排课与调度系统

软件工程课程实践项目（综合类）。面向学校课程安排场景，实现课程、教师、班级、教室、时间段等信息管理，并通过**模拟退火算法**自动生成无冲突课表。

## 技术栈

| 层 | 技术 |
|----|------|
| 前端 | Vue 3 + Vite + Element Plus |
| 后端 | Python 3.11 + FastAPI + Uvicorn |
| ORM | SQLAlchemy 2.0 |
| 数据库 | MySQL 8（驱动 PyMySQL） |
| 算法 | 模拟退火（Simulated Annealing） |

## 目录结构

```
course/
├── backend/            # FastAPI 后端
│   ├── app/
│   │   ├── main.py     # 应用入口
│   │   ├── core/       # 配置、数据库连接
│   │   ├── models/     # SQLAlchemy 数据模型
│   │   ├── schemas/    # Pydantic 数据校验
│   │   ├── api/        # 路由（接口）
│   │   └── algorithm/  # 模拟退火排课算法
│   └── requirements.txt
├── frontend/           # Vue 3 前端（搭档负责）
├── docs/               # 过程文档（需求/设计/测试等）
└── README.md
```

## 成员分工

| 成员 | 主责 | 具体内容 |
|------|------|---------|
| 成员A（后端） | 后端 + 算法 | 数据库设计、FastAPI 全部接口、模拟退火排课算法、接口/算法单测、部署 |
| 成员B（前端） | 前端 + 测试/文档 | Vue 3 页面、课表可视化、用户与权限界面、接口联调、系统测试、需求/设计文档 |

### 全程协作事项
- 需求分析、用例图（一起，B 主写）
- 数据库 ER 模型（A 出模型，B 评审并整理进文档）
- **排课结果接口契约**（A/B 必须一起定，否则前后端连不上）
- 算法实验报告（A 出数据，图表分析一起写）
- 性能测试、答辩 PPT（一起）

## 分支策略

- `main`：稳定可运行版本，只接受合并
- `dev`：开发主线，功能分支合并目标
- 功能分支命名：`feature/xxx`（如 `feature/teacher-crud`、`feature/sa-scheduler`）

提交信息约定：`<type>: <简述>`，type 取 `feat` / `fix` / `docs` / `refactor` / `test` / `chore`。

## 快速开始

后端：
```bash
cd backend
pip install -r requirements.txt
# 配置数据库连接（见 backend/.env.example）
uvicorn app.main:app --reload
```

前端：
```bash
cd frontend
npm install
npm run dev
```