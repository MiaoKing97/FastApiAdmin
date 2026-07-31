-- 为已存在的 relay_config 表添加 request_body 字段
ALTER TABLE `relay_config` ADD COLUMN `request_body` TEXT DEFAULT NULL COMMENT '请求体(JSON字符串)' AFTER `headers`;
