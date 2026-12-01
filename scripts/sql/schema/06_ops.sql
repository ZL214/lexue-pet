-- =========================================================
-- 06 运营域：家长反馈、AI 调用日志、审计日志
-- 无物理外键；parent_id / child_id / tutoring_session_id 等为逻辑关联字段
-- 日志表仅追加，不更新
-- =========================================================

USE lexue_pet;
SET NAMES utf8mb4;
SET time_zone = '+00:00';

CREATE TABLE feedback (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  parent_id BIGINT UNSIGNED NOT NULL COMMENT '提交反馈的家长 ID（逻辑关联 parent_account.id）',
  child_id BIGINT UNSIGNED NOT NULL COMMENT '孩子 ID（逻辑关联 child_profile.id）',
  target_type ENUM('question','tutoring','other') NOT NULL COMMENT '反馈对象：question=题目，tutoring=辅导，other=其他',
  question_id BIGINT UNSIGNED NULL COMMENT '题目 ID（target_type=question 时填写）',
  tutoring_session_id BIGINT UNSIGNED NULL COMMENT '辅导会话 ID（target_type=tutoring 时填写）',
  content TEXT NOT NULL COMMENT '反馈内容',
  status ENUM('pending','processed') NOT NULL DEFAULT 'pending' COMMENT '处理状态：pending=待处理，processed=已处理',
  reply_text TEXT NULL COMMENT '处理意见（回显给家长）',
  handled_by_admin_id BIGINT UNSIGNED NULL COMMENT '处理管理员 ID（逻辑关联 admin_user.id）',
  handled_at DATETIME(3) NULL COMMENT '处理时间（UTC）',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间（UTC）',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间（UTC）',
  PRIMARY KEY (id),
  KEY idx_feedback_status_created (status, created_at),
  KEY idx_feedback_child (child_id),
  KEY idx_feedback_parent (parent_id),
  KEY idx_feedback_question (question_id),
  KEY idx_feedback_session (tutoring_session_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='家长内容反馈与处理结果';

CREATE TABLE ai_call_log (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  request_id VARCHAR(64) NULL COMMENT '请求追踪 ID',
  child_id BIGINT UNSIGNED NULL COMMENT '孩子 ID（逻辑关联 child_profile.id）',
  tutoring_session_id BIGINT UNSIGNED NULL COMMENT '辅导会话 ID（逻辑关联 tutoring_session.id）',
  call_type ENUM('vlm','ocr','asr','tts','llm','embedding') NOT NULL COMMENT '能力类型',
  provider VARCHAR(50) NOT NULL COMMENT '能力提供方，例如 dashscope / ollama / paddleocr',
  model VARCHAR(100) NULL COMMENT '模型或能力名称',
  status ENUM('success','degraded','failed') NOT NULL COMMENT '结果：success=成功，degraded=降级，failed=失败',
  latency_ms INT UNSIGNED NULL COMMENT '耗时（毫秒）',
  error_code VARCHAR(50) NULL COMMENT '错误码（失败或降级时）',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间（UTC）',
  PRIMARY KEY (id),
  KEY idx_ai_call_log_created (created_at),
  KEY idx_ai_call_log_type_status (call_type, status),
  KEY idx_ai_call_log_session (tutoring_session_id),
  KEY idx_ai_call_log_child_created (child_id, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='AI 能力调用与降级日志';

CREATE TABLE audit_log (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  actor_type ENUM('parent','child','admin','system') NOT NULL COMMENT '操作者类型',
  actor_id BIGINT UNSIGNED NULL COMMENT '操作者 ID（系统操作为空）',
  action_type VARCHAR(50) NOT NULL COMMENT '操作类型，例如 question_approve / access_denied / sensitive_content_block',
  target_type VARCHAR(30) NOT NULL COMMENT '目标对象类型，例如 question / tutoring_session / child_profile',
  target_id BIGINT UNSIGNED NULL COMMENT '目标对象 ID',
  outcome ENUM('success','denied','failed') NOT NULL COMMENT '结果：success=成功，denied=拒绝，failed=失败',
  request_id VARCHAR(64) NULL COMMENT '请求追踪 ID',
  detail_json JSON NULL COMMENT '附加信息（不记录敏感原文）',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间（UTC）',
  PRIMARY KEY (id),
  KEY idx_audit_log_created (created_at),
  KEY idx_audit_log_actor (actor_type, actor_id),
  KEY idx_audit_log_target (target_type, target_id),
  KEY idx_audit_log_action (action_type, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='审计日志（越权、内容安全、管理员操作）';
