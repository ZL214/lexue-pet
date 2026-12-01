-- =========================================================
-- 01 账户域：管理员、家长、孩子档案、监护同意
-- 无物理外键；parent_id / admin_id 等为逻辑关联字段
-- 时间字段均为 UTC
-- =========================================================

USE lexue_pet;
SET NAMES utf8mb4;
SET time_zone = '+00:00';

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
