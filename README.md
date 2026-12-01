# 乐学萌宠（Lexue Pet）

面向小学二年级学生的数学学习应用：学生端小程序（uni-app H5 / 微信小程序）、家长端与管理后台三端一体，结合大模型拍照/语音辅导与宠物养成游戏化激励。后端已实现 81 个接口，内置 415 道题库与 4 篇学习资料（RAG 混合检索）。

## 主要功能

- **学生端**：知识点与学习资料、今日任务、四类客观题判分（首答/重做/幂等）、错题本与复习掌握、积分与成长奖励、萌宠养成（领养/喂养/抚摸/换装/徽章）、拍照与语音辅导（识别确认 → 分步提示 → 语音播放）
- **家长端**：PIN 进入、学习统计概览、知识点表现、辅导摘要、学习总结、计划配置、反馈、自建题投稿（审核后进入孩子任务）
- **管理后台**：管理员登录、题库审核与编辑、知识点与资料管理、规则配置、徽章与外观、反馈处理、AI/审计日志
- **AI 辅导**：Milvus 稠密向量 + BM25 中文混合检索（RAG）、本地 Ollama 文本/视觉模型、DashScope ASR、Edge TTS 语音；模型不可用时自动降级为题库解析

## 技术栈

| 层 | 技术 |
|---|---|
| 后端 | Python 3.12 · FastAPI · SQLAlchemy(async) · uv |
| 存储 | MySQL 8（25 张表）· Milvus（混合检索） |
| AI | LangChain · Ollama（qwen3 / Qwen3-VL / qwen3-embedding）· DashScope（ASR）· Edge TTS |
| 前端 | uni-app + Vue 3（小程序 / H5）· Vue 3 + Vite + Ant Design Vue（管理后台） |
| 测试 | pytest · 接口只读/越权/一致性/本地多模态验收脚本 |

## 目录结构

```
apps/
  miniapp/          学生端 + 家长端（uni-app，H5 / 微信小程序）
  admin-web/        管理后台（Vue 3 + Ant Design Vue）
server/
  app/              FastAPI 业务代码（modules/ 按领域划分，agents/ 为 AI 能力入口）
  scripts/          种子数据、题库导入、索引构建等脚本
  tests/            pytest 与验收脚本
data/               内容资产：题库 CSV/JSON、学习资料
docs/               需求、设计（01~05）、测试流程、开发进度
prototype/          页面原型
scripts/sql/        MySQL 建表 SQL
```

## 快速开始

### 1. 数据库

MySQL 8 创建 `lexue_pet` 数据库，导入建表脚本 `scripts/sql/schema.sql`。

### 2. 后端

```bash
cd server
cp .env.example .env                     # 按需填写配置；密钥只放本机 .env，不入库
uv sync
uv run python scripts/seed_data.py       # 种子数据（演示账号、知识点、规则等）
uv run python scripts/import_question_bank.py
uv run python -m app.main                # http://127.0.0.1:8000，健康检查 /health
```

接口文档：`http://127.0.0.1:8000/docs`

### 3. 管理后台

```bash
cd apps/admin-web
npm install
npm run dev                              # http://127.0.0.1:5180
```

演示账号：`admin` / `Admin@123`

### 4. 小程序 / H5

```bash
cd apps/miniapp
npm install
npm run dev:h5                           # 浏览器 H5，默认 http://localhost:5175
npm run dev:mp-weixin                    # 微信小程序产物：dist/dev/mp-weixin
```

模拟家长 PIN 默认 `1234`。

## AI 能力配置

- 默认使用本地 Ollama：`qwen3:4b-instruct`（文本提示）、`Qwen3-VL-4B`（拍照识题）、`qwen3-embedding:0.6b`（嵌入，1024 维）
- ASR 使用 DashScope `qwen3-asr-flash`（需在 `server/.env` 填 `DASHSCOPE_API_KEY`）；TTS 默认免费 Edge TTS
- 学习资料写入 Milvus：`cd server && uv run python scripts/build_index.py`
- 以上均为可选依赖：未配置时辅导能力自动降级，不影响答题/判分/错题等核心功能

## 测试

```bash
cd server
uv run pytest -q
uv run python tests/acceptance_api_readonly.py
uv run python tests/acceptance_api_ownership.py
uv run python tests/audit_consistency_readonly.py
```

手工测试步骤见 `docs/测试流程.md`。

## 文档索引

- 需求文档：`docs/需求文档.md`
- 设计文档：`docs/design/01.功能模块梳理.md` ~ `05.设计方案评审结果.md`
- 数据库设计：`docs/design/03.数据库设计.md`，建表 SQL：`scripts/sql/schema.sql`
- API 设计：`docs/design/04.API接口设计.md`
- 测试流程：`docs/测试流程.md`
- 开发进度：`docs/开发进度与后续步骤.md`

## 说明

- 仓库不包含任何密钥：`server/.env` 已被 `.gitignore` 排除，请基于 `server/.env.example` 自行配置。
- 运行期上传文件（`server/var/`）、依赖目录（`node_modules/`、`.venv/`）、构建产物（`dist/`）均不入库。
