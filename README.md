# 乐学萌宠（Lexue Pet）

面向小学二年级学生的数学学习应用：学生端小程序（uni-app H5 / 微信小程序）、家长端与管理后台三端一体，结合大模型拍照/语音辅导与宠物养成游戏化激励。后端已实现 81 个接口（另有 1 个 AI 出题草稿扩展接口 `POST /admin/questions/draft`），内置 415 道题库与 4 篇学习资料（RAG 混合检索）。

## 主要功能

- **学生端**：知识点与学习资料、今日任务、四类客观题判分（首答/重做/幂等）、错题本与复习掌握、积分与成长奖励、萌宠养成（领养/喂养/抚摸/换装/徽章）、拍照与语音辅导（识别确认 → 分步提示 → 语音播放）
- **家长端**：PIN 进入、学习统计概览、知识点表现、辅导摘要、学习总结、计划配置、反馈、自建题投稿（审核后进入孩子任务）
- **管理后台**：管理员登录、题库审核与编辑、知识点与资料管理、规则配置、徽章与外观、反馈处理、AI/审计日志
- **AI 辅导**：Milvus 稠密向量 + BM25 中文混合检索（RAG）、本地 Ollama 文本/视觉模型、DashScope ASR、Edge TTS 语音；拍照识题采用「结构化 VLM + 独立 OCR 文本通道」双通道交叉校验（`ocr_cross_check`），数字不一致自动标记为识别不确定；家长学习总结由 LangChain + 本地文本模型生成，模型不可用时自动降级为规则版

## 技术栈

| 层 | 技术 |
|---|---|
| 后端 | Python 3.12 · FastAPI · SQLAlchemy(async) · uv |
| 存储 | MySQL 8（26 张表）· Milvus（混合检索） |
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

## 设计文档

完整的 需求 / 设计 / 数据库 / API / 测试文档在本地维护，未随仓库发布；建表 SQL 见 `scripts/sql/schema.sql`，数据资产说明见 `data/README.md`。

本地 `docs/` 目录下的交付材料（不随仓库发布）：

| 文档 | 用途 |
|---|---|
| `需求文档.md` / `design/01~05` | 需求、功能模块、架构、数据库、API、评审 |
| `测试流程.md` | 测试环境、用例编号（S/T/P/A/E）、已知边界 |
| `测试报告-2026-12-05-自动化回归.md` | L0–L6 执行结果、缺陷 D-1～D-16 与修复记录、需求增强记录 |
| `验收测试用例表.md` | 自动化 83 项断言 + 手工用例逐条对照（论文附录可用） |
| `需求覆盖矩阵.md` | 课题需求逐条 → 实现位置 → 证据 对照表（答辩问答用） |
| `部署与运行说明.md` | 环境要求、建库、启动、配置项、常见问题 |
| `系统不足与后续展望.md` | 已知边界 B-01～B-07、未验证项 U-01～U-07、改进方向 |
| `答辩演示脚本.md` | 约 12 分钟现场演示流程与风险处置 |
| `答辩问答准备.md` | 21 个高频问题 + 标准回答 + 反问题目 + 答辩前自检清单 |
| `论文格式自检清单.md` | 章节字数统计、图表编号、参考文献格式、提交前 5 步 |
| `易用性观察记录表.md` | 3–5 名二年级学生易用性测试的任务脚本、记录表与伦理要求（未执行） |
| `基于LangChain的乐学萌宠小程序设计与实现.md` | 论文初稿（含待补充文献占位与待确认项） |

> Word / PDF 版本（由 md 转换，含标题层级、表格、页码；表头跨页重复、单行不跨页；mermaid 图为占位并在附录 C 保留源码）：仓库根目录 `论文初稿-乐学萌宠.docx` / `论文初稿-乐学萌宠.pdf`（32 页），转换脚本 `scripts/md_to_docx.py`。

> 答辩 PPT（13 页，16:9，每页含演讲者备注与建议用时）：仓库根目录 `答辩PPT-乐学萌宠.pptx` / `答辩PPT-乐学萌宠.pdf`，生成脚本 `scripts/build_defense_ppt.py`。

## 说明

- 仓库不包含任何密钥：`server/.env` 已被 `.gitignore` 排除，请基于 `server/.env.example` 自行配置。
- 运行期上传文件（`server/var/`）、依赖目录（`node_modules/`、`.venv/`）、构建产物（`dist/`）均不入库。
