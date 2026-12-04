-- =========================================================
-- 05 激励域：规则配置、宠物、徽章、积分流水
-- 无物理外键；pet_id / child_id / badge_id 为逻辑关联字段
-- 积分流水使用 idempotency_key 唯一约束防重复发放
-- =========================================================

USE lexue_pet;
SET NAMES utf8mb4;
SET time_zone = '+00:00';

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
