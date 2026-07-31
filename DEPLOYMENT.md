# FastapiAdmin 部署教程（Ubuntu 24）

> 本文档详细说明如何将 FastapiAdmin 项目部署到 Ubuntu 24 服务器上。

---

## 📋 部署架构

```
用户 → Nginx(80/443) → 后端 API(8001) → MySQL(3306) + Redis(6379)
                 ↓
            前端静态文件
```

### 系统要求

| 组件 | 最低配置 | 推荐配置 |
|------|---------|---------|
| CPU | 2 核 | 4 核 |
| 内存 | 2 GB | 4 GB |
| 磁盘 | 20 GB | 50 GB SSD |
| 系统 | Ubuntu 22.04/24.04 | Ubuntu 24.04 LTS |

### 软件版本

| 软件 | 版本 |
|------|------|
| Docker | 24.0+ |
| Docker Compose | 2.20+ |
| MySQL | 8.0 |
| Redis | 7.x |
| Nginx | 1.25 |
| Python | 3.12 |
| Node.js | 20.x |

---

## 第一步：服务器准备

### 1.1 登录服务器

```bash
ssh root@你的服务器IP
```

### 1.2 更新系统

```bash
apt update && apt upgrade -y
```

### 1.3 安装必要依赖

```bash
apt install -y git curl vim
```

---

## 第二步：安装 Docker

### 2.1 安装 Docker

```bash
# 卸载旧版本（如果有）
apt remove -y docker docker-engine docker.io containerd runc

# 安装依赖
apt install -y ca-certificates curl gnupg lsb-release

# 添加 Docker 官方 GPG 密钥
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
chmod a+r /etc/apt/keyrings/docker.gpg

# 添加 Docker 仓库
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
  $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | \
  tee /etc/apt/sources.list.d/docker.list > /dev/null

# 安装 Docker
apt update
apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

# 启动 Docker
systemctl enable docker
systemctl start docker

# 验证安装
docker --version
docker compose version
```

### 2.2 配置 Docker 镜像加速（国内服务器）

```bash
mkdir -p /etc/docker
cat > /etc/docker/daemon.json << 'EOF'
{
  "registry-mirrors": [
    "https://docker.1ms.run",
    "https://docker.xuanyuan.me"
  ]
}
EOF
systemctl restart docker
```

---

## 第三步：拉取项目代码

### 3.1 创建项目目录

```bash
mkdir -p /opt/fastapiadmin
cd /opt/fastapiadmin
```

### 3.2 克隆代码

```bash
# 从 Gitee 克隆（国内推荐）
git clone https://gitee.com/fastapiadmin/FastapiAdmin.git .

# 或从 GitHub 克隆
# git clone https://github.com/fastapiadmin/FastapiAdmin.git .
```

### 3.3 查看项目结构

```bash
ls -la
# 应该看到: backend/ frontend/ docker/ deploy.sh
```

---

## 第四步：配置环境变量

### 4.1 复制并编辑环境配置

```bash
cd docker
cp .env.example .env
vim .env
```

### 4.2 修改配置内容

```bash
# ============ 数据库配置 ============
MYSQL_ROOT_PASSWORD=你的MySQL密码
MYSQL_DATABASE=fastapiadmin
MYSQL_USER=fastapiadmin
MYSQL_PASSWORD=你的用户密码
MYSQL_PORT=3306

# ============ Redis 配置 ============
REDIS_PASSWORD=你的Redis密码
REDIS_PORT=6379

# ============ 后端配置 ============
BACKEND_PORT=8001

# ============ Nginx 配置 ============
HTTP_PORT=80
HTTPS_PORT=443
```

> ⚠️ **注意**：请修改所有默认密码为强密码！

### 4.3 创建数据目录

```bash
mkdir -p mysql/data redis/data
```

---

## 第五步：配置后端

### 5.1 配置后端环境变量

```bash
cd /opt/fastapiadmin/backend/env
cp .env.prod.example .env.prod
vim .env.prod
```

### 5.2 修改后端配置

