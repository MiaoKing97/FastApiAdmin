# FastapiAdmin 运维指南

> 本文档包含日常运维常用命令、故障排查方法和最佳实践。

---

## 📋 目录

1. [常用运维命令](#常用运维命令)
2. [日志管理](#日志管理)
3. [数据库管理](#数据库管理)
4. [备份与恢复](#备份与恢复)
5. [性能监控](#性能监控)
6. [故障排查](#故障排查)
7. [安全加固](#安全加固)
8. [更新升级](#更新升级)

---

## 常用运维命令

### 服务管理

```bash
cd /opt/fastapiadmin/docker

# 查看所有容器状态
docker compose ps

# 启动所有服务
docker compose up -d

# 停止所有服务
docker compose down

# 重启所有服务
docker compose restart

# 重启单个服务
docker compose restart backend
docker compose restart nginx
docker compose restart mysql
docker compose restart redis

# 强制重新创建容器
docker compose up -d --force-recreate

# 重新构建并启动
docker compose up -d --build
```

### 日志查看

```bash
# 实时查看所有服务日志
docker compose logs -f

# 查看指定服务日志
docker compose logs -f backend
docker compose logs -f nginx
docker compose logs -f mysql
docker compose logs -f redis

# 查看最近 100 行日志
docker compose logs --tail 100 backend

# 查看指定时间后的日志
docker compose logs --since 30m backend

# 查看今天的日志
docker compose logs --since 2026-07-31T00:00:00 backend
```

### 进入容器

```bash
# 进入后端容器
docker exec -it backend bash

# 进入 MySQL 容器
docker exec -it mysql bash

# 进入 Redis 容器
docker exec -it redis sh

# 进入 Nginx 容器
docker exec -it nginx sh
```

### 资源监控

```bash
# 查看所有容器资源使用
docker stats

# 查看指定容器资源使用
docker stats backend

# 查看容器详细信息
docker inspect backend

# 查看容器端口映射
docker port backend
```

---

## 日志管理

### 后端日志

```bash
# 查看后端日志文件
tail -f /opt/fastapiadmin/backend/logs/app.log

# 查看错误日志
grep "ERROR" /opt/fastapiadmin/backend/logs/app.log | tail -50

# 查看警告日志
grep "WARNING" /opt/fastapiadmin/backend/logs/app.log | tail -50

# 按日期筛选日志
grep "2026-07-31" /opt/fastapiadmin/backend/logs/app.log
```

### Nginx 日志

```bash
# 查看 Nginx 访问日志
docker exec nginx tail -f /var/log/nginx/access.log

# 查看 Nginx 错误日志
docker exec nginx tail -f /var/log/nginx/error.log

# 查看最近 100 行访问日志
docker exec nginx tail -100 /var/log/nginx/access.log
```

### 日志清理

```bash
# 清理 Docker 日志（容器日志过大时）
docker compose logs --tail 0

# 清理后端日志文件
find /opt/fastapiadmin/backend/logs/ -name "*.log" -mtime +30 -delete

# 清理 Nginx 日志
docker exec nginx sh -c "truncate -s 0 /var/log/nginx/access.log"
docker exec nginx sh -c "truncate -s 0 /var/log/nginx/error.log"
```

---

## 数据库管理

### 连接数据库

```bash
# 从宿主机连接
docker exec -it mysql mysql -u FastApiAdmin -pFastApiAdmin123456 FastApiAdmin

# 从容器内连接
docker exec -it mysql bash
mysql -u FastApiAdmin -pFastApiAdmin123456 FastApiAdmin
```

### 常用 SQL 操作

```sql
-- 查看所有表
SHOW TABLES;

-- 查看表结构
DESC sys_user;

-- 查看用户表
SELECT id, username, name, status FROM sys_user;

-- 查看菜单表
SELECT id, name, route_path FROM sys_menu WHERE is_deleted = 0;

-- 查看接口配置
SELECT id, name, code, target_url, status FROM relay_config WHERE is_deleted = 0;

-- 查看调用日志（最近 10 条）
SELECT id, config_name, request_method, response_code, created_time 
FROM relay_log 
ORDER BY created_time DESC 
LIMIT 10;
```

### 数据库优化

```sql
-- 优化表
OPTIMIZE TABLE relay_log;

-- 分析表
ANALYZE TABLE relay_config;

-- 查看表大小
SELECT 
    table_name AS 'Table',
    round(((data_length + index_length) / 1024 / 1024), 2) AS 'Size (MB)'
FROM information_schema.TABLES
WHERE table_schema = 'FastApiAdmin'
ORDER BY (data_length + index_length) DESC;
```

---

## 备份与恢复

### 数据库备份

```bash
# 备份整个数据库
docker exec mysql mysqldump -u root -p你的密码 FastApiAdmin > /opt/backup/fastapiadmin_$(date +%Y%m%d_%H%M%S).sql

# 压缩备份
docker exec mysql mysqldump -u root -p你的密码 FastApiAdmin | gzip > /opt/backup/fastapiadmin_$(date +%Y%m%d_%H%M%S).sql.gz

# 只备份表结构
docker exec mysql mysqldump -u root -p你的密码 --no-data FastApiAdmin > /opt/backup/fastapiadmin_schema_$(date +%Y%m%d).sql

# 只备份数据
docker exec mysql mysqldump -u root -p你的密码 --no-create-info FastApiAdmin > /opt/backup/fastapiadmin_data_$(date +%Y%m%d).sql
```

### 数据库恢复

```bash
# 从 SQL 文件恢复
docker exec -i mysql mysql -u root -p你的密码 FastApiAdmin < /opt/backup/fastapiadmin_20260731.sql

# 从压缩文件恢复
docker exec -i mysql mysql -u root -p你的密码 FastApiAdmin < <(gunzip -c /opt/backup/fastapiadmin_20260731.sql.gz)
```

### 前端备份

```bash
# 备份前端构建产物
tar -czf /opt/backup/web_$(date +%Y%m%d).tar.gz -C /opt/fastapiadmin/docker/nginx/web .

# 恢复前端
rm -rf /opt/fastapiadmin/docker/nginx/web/*
tar -xzf /opt/backup/web_20260731.tar.gz -C /opt/fastapiadmin/docker/nginx/web/
```

### 定时备份脚本

```bash
cat > /opt/backup.sh << 'EOF'
#!/bin/bash
BACKUP_DIR="/opt/backup"
DATE=$(date +%Y%m%d_%H%M%S)
DB_PASSWORD="你的MySQL密码"

# 创建备份目录
mkdir -p $BACKUP_DIR

# 备份数据库
docker exec mysql mysqldump -u root -p$DB_PASSWORD FastApiAdmin | gzip > $BACKUP_DIR/db_$DATE.sql.gz

# 备份前端
tar -czf $BACKUP_DIR/web_$DATE.tar.gz -C /opt/fastapiadmin/docker/nginx/web .

# 删除 30 天前的备份
find $BACKUP_DIR -type f -mtime +30 -delete

echo "备份完成：$DATE"
EOF

chmod +x /opt/backup.sh
```

### 设置定时任务

```bash
# 编辑 crontab
crontab -e

# 添加每天凌晨 2 点执行备份
0 2 * * * /opt/backup.sh

# 查看定时任务
crontab -l
```

---

## 性能监控

### 容器资源使用

```bash
# 实时查看资源使用
docker stats

# 查看历史资源使用（需要安装 cAdvisor）
# https://github.com/google/cadvisor
```

### 后端性能

```bash
# 查看后端进程
docker exec backend ps aux

# 查看后端内存使用
docker exec backend free -h

# 查看后端磁盘使用
docker exec backend df -h
```

### Nginx 性能

```bash
# 查看 Nginx 连接数
docker exec nginx netstat -an | grep :443 | wc -l

# 查看 Nginx 工作进程
docker exec nginx ps aux | grep nginx
```

### 数据库性能

```sql
-- 查看当前连接数
SHOW STATUS LIKE 'Threads_connected';

-- 查看慢查询
SHOW VARIABLES LIKE 'slow_query_log';
SHOW VARIABLES LIKE 'long_query_time';

-- 开启慢查询日志
SET GLOBAL slow_query_log = 'ON';
SET GLOBAL long_query_time = 2;
```

---

## 故障排查

### 1. 容器无法启动

```bash
# 查看容器日志
docker compose logs backend

# 查看容器详细信息
docker inspect backend

# 检查端口占用
lsof -i :8001
lsof -i :80
lsof -i :443

# 强制重新创建
docker compose up -d --force-recreate
```

### 2. 后端服务异常

```bash
# 查看后端日志
docker compose logs -f backend

# 检查后端健康状态
curl http://localhost:8001/api/v1/common/health

# 重启后端
docker compose restart backend

# 进入容器排查
docker exec -it backend bash
python main.py run --env=prod
```

### 3. Nginx 502/504 错误

```bash
# 查看 Nginx 错误日志
docker compose logs nginx

# 检查后端是否正常运行
docker compose ps backend
curl http://localhost:8001/api/v1/common/health

# 重启 Nginx
docker compose restart nginx
```

### 4. 数据库连接失败

```bash
# 检查 MySQL 状态
docker compose ps mysql

# 查看 MySQL 日志
docker compose logs mysql

# 测试数据库连接
docker exec -it mysql mysql -u FastApiAdmin -pFastApiAdmin123456 FastApiAdmin

# 重启 MySQL
docker compose restart mysql
```

### 5. Redis 连接失败

```bash
# 检查 Redis 状态
docker compose ps redis

# 测试 Redis 连接
docker exec -it redis redis-cli -a 你的密码 ping

# 查看 Redis 日志
docker compose logs redis
```

### 6. 前端页面空白

```bash
# 检查前端文件是否存在
ls -la /opt/fastapiadmin/docker/nginx/web/

# 检查 Nginx 配置
docker exec nginx nginx -t

# 查看浏览器控制台错误
# 按 F12 打开开发者工具

# 重新构建前端
cd /opt/fastapiadmin/frontend/web
pnpm run build:pro
cp -r dist/* /opt/fastapiadmin/docker/nginx/web/
docker compose restart nginx
```

### 7. SSL 证书问题

```bash
# 检查证书文件
ls -la /opt/fastapiadmin/docker/nginx/ssl/

# 查看证书有效期
openssl x509 -in /opt/fastapiadmin/docker/nginx/ssl/server.pem -text -noout | grep -A2 "Validity"

# 重新生成证书
cd /opt/fastapiadmin/docker/nginx/ssl
openssl req -x509 -nodes -days 3650 -newkey rsa:2048 \
  -keyout server.key -out server.pem \
  -subj "/C=CN/ST=Beijing/L=Beijing/O=FastapiAdmin/CN=localhost"

docker compose restart nginx
```

---

## 安全加固

### 1. 修改默认密码

```bash
# 修改 MySQL 密码
docker exec -it mysql mysql -u root -p
ALTER USER 'root'@'localhost' IDENTIFIED BY '新密码';
ALTER USER 'FastApiAdmin'@'%' IDENTIFIED BY '新密码';
FLUSH PRIVILEGES;
exit;

# 修改 Redis 密码
vim /opt/fastapiadmin/docker/.env
# 修改 REDIS_PASSWORD

# 修改管理员密码
# 登录系统后在"系统管理 → 用户管理"中修改
```

### 2. 配置防火墙

```bash
# 启用 UFW
ufw enable

# 开放必要端口
ufw allow 22/tcp
ufw allow 80/tcp
ufw allow 443/tcp
ufw allow 8001/tcp

# 查看状态
ufw status
```

### 3. 禁用 root SSH 登录

```bash
# 编辑 SSH 配置
vim /etc/ssh/sshd_config

# 修改以下配置
PermitRootLogin no
PasswordAuthentication no

# 重启 SSH
systemctl restart sshd
```

### 4. 配置 HTTPS（使用 Let's Encrypt）

```bash
# 安装 Certbot
apt install -y certbot python3-certbot-nginx

# 获取证书（需要域名）
certbot --nginx -d yourdomain.com

# 自动续期
certbot renew --dry-run
```

### 5. 定期更新系统

```bash
# 更新系统包
apt update && apt upgrade -y

# 更新 Docker 镜像
docker compose pull
docker compose up -d

# 重启服务器（如果需要）
reboot
```

---

## 更新升级

### 从 Git 拉取最新代码

```bash
cd /opt/fastapiadmin

# 拉取最新代码
git pull origin main

# 查看变更
git log --oneline -10
```

### 更新后端

```bash
# 重新构建后端镜像
cd /opt/fastapiadmin/docker
docker compose build backend

# 重启后端
docker compose up -d backend

# 查看日志
docker compose logs -f backend
```

### 更新前端

```bash
cd /opt/fastapiadmin/frontend/web

# 安装新依赖（如果有）
pnpm install

# 重新构建
pnpm run build:pro

# 复制文件
rm -rf /opt/fastapiadmin/docker/nginx/web/*
cp -r dist/* /opt/fastapiadmin/docker/nginx/web/

# 重启 Nginx
cd /opt/fastapiadmin/docker
docker compose restart nginx
```

### 数据库迁移

```bash
# 进入后端容器
docker exec -it backend bash

# 执行数据库迁移
uv run main.py upgrade --env=prod

# 退出容器
exit
```

### 回滚操作

```bash
# 查看 Docker 镜像历史
docker images

# 回滚到上一个版本
docker compose up -d --force-recreate backend:上一个版本

# 恢复数据库备份
docker exec -i mysql mysql -u root -p密码 FastApiAdmin < /opt/backup/fastapiadmin_20260730.sql
```

---

## 常用命令速查表

| 功能 | 命令 |
|------|------|
| 启动服务 | `docker compose up -d` |
| 停止服务 | `docker compose down` |
| 重启服务 | `docker compose restart` |
| 查看日志 | `docker compose logs -f` |
| 查看状态 | `docker compose ps` |
| 进入容器 | `docker exec -it <容器名> bash` |
| 备份数据库 | `docker exec mysql mysqldump -u root -p密码 数据库名 > backup.sql` |
| 恢复数据库 | `docker exec -i mysql mysql -u root -p密码 数据库名 < backup.sql` |
| 查看资源 | `docker stats` |
| 清理系统 | `docker system prune -a -f` |

---

## 紧急联系

- **项目文档**：https://service.fastapiadmin.com
- **GitHub**：https://github.com/fastapiadmin/FastapiAdmin
- **Gitee**：https://gitee.com/fastapiadmin/FastapiAdmin
- **技术支持群**：https://service.fastapiadmin.com/about/

---

**文档版本**：v1.0  
**最后更新**：2026-07-31
