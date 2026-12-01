# data 目录

本目录存放内容资产，与运行期上传文件（`server/var/`）分开。

```
data/
├─ question_bank/
│  ├─ questions.csv     题库导入文件（MySQL question 表）
│  ├─ questions.json    同内容 JSON，便于脚本处理
│  └─ sources.md        题型参考来源
└─ materials/
   ├─ add100.md         100以内加减法学习资料
   ├─ mul.md            表内乘除学习资料
   ├─ length.md         长度单位学习资料
   ├─ time.md           认识时间学习资料
   ├─ qtype_oral.md     二年级口算题（含解析）
   ├─ qtype_vertical.md 二年级竖式计算题（含解析）
   ├─ qtype_fill.md     二年级填空题（含解析）
   ├─ qtype_choice.md   二年级选择题（含解析）
   ├─ qtype_judge.md    二年级判断题（含解析）
   └─ qtype_application.md 二年级应用题（含解析）
```

## 数据去向

- **题库**：结构化数据，导入 MySQL `question` 表，用于判分、组卷、错题、解析展示。
- **规则生成题**：`add100`/`mul` 的口算与竖式由 `server/scripts/generate_question_pool.py` 直接写入 MySQL，来源标记为 `generated`；不落在 data/，不走向量库。
- **学习资料**：正文保存在 MySQL `knowledge_material`；切块后用 Ollama 嵌入写入 Milvus `math_rag` 库的 `lexue_pet_materials` 集合，字段为 `text` + `dense` + `sparse`，检索时同时使用 BM25 中文关键词与稠密向量，供辅导混合召回。
- **向量库不存题库**：向量库存的是学习资料的正文块与元数据，不是标准答案；模板题不需要 RAG/LLM。

## 常用命令

```bash
cd server
uv run python scripts/build_question_bank.py          # 生成题库 CSV/JSON
uv run python scripts/import_question_bank.py         # 导入 MySQL（按题干去重）
uv run python scripts/generate_question_pool.py       # 生成规则题池（默认 300 道）
uv run python scripts/build_index.py                  # 把 approved 资料写入 Milvus（稠密 + BM25 混合索引）
```