```bash
# 数据库配置（与 docker/.env 保持一致）
DATABASE_TYPE = "mysql"
DATABASE_HOST = "mysql"
DATABASE_PORT = 3306
DATABASE_USER = "fastapiadmin"
DATABASE_PASSWORD = "你的用户密码"
DATABASE_NAME = "fastapiadmin"

# Redis 配置
REDIS_ENABLE = True
REDIS_HOST = "redis"
REDIS_PORT = 6379
REDIS_PASSWORD = "你的Redis密码"

# 服务配置
SERVER_PORT = 8001
SERVER_HOST = "0.0.0.0"

# JWT 配置
SECRET_KEY = "随机生成一个密钥"
ACCESS_TOKEN_EXPIRE_MINUTES = 1440
```

> 💡 **生成 SECRET_KEY**：
> ```bash
> python3 -c "import secrets; print(secrets.token_hex(32))"
> ```

---

## 第六步：构建前端

### 6.1 安装 Node.js

```bash
# 安装 nvm
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.7/install.sh | bash
source ~/.bashrc

# 安装 Node.js 20
nvm install 20
nvm use 20
```

### 6.2 安装 pnpm

```bash
npm install -g pnpm
```

### 6.3 构建前端

```bash
cd /opt/fastapiadmin/frontend/web

# 安装依赖
pnpm install

# 配置生产环境
cp .env.example .env.production
# 编辑 .env.production，修改 API 地址
# VITE_API_BASE_URL=http://你的服务器IP:8001

# 构建
pnpm run build:pro
```

### 6.4 复制构建产物到 Nginx 目录

```bash
mkdir -p /opt/fastapiadmin/docker/nginx/web
cp -r dist/* /opt/fastapiadmin/docker/nginx/web/
```

---

## 第七步：启动服务

### 7.1 构建并启动所有容器

```bash
cd /opt/fastapiadmin/docker
docker compose up -d --build
```

### 7.2 查看启动日志

```bash
docker compose logs -f
```

### 7.3 等待服务就绪

```bash
# 等待约 30 秒，让数据库初始化完成
sleep 30

# 查看容器状态
docker compose ps
```

### 7.4 验证服务

```bash
# 检查后端健康状态
curl http://localhost:8001/api/v1/common/health

# 检查前端
curl http://localhost:80/web
```

---

## 第八步：初始化数据

### 8.1 进入后端容器

```bash
docker exec -it backend bash
```

### 8.2 初始化数据库

```bash
# 首次启动会自动初始化，如果没有，手动执行
cd /home
uv run main.py run --env=prod
```

按 `Ctrl+C` 停止，数据已初始化。

### 8.3 退出容器

```bash
exit
```

---

## 第九步：配置 Nginx

### 9.1 编辑 Nginx 配置

```bash
vim /opt/fastapiadmin/docker/nginx/nginx.conf
```

### 9.2 修改关键配置

```nginx
server {
    listen 80;
    server_name 你的域名或IP;

    # 前端静态文件
    location / {
        root /usr/share/nginx/html/web;
        try_files $uri $uri/ /index.html;
    }

    # 后端 API 代理
    location /api/ {
        proxy_pass http://backend:8001/api/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # 静态资源
    location /static/ {
        proxy_pass http://backend:8001/static/;
    }
}
```

### 9.3 重启 Nginx

```bash
docker compose restart nginx
```

---

## 第十步：访问系统

### 10.1 打开浏览器

访问：`http://你的服务器IP`

### 10.2 登录

- **账号**：`admin`
- **密码**：`123456`

> ⚠️ **重要**：登录后请立即修改默认密码！

---

## 🔧 常用运维命令

### 查看日志

```bash
cd /opt/fastapiadmin/docker

docker compose logs -f backend      # 后端日志
docker compose logs -f nginx        # Nginx 日志
docker compose logs -f mysql        # MySQL 日志
docker compose logs -f redis        # Redis 日志
```

### 重启服务

```bash
docker compose restart              # 重启所有服务
docker compose restart backend      # 只重启后端
docker compose restart nginx        # 只重启 Nginx
```

### 停止服务

```bash
docker compose down                 # 停止所有容器
docker compose down -v              # 停止并删除数据卷（慎用！）
```

