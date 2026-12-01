-- =========================================================
-- 02 内容域：知识点、学习资料、题库
-- 无物理外键；knowledge_point_id / admin_id 为逻辑关联字段
-- JSON 字段结构见 docs/design/03.数据库设计.md
-- =========================================================

USE lexue_pet;
SET NAMES utf8mb4;
SET time_zone = '+00:00';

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
