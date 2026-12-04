-- 2026-12-05 宠物形象位图化：新增三阶段素材表，pet_skin 语义改为配饰
-- 适用：存量演示库（已在跑、有 plain/scarf 两套外观与一只宠物）
-- 新库直接执行 scripts/sql/schema.sql，无需本脚本
-- 注意：本脚本含中文常量，客户端必须用 utf8mb4，否则名称会双重编码成乱码
SET NAMES utf8mb4;

-- 1. 三阶段形象素材
CREATE TABLE IF NOT EXISTS pet_stage_asset (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  stage TINYINT UNSIGNED NOT NULL COMMENT '成长阶段：1=幼年，2=成年，3=完全体',
  asset_path VARCHAR(512) NOT NULL COMMENT '该阶段的宠物形象素材路径',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间（UTC）',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间（UTC）',
  PRIMARY KEY (id),
  UNIQUE KEY uk_pet_stage (stage),
  CONSTRAINT chk_pet_stage_asset CHECK (stage BETWEEN 1 AND 3)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='宠物三阶段形象素材';

INSERT INTO pet_stage_asset (stage, asset_path) VALUES
  (1, 'pets/dragon/s1.png'),
  (2, 'pets/dragon/s2.png'),
  (3, 'pets/dragon/s3.png')
ON DUPLICATE KEY UPDATE asset_path = VALUES(asset_path);

-- 2. 外观语义改为配饰：plain → none（原样，不戴），scarf → halo（光环）
UPDATE pet_skin SET code = 'none', name = '原样', asset_path = '', sort_order = 1
  WHERE code = 'plain';
UPDATE pet_skin SET code = 'halo', name = '光环', asset_path = 'pets/accessories/halo.png', sort_order = 2
  WHERE code = 'scarf';

-- 3. 存量宠物若指向旧"小围巾"，统一回到"原样"，避免升级后默认戴着配饰
UPDATE pet
  SET pet_skin_id = (SELECT id FROM pet_skin WHERE code = 'none' LIMIT 1)
  WHERE pet_skin_id IN (SELECT id FROM pet_skin WHERE code = 'halo');