### 更新代码

```bash
cd /opt/fastapiadmin
git pull origin main

cd docker
docker compose up -d --build
```

### 进入容器

```bash
docker exec -it backend bash        # 后端容器
docker exec -it mysql bash          # MySQL 容器
docker exec -it redis redis-cli     # Redis 客户端
```

### 数据库备份

```bash
# 备份到宿主机
docker exec mysql mysqldump -u root -p你的密码 fastapiadmin > /opt/backup/fastapiadmin_$(date +%Y%m%d).sql

# 压缩备份
docker exec mysql mysqldump -u root -p你的密码 fastapiadmin | gzip > /opt/backup/fastapiadmin_$(date +%Y%m%d).sql.gz
```

### 数据库恢复

```bash
# 从备份恢复
docker exec -i mysql mysql -u root -p你的密码 fastapiadmin < backup.sql

# 从压缩备份恢复
docker exec -i mysql mysql -u root -p你的密码 fastapiadmin < <(gunzip -c backup.sql.gz)
```

### 查看资源使用

```bash
# 容器资源使用
docker stats

# 磁盘使用
df -h

# 内存使用
free -h
```

---

## ⚠️ 常见问题

### 1. 前端页面空白

**原因**：Nginx 配置或前端构建问题

**排查步骤**：
```bash
# 检查 Nginx 配置
docker compose logs nginx

# 检查前端文件是否存在
ls -la /opt/fastapiadmin/docker/nginx/web/

# 浏览器按 F12 查看控制台错误
```

**解决方案**：
- 重新构建前端：`pnpm run build:pro`
- 重新复制文件：`cp -r dist/* /opt/fastapiadmin/docker/nginx/web/`
- 重启 Nginx：`docker compose restart nginx`

### 2. 后端连接数据库失败

**原因**：密码不一致或 MySQL 未就绪

**排查步骤**：
```bash
# 检查 MySQL 状态
docker compose ps mysql

# 检查后端日志
docker compose logs backend

# 测试数据库连接
docker exec -it mysql mysql -u fastapiadmin -p你的密码 fastapiadmin
```

**解决方案**：
- 确保 `docker/.env` 和 `backend/env/.env.prod` 密码一致
- 等待 MySQL 健康检查通过：`docker compose ps mysql` 显示 `healthy`

### 3. 端口被占用

**原因**：80/443/3306 端口被其他服务占用

**排查步骤**：
```bash
# 查看端口占用
lsof -i :80
lsof -i :8001
lsof -i :3306

# 或使用 netstat
netstat -tlnp | grep :80
```

**解决方案**：
- 修改 `docker/.env` 中的端口配置
- 或停止占用端口的服务：`systemctl stop nginx`

### 4. 内存不足

**原因**：服务器内存不足

**排查步骤**：
```bash
free -h
docker stats
```

**解决方案**：
- 编辑 `docker-compose.yaml` 减少资源限制
- 或升级服务器配置

### 5. 容器启动失败

**原因**：配置错误或依赖未就绪

**排查步骤**：
```bash
# 查看容器状态
docker compose ps

# 查看详细日志
docker compose logs backend

# 重新构建并启动
docker compose down
docker compose up -d --build
```

---

##  安全建议

### 1. 修改默认密码

```bash
# 修改 MySQL 密码
docker exec -it mysql mysql -u root -p
ALTER USER 'root'@'localhost' IDENTIFIED BY '新密码';
ALTER USER 'fastapiadmin'@'%' IDENTIFIED BY '新密码';
FLUSH PRIVILEGES;
exit;

# 修改 Redis 密码
# 编辑 docker/.env 中的 REDIS_PASSWORD
docker compose restart redis

# 修改管理员密码
# 登录系统后在"系统管理 → 用户管理"中修改
```

### 2. 配置防火墙

```bash
# 安装 UFW
apt install -y ufw

# 设置默认策略
ufw default deny incoming
ufw default allow outgoing

# 开放必要端口
ufw allow 22/tcp      # SSH
ufw allow 80/tcp      # HTTP
ufw allow 443/tcp     # HTTPS

# 启用防火墙
ufw enable

# 查看状态
ufw status
```

