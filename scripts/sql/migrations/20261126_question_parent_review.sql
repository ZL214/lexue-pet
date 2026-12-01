-- 2026-11-26 家长/管理员加题与审核：question 表扩展
-- 适用：已有 lexue_pet 数据库（一次性执行）
USE lexue_pet;

SET NAMES utf8mb4;
SET time_zone = '+00:00';

ALTER TABLE question
  MODIFY COLUMN created_by_admin_id BIGINT UNSIGNED NULL COMMENT '创建管理员 ID（管理员创建时填写；家长投稿时为空）',
  MODIFY COLUMN status ENUM('draft','pending','approved','offline','rejected','withdrawn') NOT NULL DEFAULT 'draft' COMMENT '状态：draft=草稿，pending=待审核，approved=已上架，offline=已下架，rejected=驳回，withdrawn=家长撤回',
  ADD COLUMN created_by_parent_id BIGINT UNSIGNED NULL COMMENT '创建家长 ID（家长投稿时填写）' AFTER created_by_admin_id,
  ADD COLUMN owner_child_id BIGINT UNSIGNED NULL COMMENT '归属孩子 ID（家长待审题仅该孩子可用；公共题为空）' AFTER created_by_parent_id,
  ADD COLUMN review_note VARCHAR(255) NULL COMMENT '审核意见（驳回原因、撤回说明等）' AFTER reviewed_at,
  ADD KEY idx_question_parent (created_by_parent_id),
  ADD KEY idx_question_owner_status (owner_child_id, status);
