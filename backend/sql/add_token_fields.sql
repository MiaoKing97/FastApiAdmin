-- 为 relay_config 表添加令牌相关字段
ALTER TABLE `relay_config`
ADD COLUMN `access_token` VARCHAR(64) DEFAULT NULL COMMENT '访问令牌' AFTER `log_enabled`,
ADD COLUMN `token_enabled` INT DEFAULT 0 COMMENT '是否启用令牌验证(1是 0否)' AFTER `access_token`;