### 3. 启用 HTTPS（使用 Let's Encrypt）

```bash
# 安装 Certbot
apt install -y certbot python3-certbot-nginx

# 获取证书
certbot --nginx -d 你的域名

# 自动续期
certbot renew --dry-run
```

### 4. 定期备份

```bash
# 创建备份脚本
cat > /opt/backup.sh << 'EOF'
#!/bin/bash
BACKUP_DIR="/opt/backup"
DATE=$(date +%Y%m%d_%H%M%S)

# 创建备份目录
mkdir -p $BACKUP_DIR

# 备份数据库
docker exec mysql mysqldump -u root -p你的密码 fastapiadmin | gzip > $BACKUP_DIR/db_$DATE.sql.gz

# 备份前端
tar -czf $BACKUP_DIR/web_$DATE.tar.gz -C /opt/fastapiadmin/frontend/web/dist .

# 删除 30 天前的备份
find $BACKUP_DIR -type f -mtime +30 -delete

echo "备份完成：$DATE"
EOF

chmod +x /opt/backup.sh

# 设置定时任务（每天凌晨 2 点执行）
crontab -e
# 添加：0 2 * * * /opt/backup.sh
```

### 5. 更新系统

```bash
# 定期更新系统
apt update && apt upgrade -y

# 重启服务器（如果需要）
reboot
```

### 6. 监控服务

```bash
# 安装 htop
apt install -y htop

# 查看系统状态
htop

# 查看 Docker 容器状态
docker stats
```

---

## 📞 技术支持

- **官方文档**：https://service.fastapiadmin.com
- **Gitee 仓库**：https://gitee.com/fastapiadmin/FastapiAdmin
- **GitHub 仓库**：https://github.com/fastapiadmin/FastapiAdmin
- **问题反馈**：https://gitee.com/fastapiadmin/FastapiAdmin/issues

---

##  附录

### A. 环境变量完整配置

#### docker/.env

```bash
# ============ 数据库配置 ============
MYSQL_ROOT_PASSWORD=root_password
MYSQL_DATABASE=fastapiadmin
MYSQL_USER=fastapiadmin
MYSQL_PASSWORD=user_password
MYSQL_PORT=3306

# ============ Redis 配置 ============
REDIS_PASSWORD=redis_password
REDIS_PORT=6379

# ============ 后端配置 ============
BACKEND_PORT=8001

# ============ Nginx 配置 ============
HTTP_PORT=80
HTTPS_PORT=443
```

#### backend/env/.env.prod

```bash
# 数据库配置
DATABASE_TYPE = "mysql"
DATABASE_HOST = "mysql"
DATABASE_PORT = 3306
DATABASE_USER = "fastapiadmin"
DATABASE_PASSWORD = "user_password"
DATABASE_NAME = "fastapiadmin"

# Redis 配置
REDIS_ENABLE = True
REDIS_HOST = "redis"
REDIS_PORT = 6379
REDIS_PASSWORD = "redis_password"

# 服务配置
SERVER_PORT = 8001
SERVER_HOST = "0.0.0.0"

# JWT 配置
SECRET_KEY = "random_secret_key_here"
ACCESS_TOKEN_EXPIRE_MINUTES = 1440
REFRESH_TOKEN_EXPIRE_MINUTES = 10080

# 日志配置
LOG_LEVEL = "INFO"
LOG_FILE = "logs/app.log"
```

#### frontend/web/.env.production

```bash
VITE_APP_ENV=production
VITE_APP_TITLE=FastapiAdmin
VITE_API_URL=/
VITE_API_BASE_URL=http://你的服务器IP:8001
VITE_APP_WS_ENDPOINT=ws://你的服务器IP:8001
VITE_DROP_CONSOLE=true
```

### B. Docker Compose 完整配置

参见项目中的 `docker/docker-compose-example.yaml` 文件。

### C. Nginx 完整配置

参见项目中的 `docker/nginx/nginx.conf` 文件。

---

**文档版本**：v1.0  
**最后更新**：2026-07-31  
**适用系统**：Ubuntu 22.04 / 24.04
