# 一进二龙头猎手 · 小白使用教程

> 手把手教你从零搭建 A 股短线量化系统

---

## 目录

1. [这是什么东西？](#1-这是什么东西)
2. [你需要准备什么？](#2-你需要准备什么)
3. [一键安装（最简单的方式）](#3-一键安装最简单的方式)
4. [手动安装（一步一步来）](#4-手动安装一步一步来)
5. [运行系统](#5-运行系统)
6. [看懂页面](#6-看懂页面)
7. [每天怎么用](#7-每天怎么用)
8. [常见问题](#8-常见问题)

---

## 1. 这是什么东西？

**一进二龙头猎手** 是一个帮你找 A 股短线机会的工具。

它的核心逻辑是：

每天早上开盘前 → 自动扫描全市场 4000 多只股票 → 找出昨天第一次涨停的股票 → 打分排名 → 告诉你哪些今天最可能继续涨停

你不需要自己盯盘，系统会自动帮你算好。

---

## 2. 你需要准备什么？

### 最低配置（免费试用）

| 项目 | 要求 |
|------|------|
| 电脑 | 能上网的 Windows/Mac/Linux |
| 网络 | 能访问互联网 |
| 时间 | 30 分钟安装时间 |
| 费用 | 0 元 |

### 完整配置（上线实盘）

| 项目 | 说明 |
|------|------|
| 服务器 | Linux VPS，建议 4 核 8G |
| Tushare Token | 去 [tushare.pro](https://tushare.pro) 免费注册获取 |
| QMT 客户端 | 券商版 QMT（开通后才有实盘交易能力） |
| 域名 | 可选，用于外网访问 |

### 需要安装的软件

按照难度排列：

```
① Docker Desktop（推荐，最简单）
   或
① Python 3.11+ ② Node.js 20+ ③ PostgreSQL 16 ④ Redis 7 ⑤ RabbitMQ
```

**如果你不想折腾环境，直接用 ① Docker 就够了。**

---

## 3. 一键安装（最简单的方式）

### 第 1 步：安装 Docker Desktop

**Windows 用户：**
1. 打开浏览器，访问 https://www.docker.com/products/docker-desktop/
2. 点击 "Download for Windows"
3. 下载完成后双击安装（一路点「下一步」就行）
4. 安装完成后重启电脑
5. 启动 Docker Desktop（桌面上会有一个鲸鱼图标）

**Mac 用户：**
1. 访问 https://www.docker.com/products/docker-desktop/
2. 下载 Mac 版本
3. 安装后启动

### 第 2 步：下载项目

打开终端（Windows 按 `Win+R` 输入 `cmd`，Mac 打开「终端」）：

```bash
# 进入你想放项目的目录（比如桌面）
cd Desktop

# 从你收到的项目压缩包解压，或者直接 cd 到 dragon-hunter 目录

# 进入项目
cd dragon-hunter
```

### 第 3 步：配置账户

在项目文件夹里找到 `.env.example` 文件，重命名为 `.env`。

用记事本打开 `.env`，找到这一行：

```
TUSHARE_TOKEN=your_tushare_token_here
```

**获取 Tushare Token：**
1. 打开 https://tushare.pro
2. 点右上角「注册」
3. 注册成功后登录
4. 在个人中心找到「接口 Token」
5. 复制那一串字符
6. 粘贴到 `.env` 文件里替换 `your_tushare_token_here`

其他配置暂时可以不动。

### 第 4 步：启动系统

在终端里输入：

```bash
docker-compose up -d
```

第一次运行会下载一些文件，大概需要 5-10 分钟，取决于你的网速。

看到类似这样的输出说明成功了：

```
Creating postgres ... done
Creating redis ... done
Creating rabbitmq ... done
Creating backend ... done
Creating frontend ... done
Creating nginx ... done
```

### 第 5 步：打开页面

打开浏览器，访问：http://localhost

你就能看到系统界面了！

---

## 4. 手动安装（一步一步来）

如果你不想用 Docker，或者想自己在本地开发，可以按照下面的步骤来。

### 第 1 步：安装 Python

**Windows 用户：**
1. 打开 https://www.python.org/downloads/
2. 下载 Python 3.11 或 3.12
3. 安装时**一定要勾选** "Add Python to PATH"
4. 安装完成后，打开 cmd 输入 `python --version`，看到版本号说明成功

**Mac 用户：**
```bash
brew install python@3.11
```

### 第 2 步：安装 Node.js

1. 打开 https://nodejs.org/
2. 下载 LTS 版本（左边那个）
3. 直接安装，一路默认

### 第 3 步：安装 PostgreSQL 数据库

**Windows 用户：**
1. 打开 https://www.postgresql.org/download/windows/
2. 下载安装程序
3. 安装时记住你设置的密码
4. 安装完成后打开 pgAdmin 或命令行

**Mac 用户：**
```bash
brew install postgresql@16
brew services start postgresql@16
```

创建数据库：
```bash
# 连接 PostgreSQL
psql -U postgres

# 创建数据库和用户（在 psql 里执行）
CREATE DATABASE dragon_hunter;
CREATE USER dragon WITH PASSWORD 'dragon_hunter_2026';
GRANT ALL PRIVILEGES ON DATABASE dragon_hunter TO dragon;
\q
```

### 第 4 步：安装 Redis

**Windows 用户：**
从 https://github.com/microsoftarchive/redis/releases 下载安装包

**Mac 用户：**
```bash
brew install redis
brew services start redis
```

### 第 5 步：安装 RabbitMQ

**Windows 用户：**
1. 下载 https://www.erlang.org/downloads （Erlang，RabbitMQ 的前置依赖）
2. 下载 https://www.rabbitmq.com/install-windows.html
3. 安装 Erlang 再安装 RabbitMQ

**Mac 用户：**
```bash
brew install rabbitmq
brew services start rabbitmq
```

### 第 6 步：启动后端

```bash
# 进入后端目录
cd dragon-hunter/backend

# 创建虚拟环境（推荐）
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate
# Mac:
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 初始化数据库
alembic upgrade head

# 启动后端
uvicorn app:app --reload --port 8000
```

看到 `Uvicorn running on http://127.0.0.1:8000` 说明后端启动成功。

### 第 7 步：启动前端

新开一个终端：

```bash
# 进入前端目录
cd dragon-hunter/frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

看到 `ready - started server on http://localhost:3000` 说明前端启动成功。

### 第 8 步：打开页面

浏览器访问 http://localhost:3000

---

## 5. 运行系统

### 日常启动（Docker 方式）

```bash
# 进入项目目录
cd dragon-hunter

# 启动所有服务
docker-compose up -d

# 查看运行状态
docker-compose ps

# 查看日志
docker-compose logs -f backend

# 停止所有服务
docker-compose down
```

### 日常启动（手动方式）

每次需要开 3 个终端窗口：

```
终端 1: 启动后端
cd dragon-hunter/backend
venv\Scripts\activate
uvicorn app:app --reload --port 8000

终端 2: 启动 Celery（后台任务）
cd dragon-hunter/backend
venv\Scripts\activate
celery -A app.celery_app worker --loglevel=info

终端 3: 启动前端
cd dragon-hunter/frontend
npm run dev
```

### 查看 API 是否正常

浏览器访问 http://localhost:8000/api/health

应该返回：
```json
{"status": "ok", "app": "一进二龙头猎手", "version": "1.0.0"}
```

---

## 6. 看懂页面

### 首页 - 看盘

打开 http://localhost 看到的就是首页。

**上半部分：市场情绪**

```
┌──────────────────────────────────────────────────┐
│  市场情绪                    温度: 热    68 分   │
├──────────┬──────────┬──────────┬──────────┬──────┤
│  涨停数  │  跌停数  │  连板数  │  炸板率  │ 情绪 │
│   32     │    2     │   18    │  23.5%  │  68  │
└──────────┴──────────┴──────────┴──────────┴──────┘
```

- **涨停数**：今天有多少只股票涨停了。越多说明市场越强。
- **跌停数**：今天有多少只股票跌停了。越多说明市场越差。
- **连板数**：连续两天以上涨停的股票数量。
- **炸板率**：涨停后又被打开的比率。越低说明封板质量越好。
- **温度**：整体市场情绪。热=适合交易，冷=建议空仓。

**下半部分：选股结果**

有三个选项卡可以切换：

- **一进二**：昨天首板的股票，今天有望继续涨停的候选
- **弱转强**：竞价阶段表现出从弱转强的股票
- **龙头识别**：当前市场上的龙头股排行榜

每一行代表一只股票：
```
排名 │ 名称        │ 评分 │ 等级 │ 选股理由
  1  │ 达实智能    │  95  │  S   │ 封单1.2亿, 炸板0次...
  2  │ 科大讯飞    │  88  │  A   │ AI题材热度第一...
```

**等级含义：**
- **S 级**：强烈推荐，大概率连板
- **A 级**：值得重点关注
- **B 级**：观察即可
- **C 级**：一般，谨慎

**右侧：题材热度排行**

```
题材热度排行
─────────────────
1. 机器人      98 分  ████████████████████
2. AI应用      95 分  ████████████████████
3. 算力        89 分  ███████████████████
```

告诉你当前市场上哪些概念最热，涨停股票最多。

### 其他页面

| 页面 | 功能 |
|------|------|
| **题材** | 全市场题材热度完整排行榜 |
| **回测** | 查看策略历史回测结果 |
| **模拟盘** | 运行自己的回测（选时间、设资金） |
| **K线** | 查看个股走势图 |
| **查询** | 搜索股票代码 |

---

## 7. 每天怎么用

### 09:15 - 竞价准备

系统会自动推送竞价预警到你的微信/Telegram（需要配置）。
不配置推送的话，直接打开网页看就行。

### 09:25 - 看竞价结果

打开首页 → 切换到「弱转强」选项卡
看看有没有竞价金额大、高开 2%-6% 的股票

### 09:30 - 开盘

打开首页 → 「一进二」选项卡
看 S 级和 A 级的股票

### 15:00 - 收盘后

系统自动采集收盘数据、运行策略。
你也可以手动点右上角的「刷新」按钮。

### 17:00 - 看选股结果

系统会推送今日选股结果。
打开网页看「一进二」页面，里面有每只股票的评分和理由。

### 选股了怎么操作？

系统是**选股工具**，不是自动交易软件（除非你配置了 QMT 实盘）。

普通用法：
1. 每天看系统推荐的股票
2. 结合你自己的判断决定是否买入
3. 可以用「模拟盘」功能验证策略效果

高级用法（配置 QMT 后）：
1. 系统自动下单
2. 自动止盈止损
3. 自动风控

---

## 8. 常见问题

### Q：系统是免费的吗？

核心功能免费。数据源 AkShare 免费，Tushare 免费注册。只有实盘交易需要券商 QMT 客户端。

### Q：我什么都不懂，能用吗？

能。Docker 一键安装后打开网页就能看结果。不需要写代码。

### Q：系统能保证赚钱吗？

**不能。** 任何股票交易系统都不能保证赚钱。这个系统只是帮你分析和筛选，最终决策和风险需要你自己承担。

### Q：数据更新频率？

- 日线：每天 16:00 更新
- 涨停数据：盘中每分钟更新，收盘后全量
- 分钟线：每分钟更新
- 题材热度：盘中每 5 分钟更新

### Q：为什么页面上没数据？

第一次启动需要等数据采集。可以手动触发：
```
访问 http://localhost:8000/api/strategy/run-all
```
或者等一天，系统会自动采集。

### Q：手机能看吗？

能。手机浏览器打开 http://你的IP 即可。页面自适应手机屏幕。

也可以配置 Telegram Bot，在手机上接收推送消息。

### Q：怎么配微信推送？

1. 注册企业微信
2. 创建一个机器人
3. 复制 Webhook URL
4. 粘贴到 `.env` 文件的 `WECHAT_WEBHOOK_URL=` 后面
5. 重启系统

### Q：出错了怎么办？

1. 看日志：`docker-compose logs -f backend`
2. 检查 `.env` 配置是否正确
3. 检查 Tushare Token 是否有效
4. 重启试试：`docker-compose restart`

---

## 技术架构一览

```
┌─────────────┐      ┌──────────────┐      ┌─────────────┐
│  浏览器      │◄────►│   Nginx     │◄────►│  Next.js    │
│  (你)        │      │   (80端口)  │      │  (前端页面) │
└─────────────┘      └──────┬───────┘      └─────────────┘
                            │
                     ┌──────▼───────┐
                     │  FastAPI     │  ← 你在这里加新策略
                     │  (后端API)   │
                     └──────┬───────┘
                            │
              ┌─────────────┼──────────────┐
              │             │              │
       ┌──────▼────┐ ┌─────▼─────┐ ┌──────▼──────┐
       │ PostgreSQL│ │   Redis   │ │  RabbitMQ   │
       │ (存数据)  │ │  (缓存)   │ │  (消息队列) │
       └──────┬────┘ └───────────┘ └──────┬───────┘
              │                           │
       ┌──────▼────┐              ┌───────▼──────┐
       │  Celery   │              │  Celery Beat │
       │ (执行任务)│              │  (定时触发)  │
       └───────────┘              └──────────────┘

数据来源:
┌──────────┐  ┌──────────┐  ┌──────────┐
│ Tushare  │  │ AkShare  │  │  xtquant │
│ (日线)   │  │ (分钟线) │  │ (实盘)   │
└──────────┘  └──────────┘  └──────────┘
```

---

*教程版本 1.0 · 2026-06-09*
*有问题欢迎提出，我会持续更新这份文档*
