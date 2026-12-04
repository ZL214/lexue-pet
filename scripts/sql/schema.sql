-- =========================================================
-- 乐学萌宠 · 合并版建表脚本（schema.sql）
-- 由 scripts/sql/schema/00_database.sql ~ 06_ops.sql 顺序合并
-- MySQL 8.0+ / InnoDB / utf8mb4；禁止物理外键
-- DATETIME(3) 以 UTC 存储；task_date 为 Asia/Shanghai 自然日
-- 本文件仅用于设计与交付评审，未在数据库实例执行
-- =========================================================


-- ---------- 00_database.sql ----------

-- =========================================================
-- 乐学萌宠 · 数据库初始化
-- 适用：MySQL 8.0+ / InnoDB / utf8mb4
-- 执行顺序：00_database.sql -> 01_accounts.sql -> ... -> 06_ops.sql
--
-- 时间约定：
--   1) 所有 DATETIME(3) 字段以 UTC 存储；连接需执行 SET time_zone = '+00:00'
--   2) task_date 为 Asia/Shanghai 自然日，由应用计算后写入 DATE 字段
--
-- 约束约定：
--   1) 遵循 rules/database-rules.md：禁止物理外键，逻辑关系由应用层维护
--   2) 业务唯一性使用唯一约束兜底；不使用数据库级联删除
--   3) 默认值只表达明确业务含义，不掩盖缺失状态
-- =========================================================

CREATE DATABASE IF NOT EXISTS lexue_pet
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_0900_ai_ci;

USE lexue_pet;

SET NAMES utf8mb4;
SET time_zone = '+00:00';


-- ---------- 01_accounts.sql ----------

-- =========================================================
-- 01 账户域：管理员、家长、孩子档案、监护同意
-- 无物理外键；parent_id / admin_id 等为逻辑关联字段
-- 时间字段均为 UTC
-- =========================================================


