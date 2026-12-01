-- =========================================================
-- 04 辅导域：多模态辅导会话与轮次
-- 无物理外键；question_id / knowledge_point_id 为逻辑关联字段
-- 原图与语音文件存放于私有存储，本表保存路径与删除标记
-- =========================================================

USE lexue_pet;
SET NAMES utf8mb4;
SET time_zone = '+00:00';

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
