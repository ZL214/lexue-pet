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