CREATE TABLE admin_user (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  username VARCHAR(50) NOT NULL COMMENT '管理员登录名',
  password_hash VARCHAR(255) NOT NULL COMMENT '密码哈希（argon2）',
  display_name VARCHAR(50) NOT NULL COMMENT '显示名称',
  status ENUM('active','disabled') NOT NULL DEFAULT 'active' COMMENT '状态：active=启用，disabled=停用',
  last_login_at DATETIME(3) NULL COMMENT '最近登录时间（UTC）',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间（UTC）',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间（UTC）',
  PRIMARY KEY (id),
  UNIQUE KEY uk_admin_user_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='管理员账号';

CREATE TABLE parent_account (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  openid VARCHAR(64) NOT NULL COMMENT '微信 openid（小程序登录标识）',
  unionid VARCHAR(64) NULL COMMENT '微信 unionid（如可获取）',
  nickname VARCHAR(50) NULL COMMENT '家长昵称',
  pin_hash VARCHAR(255) NULL COMMENT '家长模式 PIN 的 argon2 哈希；未设置时为空',
  pin_failed_count TINYINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '连续 PIN 失败次数',
  pin_locked_until DATETIME(3) NULL COMMENT 'PIN 锁定截止时间（UTC）',
  status ENUM('active','disabled') NOT NULL DEFAULT 'active' COMMENT '账号状态：active=启用，disabled=停用',
  last_login_at DATETIME(3) NULL COMMENT '最近登录时间（UTC）',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间（UTC）',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间（UTC）',
  PRIMARY KEY (id),
  UNIQUE KEY uk_parent_account_openid (openid),
  KEY idx_parent_account_unionid (unionid)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='家长账号（小程序主账号）';

CREATE TABLE child_profile (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  parent_id BIGINT UNSIGNED NOT NULL COMMENT '所属家长 ID（逻辑关联 parent_account.id）',
  nickname VARCHAR(50) NOT NULL COMMENT '孩子昵称',
  grade VARCHAR(10) NOT NULL DEFAULT '二年级' COMMENT '年级（演示固定为二年级）',
  subject VARCHAR(10) NOT NULL DEFAULT '数学' COMMENT '学科（演示固定为数学）',
  status ENUM('active','archived') NOT NULL DEFAULT 'active' COMMENT '状态：active=正常，archived=归档',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间（UTC）',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间（UTC）',
  PRIMARY KEY (id),
  KEY idx_child_profile_parent (parent_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='孩子子档案（学生免登录）';

CREATE TABLE consent_record (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  parent_id BIGINT UNSIGNED NOT NULL COMMENT '家长 ID（逻辑关联 parent_account.id）',
  consent_version VARCHAR(20) NOT NULL COMMENT '同意书版本，例如 v1.0',
  agreed_at DATETIME(3) NOT NULL COMMENT '同意时间（UTC）',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间（UTC）',
  PRIMARY KEY (id),
  UNIQUE KEY uk_consent_record_parent_version (parent_id, consent_version),
  KEY idx_consent_record_parent (parent_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='监护人同意记录';


-- ---------- 02_content.sql ----------

-- =========================================================
-- 02 内容域：知识点、学习资料、题库
-- 无物理外键；knowledge_point_id / admin_id 为逻辑关联字段
-- JSON 字段结构见 docs/design/03.数据库设计.md
-- =========================================================


CREATE TABLE knowledge_point (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  code VARCHAR(50) NOT NULL COMMENT '知识点编码，例如 add100 / mul',
  name VARCHAR(100) NOT NULL COMMENT '知识点名称',
  description VARCHAR(500) NULL COMMENT '知识点说明',
  sort_order INT NOT NULL DEFAULT 0 COMMENT '展示排序（越小越靠前）',
  status ENUM('active','disabled') NOT NULL DEFAULT 'active' COMMENT '状态：active=启用，disabled=停用',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间（UTC）',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间（UTC）',
  PRIMARY KEY (id),
  UNIQUE KEY uk_knowledge_point_code (code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='知识点';

CREATE TABLE knowledge_material (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  knowledge_point_id BIGINT UNSIGNED NOT NULL COMMENT '所属知识点 ID（逻辑关联 knowledge_point.id）',
  title VARCHAR(200) NOT NULL COMMENT '资料标题',
  content LONGTEXT NOT NULL COMMENT '资料正文（供辅导检索）',
  status ENUM('draft','pending','approved','disabled') NOT NULL DEFAULT 'draft' COMMENT '状态：draft=草稿，pending=待审核，approved=已审核，disabled=停用',
  version INT UNSIGNED NOT NULL DEFAULT 1 COMMENT '资料版本号',
  reviewed_by_admin_id BIGINT UNSIGNED NULL COMMENT '审核管理员 ID（逻辑关联 admin_user.id）',
  reviewed_at DATETIME(3) NULL COMMENT '审核时间（UTC）',
  index_status ENUM('pending','indexed','failed') NOT NULL DEFAULT 'pending' COMMENT '检索索引状态（稠密+BM25）：pending=待索引，indexed=已索引，failed=失败',
  indexed_at DATETIME(3) NULL COMMENT '最近索引完成时间（UTC）',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间（UTC）',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间（UTC）',
  PRIMARY KEY (id),
  KEY idx_knowledge_material_kp_status (knowledge_point_id, status),
  KEY idx_knowledge_material_status (status),
  KEY idx_knowledge_material_index_status (index_status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='学习资料（检索索引的外部元数据）';

CREATE TABLE question (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  knowledge_point_id BIGINT UNSIGNED NOT NULL COMMENT '所属知识点 ID（逻辑关联 knowledge_point.id）',
  question_type ENUM('oral','choice','judge','vertical','application') NOT NULL COMMENT '题型：oral=口算，choice=选择，judge=判断，vertical=竖式，application=应用题（仅辅导）',
  difficulty TINYINT UNSIGNED NOT NULL DEFAULT 3 COMMENT '难度 1-5',
  stem TEXT NOT NULL COMMENT '题干',
  options_json JSON NULL COMMENT '选择题选项（如 {"A":"厘米","B":"米"}）；非选择题为 NULL',
  standard_answer VARCHAR(255) NOT NULL COMMENT '标准答案；选择题存选项键，判断题存 true/false，其余存规范化答案',
  explanation TEXT NOT NULL COMMENT '解析（适龄表达）',
  image_path VARCHAR(512) NULL COMMENT '题目配图路径（可为空）',
  tutoring_only TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否仅用于辅导：0=参与判分，1=仅辅导（应用题）',
  status ENUM('draft','pending','approved','offline','rejected','withdrawn') NOT NULL DEFAULT 'draft' COMMENT '状态：draft=草稿，pending=待审核，approved=已上架，offline=已下架，rejected=驳回，withdrawn=家长撤回',
  version INT UNSIGNED NOT NULL DEFAULT 1 COMMENT '题目版本号（已确认仅保留当前版本，变更留痕于 audit_log）',
  created_by_admin_id BIGINT UNSIGNED NULL COMMENT '创建管理员 ID（管理员创建时填写；家长投稿时为空）',
  created_by_parent_id BIGINT UNSIGNED NULL COMMENT '创建家长 ID（家长投稿时填写）',
  owner_child_id BIGINT UNSIGNED NULL COMMENT '归属孩子 ID（家长待审题仅该孩子可用；公共题为空）',
  reviewed_by_admin_id BIGINT UNSIGNED NULL COMMENT '审核管理员 ID（逻辑关联 admin_user.id）',
  reviewed_at DATETIME(3) NULL COMMENT '审核时间（UTC）',
  review_note VARCHAR(255) NULL COMMENT '审核意见（驳回原因、撤回说明等）',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间（UTC）',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间（UTC）',
  PRIMARY KEY (id),
  KEY idx_question_kp_status (knowledge_point_id, status),
  KEY idx_question_type_status (question_type, status),
  KEY idx_question_status_updated (status, updated_at),
  KEY idx_question_parent (created_by_parent_id),
  KEY idx_question_owner_status (owner_child_id, status),
  CONSTRAINT chk_question_difficulty CHECK (difficulty BETWEEN 1 AND 5)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='题库题目';


-- ---------- 03_learning.sql ----------

-- =========================================================
-- 03 学习域：任务模板、每日任务、任务项、作答、错题
-- 无物理外键；id 字段为逻辑关联
-- task_date 为 Asia/Shanghai 自然日；其余时间为 UTC
-- =========================================================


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


-- ---------- 04_tutoring.sql ----------

-- =========================================================
-- 04 辅导域：多模态辅导会话与轮次
-- 无物理外键；question_id / knowledge_point_id 为逻辑关联字段
-- 原图与语音文件存放于私有存储，本表保存路径与删除标记
-- =========================================================


CREATE TABLE tutoring_session (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  child_id BIGINT UNSIGNED NOT NULL COMMENT '孩子 ID（逻辑关联 child_profile.id）',
  question_id BIGINT UNSIGNED NULL COMMENT '匹配到的题目 ID（逻辑关联 question.id；已确认可为空，未匹配时按知识点辅导）',
  knowledge_point_id BIGINT UNSIGNED NULL COMMENT '关联知识点 ID（逻辑关联 knowledge_point.id）',
  match_type ENUM('question','knowledge_point','none') NOT NULL DEFAULT 'none' COMMENT '匹配结果：question=题库题目，knowledge_point=仅知识点，none=未匹配',
  original_image_path VARCHAR(512) NULL COMMENT '题目原图路径（私有存储）',
  recognized_text TEXT NULL COMMENT '识别原文（未修改）',
  recognized_json JSON NULL COMMENT '结构化识别结果（题干、数字符号、手写答案、图示关系、不确定项）',
  confirmed_text TEXT NULL COMMENT '学生确认后的文本',
  status ENUM('active','ended') NOT NULL DEFAULT 'active' COMMENT '会话状态：active=进行中，ended=已结束',
  is_degraded TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否发生模型降级：1=是，0=否',
  degrade_reason VARCHAR(255) NULL COMMENT '降级原因（模型不可用、超时、内容不合规等）',
  media_purged_at DATETIME(3) NULL COMMENT '原图被删除的时间（UTC）；用于隐私清理',
  started_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '会话开始时间（UTC）',
  ended_at DATETIME(3) NULL COMMENT '会话结束时间（UTC）',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间（UTC）',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间（UTC）',
  PRIMARY KEY (id),
  KEY idx_tutoring_session_child_started (child_id, started_at),
  KEY idx_tutoring_session_question (question_id),
  KEY idx_tutoring_session_kp (knowledge_point_id),
  KEY idx_tutoring_session_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='多模态辅导会话';

CREATE TABLE tutoring_turn (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  session_id BIGINT UNSIGNED NOT NULL COMMENT '会话 ID（逻辑关联 tutoring_session.id）',
  turn_no SMALLINT UNSIGNED NOT NULL COMMENT '轮次序号（同一会话内从 1 开始递增）',
  speaker ENUM('student','tutor') NOT NULL COMMENT '发言方：student=学生，tutor=团团',
  ask_type ENUM('voice','text') NULL COMMENT '学生提问方式（仅学生轮次有值）',
  audio_path VARCHAR(512) NULL COMMENT '学生语音或宠物语音的音频路径（按轮次存放）',
  transcript_text TEXT NULL COMMENT '学生语音转写文本',
  transcript_confirmed TINYINT(1) NOT NULL DEFAULT 0 COMMENT '转写是否经学生确认：1=已确认，0=未确认',
  content_text TEXT NULL COMMENT '团团本轮提示文本（分步提示或追问回复）',
  step_no TINYINT UNSIGNED NULL COMMENT '分步提示的步骤序号（1-3；非分步消息为空）',
  reply_audio_path VARCHAR(512) NULL COMMENT '团团语音讲解的音频路径',
  is_degraded TINYINT(1) NOT NULL DEFAULT 0 COMMENT '本轮是否来自降级解析：1=是，0=否',
  media_purged_at DATETIME(3) NULL COMMENT '音频被删除的时间（UTC）',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间（UTC）',
  PRIMARY KEY (id),
  UNIQUE KEY uk_tutoring_turn_session_turn (session_id, turn_no),
  KEY idx_tutoring_turn_session (session_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='辅导会话轮次（一次发言一条）';


-- ---------- 05_incentive.sql ----------

-- =========================================================
-- 05 激励域：规则配置、宠物、徽章、积分流水
-- 无物理外键；pet_id / child_id / badge_id 为逻辑关联字段
-- 积分流水使用 idempotency_key 唯一约束防重复发放
-- =========================================================


CREATE TABLE rule_config (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  config_group VARCHAR(30) NOT NULL COMMENT '配置分组：reward / tutoring / pet 等',
  config_key VARCHAR(64) NOT NULL COMMENT '配置键（全局唯一），例如 reward.base_points',
  config_value JSON NOT NULL COMMENT '配置值（数字、对象或数组，结构见设计文档）',
  description VARCHAR(255) NULL COMMENT '配置说明',
  updated_by_admin_id BIGINT UNSIGNED NULL COMMENT '最近修改的管理员 ID（逻辑关联 admin_user.id）',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间（UTC）',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间（UTC）',
  PRIMARY KEY (id),
  UNIQUE KEY uk_rule_config_key (config_key),
  KEY idx_rule_config_group (config_group)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='规则参数配置（积分、上限、成长阈值等）';

CREATE TABLE pet_skin (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  code VARCHAR(30) NOT NULL COMMENT '外观（配饰）编码，例如 none / halo',
  name VARCHAR(50) NOT NULL COMMENT '外观名称',
  asset_path VARCHAR(512) NOT NULL COMMENT '配饰素材路径（留空表示不戴配饰）',
  status ENUM('active','disabled') NOT NULL DEFAULT 'active' COMMENT '状态：active=启用，disabled=停用',
  sort_order INT NOT NULL DEFAULT 0 COMMENT '展示排序',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间（UTC）',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间（UTC）',
  PRIMARY KEY (id),
  UNIQUE KEY uk_pet_skin_code (code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='宠物外观素材（配饰）';

CREATE TABLE pet_stage_asset (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  stage TINYINT UNSIGNED NOT NULL COMMENT '成长阶段：1=幼年，2=成年，3=完全体',
  asset_path VARCHAR(512) NOT NULL COMMENT '该阶段的宠物形象素材路径',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间（UTC）',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间（UTC）',
  PRIMARY KEY (id),
  UNIQUE KEY uk_pet_stage (stage),
  CONSTRAINT chk_pet_stage_asset CHECK (stage BETWEEN 1 AND 3)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='宠物三阶段形象素材';

CREATE TABLE pet (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  child_id BIGINT UNSIGNED NOT NULL COMMENT '孩子 ID（逻辑关联 child_profile.id）',
  pet_skin_id BIGINT UNSIGNED NOT NULL COMMENT '当前外观 ID（逻辑关联 pet_skin.id）',
  name VARCHAR(50) NOT NULL COMMENT '宠物名字（演示为团团）',
  growth_value INT UNSIGNED NOT NULL DEFAULT 0 COMMENT '累计成长值（只增不减）',
  stage TINYINT UNSIGNED NOT NULL DEFAULT 1 COMMENT '成长阶段：1=幼年，2=成年，3=完全体',
  adopted_at DATETIME(3) NOT NULL COMMENT '领养时间（UTC）',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间（UTC）',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间（UTC）',
  PRIMARY KEY (id),
  UNIQUE KEY uk_pet_child (child_id),
  KEY idx_pet_skin (pet_skin_id),
  CONSTRAINT chk_pet_stage CHECK (stage BETWEEN 1 AND 3)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='宠物状态（每个孩子一只）';

CREATE TABLE pet_action_log (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  pet_id BIGINT UNSIGNED NOT NULL COMMENT '宠物 ID（逻辑关联 pet.id）',
  action_type ENUM('feed','touch','skin') NOT NULL COMMENT '动作：feed=喂养，touch=抚摸，skin=换装',
  points_spent INT UNSIGNED NOT NULL DEFAULT 0 COMMENT '本次消耗积分（抚摸为 0）',
  growth_delta INT UNSIGNED NOT NULL DEFAULT 0 COMMENT '本次成长值增量（只增不减）',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间（UTC）',
  PRIMARY KEY (id),
  KEY idx_pet_action_pet_created (pet_id, created_at),
  KEY idx_pet_action_type_created (action_type, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='宠物互动流水';

CREATE TABLE badge_def (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  code VARCHAR(30) NOT NULL COMMENT '徽章编码，例如 first_task',
  name VARCHAR(50) NOT NULL COMMENT '徽章名称',
  description VARCHAR(255) NULL COMMENT '徽章说明',
  condition_json JSON NOT NULL COMMENT '发放条件（结构化，例如 {"type":"task_completed_count","value":1}）',
  reward_points INT UNSIGNED NOT NULL DEFAULT 0 COMMENT '领取徽章奖励的积分（0 表示无积分）',
  icon_path VARCHAR(512) NULL COMMENT '徽章图标路径',
  status ENUM('active','disabled') NOT NULL DEFAULT 'active' COMMENT '状态：active=启用，disabled=停用',
  sort_order INT NOT NULL DEFAULT 0 COMMENT '展示排序',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间（UTC）',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间（UTC）',
  PRIMARY KEY (id),
  UNIQUE KEY uk_badge_def_code (code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='徽章定义';

CREATE TABLE child_badge (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  child_id BIGINT UNSIGNED NOT NULL COMMENT '孩子 ID（逻辑关联 child_profile.id）',
  badge_id BIGINT UNSIGNED NOT NULL COMMENT '徽章 ID（逻辑关联 badge_def.id）',
  status ENUM('claimable','claimed') NOT NULL DEFAULT 'claimable' COMMENT '状态：claimable=可领取，claimed=已领取',
  claimed_at DATETIME(3) NULL COMMENT '领取时间（UTC）',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间（UTC）',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间（UTC）',
  PRIMARY KEY (id),
  UNIQUE KEY uk_child_badge_child_badge (child_id, badge_id),
  KEY idx_child_badge_child_status (child_id, status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='孩子徽章领取状态';

CREATE TABLE point_ledger (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  child_id BIGINT UNSIGNED NOT NULL COMMENT '孩子 ID（逻辑关联 child_profile.id）',
  change_amount INT NOT NULL COMMENT '积分变动值（正数获得，负数消耗）',
  balance_after INT UNSIGNED NOT NULL COMMENT '本次变动后的积分余额',
  source_type ENUM('base_reward','extra_reward','badge','feed','skin','adjustment') NOT NULL COMMENT '来源：基础奖励 / 额外奖励 / 徽章 / 喂养 / 换装 / 人工调整',
  ref_type VARCHAR(30) NULL COMMENT '关联业务类型，例如 daily_task / badge / pet',
  ref_id BIGINT UNSIGNED NULL COMMENT '关联业务 ID',
  idempotency_key VARCHAR(128) NOT NULL COMMENT '幂等键（唯一），例如 base_reward:{child_id}:{date}',
  note VARCHAR(255) NOT NULL COMMENT '流水说明',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间（UTC）',
  PRIMARY KEY (id),
  UNIQUE KEY uk_point_ledger_idempotency (idempotency_key),
  KEY idx_point_ledger_child_created (child_id, created_at),
  KEY idx_point_ledger_source_created (source_type, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='积分流水（唯一事实源，防重复发放）';


-- ---------- 06_ops.sql ----------

-- =========================================================
-- 06 运营域：家长反馈、AI 调用日志、审计日志
-- 无物理外键；parent_id / child_id / tutoring_session_id 等为逻辑关联字段
-- 日志表仅追加，不更新
-- =========================================================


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
