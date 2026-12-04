-- =========================================================
-- 03 学习域：任务模板、每日任务、任务项、作答、错题
-- 无物理外键；id 字段为逻辑关联
-- task_date 为 Asia/Shanghai 自然日；其余时间为 UTC
-- =========================================================

USE lexue_pet;
SET NAMES utf8mb4;
SET time_zone = '+00:00';

CREATE TABLE task_template (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  child_id BIGINT UNSIGNED NOT NULL COMMENT '孩子 ID（逻辑关联 child_profile.id）',
  practice_count TINYINT UNSIGNED NOT NULL COMMENT '每日练习题数',
  review_count TINYINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '每日复习题数',
  pending_practice_count TINYINT UNSIGNED NULL COMMENT '待生效练习题数（次日生效）',
  pending_review_count TINYINT UNSIGNED NULL COMMENT '待生效复习题数（次日生效）',
  pending_knowledge_point_ids JSON NULL COMMENT '待生效知识点 ID 数组（次日生效）',
  pending_effective_date DATE NULL COMMENT '待生效日期（Asia/Shanghai 自然日）',
  pending_updated_at DATETIME(3) NULL COMMENT '待生效配置写入时间（UTC）',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间（UTC）',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间（UTC）',
  PRIMARY KEY (id),
  UNIQUE KEY uk_task_template_child (child_id),
  CONSTRAINT chk_task_template_practice CHECK (practice_count BETWEEN 1 AND 20),
  CONSTRAINT chk_task_template_review CHECK (review_count BETWEEN 0 AND 20)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='家长每日任务模板（演示期每个孩子一套）';

CREATE TABLE task_template_knowledge_point (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  template_id BIGINT UNSIGNED NOT NULL COMMENT '任务模板 ID（逻辑关联 task_template.id）',
  knowledge_point_id BIGINT UNSIGNED NOT NULL COMMENT '知识点 ID（逻辑关联 knowledge_point.id）',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间（UTC）',
  PRIMARY KEY (id),
  UNIQUE KEY uk_task_template_kp (template_id, knowledge_point_id),
  KEY idx_task_template_kp_kp (knowledge_point_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='任务模板选择的知识点范围';

CREATE TABLE daily_task (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  child_id BIGINT UNSIGNED NOT NULL COMMENT '孩子 ID（逻辑关联 child_profile.id）',
  task_date DATE NOT NULL COMMENT '任务日期（Asia/Shanghai 自然日）',
  status ENUM('not_started','in_progress','completed','expired') NOT NULL DEFAULT 'not_started' COMMENT '状态：not_started=未开始，in_progress=进行中，completed=已完成，expired=已过期清零',
  practice_count TINYINT UNSIGNED NOT NULL COMMENT '当日练习题数快照',
  review_count TINYINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '当日复习题数快照',
  base_reward_status ENUM('none','claimable','claimed') NOT NULL DEFAULT 'none' COMMENT '基础奖励状态（手动领取，AD-01）',
  extra_reward_status ENUM('none','claimable','claimed') NOT NULL DEFAULT 'none' COMMENT '额外奖励状态（手动领取，AD-01）',
  generated_at DATETIME(3) NOT NULL COMMENT '任务生成时间（UTC）',
  completed_at DATETIME(3) NULL COMMENT '全部任务项完成时间（UTC）',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间（UTC）',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间（UTC）',
  PRIMARY KEY (id),
  UNIQUE KEY uk_daily_task_child_date (child_id, task_date),
  KEY idx_daily_task_date_status (task_date, status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='每日任务（按孩子+日期唯一）';

CREATE TABLE task_item (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  daily_task_id BIGINT UNSIGNED NOT NULL COMMENT '每日任务 ID（逻辑关联 daily_task.id）',
  item_type ENUM('practice','review') NOT NULL COMMENT '任务项类型：practice=练习，review=复习',
  item_seq SMALLINT UNSIGNED NOT NULL COMMENT '当天任务项顺序（从 1 开始）',
  question_id BIGINT UNSIGNED NOT NULL COMMENT '题目 ID（逻辑关联 question.id）',
  status ENUM('pending','completed','skipped') NOT NULL DEFAULT 'pending' COMMENT '状态：pending=待作答，completed=已作答，skipped=题目缺失跳过',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间（UTC）',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间（UTC）',
  PRIMARY KEY (id),
  UNIQUE KEY uk_task_item_task_seq (daily_task_id, item_seq),
  KEY idx_task_item_task_question (daily_task_id, question_id),
  KEY idx_task_item_question (question_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='每日任务项（一道题一项）';

CREATE TABLE answer_record (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  child_id BIGINT UNSIGNED NOT NULL COMMENT '孩子 ID（逻辑关联 child_profile.id）',
  task_item_id BIGINT UNSIGNED NOT NULL COMMENT '任务项 ID（逻辑关联 task_item.id）',
  question_id BIGINT UNSIGNED NOT NULL COMMENT '题目 ID（逻辑关联 question.id）',
  attempt_no TINYINT UNSIGNED NOT NULL DEFAULT 1 COMMENT '同一任务项内的尝试序号（从 1 开始，1 为首答）',
  answer_text VARCHAR(500) NOT NULL COMMENT '学生提交的答案原文',
  is_correct TINYINT(1) NOT NULL COMMENT '本次尝试是否正确：1=正确，0=错误',
  judge_method ENUM('standard_answer','rule','calculator') NOT NULL DEFAULT 'standard_answer' COMMENT '判分方式：标准答案 / 规则 / 计算工具',
  judge_detail_json JSON NULL COMMENT '判分依据（期望值、实际值、归一化规则等）',
  hint_viewed TINYINT(1) NOT NULL DEFAULT 0 COMMENT '本次作答前是否查看过辅导提示：1=看过，0=没看过（用于独立改正口径）',
  answer_source ENUM('practice','review') NOT NULL COMMENT '作答来源：practice=练习，review=复习',
  wrong_question_id BIGINT UNSIGNED NULL COMMENT '复习作答关联的错题 ID（逻辑关联 wrong_question.id；练习作答为空）',
  answered_at DATETIME(3) NOT NULL COMMENT '作答时间（UTC）',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间（UTC）',
  PRIMARY KEY (id),
  UNIQUE KEY uk_answer_record_item_question_attempt (task_item_id, question_id, attempt_no),
  KEY idx_answer_record_child_time (child_id, answered_at),
  KEY idx_answer_record_question (question_id),
  KEY idx_answer_record_wrong (wrong_question_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='作答与判分记录（保留每次尝试）';

CREATE TABLE wrong_question (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  child_id BIGINT UNSIGNED NOT NULL COMMENT '孩子 ID（逻辑关联 child_profile.id）',
  question_id BIGINT UNSIGNED NOT NULL COMMENT '题目 ID（逻辑关联 question.id）',
  knowledge_point_id BIGINT UNSIGNED NOT NULL COMMENT '知识点 ID（冗余，便于复习推荐与统计）',
  first_answer_record_id BIGINT UNSIGNED NOT NULL COMMENT '首次错误作答 ID（逻辑关联 answer_record.id）',
  status ENUM('learning','mastered') NOT NULL DEFAULT 'learning' COMMENT '状态：learning=未掌握，mastered=已掌握',
  first_wrong_at DATETIME(3) NOT NULL COMMENT '首次答错时间（UTC）',
  mastered_at DATETIME(3) NULL COMMENT '标记已掌握时间（UTC）',
  review_count INT UNSIGNED NOT NULL DEFAULT 0 COMMENT '已复习次数',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间（UTC）',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间（UTC）',
  PRIMARY KEY (id),
  UNIQUE KEY uk_wrong_question_child_question (child_id, question_id),
  KEY idx_wrong_question_child_status (child_id, status),
  KEY idx_wrong_question_kp_status (knowledge_point_id, status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='错题与掌握状态（每个孩子每道题一条）';
