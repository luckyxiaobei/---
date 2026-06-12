<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11+-blue" alt="Python">
  <img src="https://img.shields.io/badge/FastAPI-0.111-009688" alt="FastAPI">
  <img src="https://img.shields.io/badge/Next.js-14-000000" alt="Next.js">
  <img src="https://img.shields.io/badge/PostgreSQL-16-336791" alt="PostgreSQL">
  <img src="https://img.shields.io/badge/React-18-61DAFB" alt="React">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="License">
</p>

<div align="center">

# 🐉 一进二龙头猎手 · Dragon Hunter

**A 股短线情绪量化系统** — 从题材热度、连板梯队到盘中实时信号，全链路量化龙头交易策略。

</div>

---

## 概览

龙头猎手是一套面向 A 股短线交易的量化系统，覆盖 **数据采集 → 题材分析 → 策略评分 → 盘中监控 → 自动交易** 的完整链路。核心围绕「一进二」连板策略，辅以龙头识别、弱转强、题材热度等模型，提供回测验证与实盘执行能力。

## 功能模块

| 模块 | 说明 |
|------|------|
| 🧠 **策略引擎** | 一进二选股、龙头识别打分 (5 维度)、弱转强反包、盘中买入信号 |
| 📊 **题材热度** | 题材板块涨停数/梯队/资金流向 → 综合热度评分 |
| 🕐 **盘中监控** | 1.2s 高频轮询腾讯行情 → WebSocket 实时推送到前端 |
| 📈 **行情看板** | K 线图、分时图、大单资金流、日内买卖信号 |
| ⚙️ **回测引擎** | 多日回测、止盈止损、胜率/盈亏比/夏普比 |
| 🤖 **自动交易** | 对接 miniQMT (xtquant) 实现自动下单与风控 |
| 🔔 **多通道预警** | 微信/钉钉/Telegram/邮件推送 |
| 📆 **定时任务** | Celery Beat 自动采集日K/分钟K/涨停池/题材数据 |

## 架构

```text
┌─────────────────────────────────────────────────────────────┐
│                        Frontend (Next.js)                    │
│   Dashboard · K线 · 一进二列表 · 龙头排行 · 回测 · 题材热度   │
└──────────────────────┬──────────────────────────────────────┘
                       │ HTTP / WebSocket
┌──────────────────────▼──────────────────────────────────────┐
│                   Backend (FastAPI)                          │
│   Market / Stocks / Concepts / Strategy / Backtest / Alerts │
└────┬──────────┬──────────┬──────────┬──────────────────────┬┘
     │          │          │          │                      │
  ┌──▼──┐   ┌──▼──┐   ┌──▼──┐   ┌──▼──┐              ┌────▼────┐
  │Redis│   │Rabbit│   │Postgres  │Celery Worker      │  QMT    │
  │     │   │  MQ  │   │          │(采集/策略)        │(xtquant)│
  └─────┘   └──────┘   └─────────┘                   └─────────┘
```

### 技术栈

**后端**
- [FastAPI](https://fastapi.tiangolo.com/) — 异步 REST + WebSocket
- [SQLAlchemy](https://www.sqlalchemy.org/) 2.0 + asyncpg — 数据库 ORM
- [Celery](https://docs.celeryq.dev/) — 分布式任务队列
- [RabbitMQ](https://www.rabbitmq.com/) — 消息代理
- [Redis](https://redis.io/) — 缓存/消息中间件
- [PostgreSQL](https://www.postgresql.org/) 16 — 主存储
- [Akshare](https://akshare.akfamily.xyz/) / [Tushare](https://tushare.pro/) — 数据源

**前端**
- [Next.js](https://nextjs.org/) 14 — React SSR 框架
- [TypeScript](https://www.typescriptlang.org/) + Tailwind CSS
- [lightweight-charts](https://www.tradingview.com/lightweight-charts/) — K 线图表
- [Recharts](https://recharts.org/) — 统计图表
- [lucide-react](https://lucide.dev/) — 图标库

## 快速开始

### 前置条件

- Docker & Docker Compose

### 启动

```bash
git clone https://github.com/your-username/dragon-hunter.git
cd dragon-hunter

cp .env.example .env
# 编辑 .env，填入 Tushare Token 等

docker compose up -d
```

启动后访问:
- 前端: http://localhost:3000
- API 文档: http://localhost:8000/docs
- RabbitMQ 管理: http://localhost:15672 (dragon / dragon_hunter_2026)

### 数据初始化

系统自动通过 Celery Beat 定时采集数据。也可手动触发首次采集：

```bash
docker exec dragon-hunter-backend-1 python -c "
from app.tasks.collector_tasks import collect_daily_kline, collect_limit_up, collect_concepts
collect_daily_kline()
collect_limit_up()
collect_concepts()
"
```

## 核心策略

### 🥇 一进二 (First → Second Board)

昨日首板 → 今日晋级二板的选股模型：
- 排除一字板，要求换手率 > 8%
- 封单金额 > 2000 万，10:30 前涨停
- 叠加题材热度评分，综合排序

### 🐉 龙头识别 (Dragon Identification)

5 维度打分模型：

| 维度 | 权重 | 说明 |
|------|------|------|
| **空间高度** | 30% | 连板数越高分越高 |
| **领涨地位** | 25% | 板块内最早涨停 + 板数最高 |
| **封板质量** | 20% | 封单金额 / 炸板次数 |
| **成交额** | 15% | 大资金参与度 |
| **换手率** | 10% | 合理的换手接力 |

最终评级：🟢 首板 → 🔵 准龙 → 🟡 小龙 → 🔴 真龙

### 🔁 弱转强 (Weak → Strong)

前期连板 → 今日断板/炸板 → 资金承接良好 → 次日反包预期

### ⚡ 盘中信号 (Intraday Buy Signal)

腾讯行情 1.2s 轮询 → 实时计算拉升速度、大单强度、封板距离 → WebSocket 推送

## 项目结构

```text
├── backend/
│   ├── app/
│   │   ├── api/          # REST 接口
│   │   ├── collectors/   # 数据采集 (日K/分钟K/涨停/题材/分笔)
│   │   ├── models/       # SQLAlchemy 模型
│   │   ├── services/     # 核心业务 (策略/识别/回测/交易)
│   │   ├── tasks/        # Celery 定时任务
│   │   └── utils/        # 工具函数
│   ├── alembic/          # 数据库迁移
│   └── tests/            # 测试
├── frontend/
│   └── src/
│       ├── app/          # 页面路由
│       ├── components/   # UI 组件
│       ├── lib/          # API 封装
│       ├── services/     # WebSocket 客户端
│       └── types/        # TypeScript 类型
├── nginx/                # Nginx 反向代理配置
├── docker-compose.yml    # Docker 编排
└── .env.example          # 环境变量模板
```

## 免责声明

本项目仅供学习和研究，不构成任何投资建议。股市有风险，投资需谨慎。使用本系统进行实盘交易产生的盈亏，项目作者不承担任何责任。
