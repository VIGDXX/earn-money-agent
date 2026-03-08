# Earn Money Agent - 商机发现 Agent

自动从多个公开数据源采集趋势数据，通过 LLM 分析发现可行的赚钱商机，生成行动纲领，并通过飞书推送结果。

## 快速开始

### 1. 安装依赖

```bash
# 需要 Python 3.12+ 和 uv (https://docs.astral.sh/uv/)
uv sync
```

### 2. 配置环境变量

复制 `.env.example` 为 `.env`，填写必要的 API 凭证：

```bash
cp .env.example .env
```

**必填项：**

| 变量 | 说明 |
|------|------|
| `ARK_API_KEY` | 火山引擎方舟 API Key |
| `ARK_BASE_URL` | 方舟 API 地址 |
| `ARK_MODEL` | 模型名称（如 doubao-pro-256k） |

**通知（至少配一个）：**

| 变量 | 说明 |
|------|------|
| `FEISHU_BOT_WEBHOOK_URL` | 飞书群机器人 Webhook 地址 |
| `FEISHU_BOT_WEBHOOK_SECRET` | Webhook 签名密钥（可选） |
| `FEISHU_APP_ID` | 飞书应用 ID（多维表格需要） |
| `FEISHU_APP_SECRET` | 飞书应用 Secret（多维表格需要） |
| `FEISHU_BITABLE_APP_TOKEN` | 多维表格 App Token |
| `FEISHU_BITABLE_TABLE_ID` | 多维表格 Table ID |

**可选采集器：**

| 变量 | 说明 |
|------|------|
| `REDDIT_CLIENT_ID` / `REDDIT_CLIENT_SECRET` | Reddit API |
| `TWITTER_BEARER_TOKEN` | Twitter API v2 |
| `PRODUCTHUNT_API_TOKEN` | Product Hunt API |

### 3. 运行

```bash
# 单次运行（推荐先用这个测试）
uv run python -m earn_agent --once

# 定时任务模式（默认每天早上 8:00 执行）
uv run python -m earn_agent
```

## 工作原理

```
采集(并行) → 标准化 → 去重(SQLite) → 聚合 → LLM分析评分 → 生成行动纲领 → 通知推送
```

1. **采集**：并行从 HackerNews、GitHub Trending、百度热搜等数据源抓取趋势
2. **标准化**：统一不同数据源的评分体系（0-1 归一化）
3. **去重**：基于 SHA256 指纹避免重复分析
4. **聚合**：跨数据源关联相同主题的趋势信号
5. **LLM 分析**：评估商业潜力，评分并分类
6. **行动纲领**：为高分商机生成具体的执行步骤
7. **通知**：通过飞书机器人推送卡片消息 + 写入多维表格

## 数据源

| 数据源 | 状态 | 需要 API Key |
|--------|------|-------------|
| Hacker News | ✅ 可用 | 否 |
| GitHub Trending | ✅ 可用 | 否 |
| Google Trends | ✅ 可用 | 否 |
| Reddit | ✅ 可用 | 是 |
| Product Hunt | ✅ 可用 | 是 |
| Twitter | ✅ 可用 | 是 |
| Amazon | ✅ 可用 | 否 |
| IndieHacker | ✅ 可用 | 否 |
| 百度热搜 | ✅ 可用 | 否 |
| 抖音热榜 | ✅ 可用 | 否 |
| 微信指数 | 🚧 待实现 | - |
| 小红书 | 🚧 待实现 | - |
| 淘宝/拼多多 | 🚧 待实现 | - |

未配置 API Key 的采集器会自动跳过，不影响其他采集器运行。

## 配置调整

编辑 `config/settings.yaml` 调整非敏感配置：

```yaml
schedule:
  cron: "0 8 * * *"        # 执行频率
  timezone: "Asia/Shanghai"

pipeline:
  min_opportunity_score: 0.6  # 商机最低分数阈值

analysis:
  max_trends_per_run: 50      # 每次分析的最大趋势数
  temperature: 0.7            # LLM 温度
```

## 部署

### Linux 服务器（systemd）

```bash
# 1. 上传项目
rsync -avz --exclude '.venv' --exclude '*.db' ./ deploy@your-server:/opt/earn-money-agent/

# 2. 服务器上安装依赖
cd /opt/earn-money-agent
pip install uv && uv sync

# 3. 配置 .env
cp .env.example .env && vim .env

# 4. 安装并启动服务
sudo cp earn-agent.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable earn-agent   # 开机自启
sudo systemctl start earn-agent    # 启动
```

常用命令：

```bash
sudo systemctl status earn-agent   # 查看状态
sudo journalctl -u earn-agent -f   # 查看日志
sudo systemctl restart earn-agent  # 重启
sudo systemctl stop earn-agent     # 停止
```

崩溃后 30 秒自动重启（`Restart=always`），服务器重启后自动运行（`enable`）。

> 注意：`earn-agent.service` 中默认使用 `User=deploy`，按需修改为实际用户名。

### macOS（launchd）

```bash
cp com.user.earn-agent.plist ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/com.user.earn-agent.plist
```

查看日志：`tail -f earn_agent.log`，停止：`launchctl unload ~/Library/LaunchAgents/com.user.earn-agent.plist`

## 开发

```bash
# 运行测试
uv run pytest tests/ -v

# 代码检查
uv run ruff check src/ tests/

# 类型检查
uv run mypy src/
```

## 项目结构

```
src/earn_agent/
├── __main__.py          # CLI 入口
├── app.py               # 应用生命周期（单次/定时）
├── config/settings.py   # 配置管理
├── models/              # 数据模型
├── collectors/          # 数据采集器（插件化）
├── pipeline/            # 标准化 → 去重 → 聚合
├── analysis/            # LLM 分析引擎
├── notifiers/           # 通知推送（插件化）
├── storage/             # SQLite 存储
├── scheduler/           # 管道编排
└── utils/               # 工具函数
```
