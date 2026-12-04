-- 2026-12-05：任务模板支持「次日生效」
-- 背景：BR-04 要求「模板修改次日生效」。家长保存模板时先写入 pending_*，
--       到 pending_effective_date（Asia/Shanghai 自然日）后由应用层提升为生效值。
-- 说明：只新增可空列，不改动既有数据；无物理外键。

ALTER TABLE task_template
  ADD COLUMN pending_practice_count TINYINT UNSIGNED NULL COMMENT '待生效练习题数（次日生效）' AFTER review_count,
  ADD COLUMN pending_review_count TINYINT UNSIGNED NULL COMMENT '待生效复习题数（次日生效）' AFTER pending_practice_count,
  ADD COLUMN pending_knowledge_point_ids JSON NULL COMMENT '待生效知识点 ID 数组（次日生效）' AFTER pending_review_count,
  ADD COLUMN pending_effective_date DATE NULL COMMENT '待生效日期（Asia/Shanghai 自然日）' AFTER pending_knowledge_point_ids,
  ADD COLUMN pending_updated_at DATETIME(3) NULL COMMENT '待生效配置写入时间（UTC）' AFTER pending_effective_date;