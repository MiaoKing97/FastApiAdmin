# FastapiAdmin 部署指南（Ubuntu 24 全新服务器）

> 本文档适用于在全新的 Ubuntu 24.04 服务器上从零部署 FastapiAdmin 项目。

---

## 📋 目录

1. [系统要求](#系统要求)
2. [第一步：服务器准备](#第一步服务器准备)
3. [第二步：安装 Docker](#第二步安装-docker)
4. [第三步：拉取项目代码](#第三步拉取项目代码)
5. [第四步：配置环境变量](#第四步配置环境变量)
6. [第五步：构建前端](#第五步构建前端)
7. [第六步：配置 Nginx](#第六步配置-nginx)
8. [第七步：启动服务](#第七步启动服务)
9. [第八步：验证部署](#第八步验证部署)
10. [第九步：访问系统](#第九步访问系统)
11. [常见问题](#常见问题)

---

## 系统要求

| 组件 | 最低配置 | 推荐配置 |
|------|---------|---------|
| CPU | 2 核 | 4 核 |
| 内存 | 2 GB | 4 GB |
| 磁盘 | 20 GB | 50 GB SSD |
| 系统 | Ubuntu 22.04/24.04 | Ubuntu 24.04 LTS |
| 网络 | 公网 IP | 公网 IP + 域名 |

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
| pnpm | 9.x |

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
apt install -y git curl vim wget
```

### 1.4 配置时区

```bash
timedatectl set-timezone Asia/Shanghai
```

---

## 第二步：安装 Docker

### 2.1 卸载旧版本（如果有）

```bash
apt remove -y docker docker-engine docker.io containerd runc
```

### 2.2 安装 Docker

```bash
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

### 2.3 配置 Docker 镜像加速（国内服务器）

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
git clone https://gitee.com/Miao_King/fast-api-admin.git .

# 或从 GitHub 克隆
# git clone https://github.com/MiaoKing97/FastApiAdmin.git .
```

### 3.3 查看项目结构

```bash
ls -la
# 应该看到: backend/ frontend/ docker/ deploy.sh
```

---

## 第四步：配置环境变量

### 4.1 配置 Docker 环境变量

```bash
cd /opt/fastapiadmin/docker
cp .env.example .env
vim .env
```

修改以下内容：

```bash
# ============ 数据库配置 ============
MYSQL_ROOT_PASSWORD=你的MySQL密码
MYSQL_DATABASE=FastApiAdmin
MYSQL_USER=FastApiAdmin
MYSQL_PASSWORD=你的用户密码
MYSQL_PORT=13306

# ============ Redis 配置 ============
REDIS_PASSWORD=你的Redis密码
REDIS_PORT=6379

# ============ 后端配置 ============
BACKEND_PORT=8001

# ============ Nginx 配置 ============
HTTP_PORT=80
HTTPS_PORT=443
```

> ️ **注意**：请修改所有默认密码为强密码！

### 4.2 创建数据目录

```bash
mkdir -p mysql/data redis/data
```

### 4.3 配置后端环境变量

```bash
cd /opt/fastapiadmin/backend/env
cp .env.prod.example .env.prod
vim .env.prod
```

修改以下内容：

```bash
# 数据库配置（与 docker/.env 保持一致）
DATABASE_TYPE = "mysql"
DATABASE_HOST = "mysql"
DATABASE_PORT = 3306
DATABASE_USER = "FastApiAdmin"
DATABASE_PASSWORD = "你的用户密码"
DATABASE_NAME = "FastApiAdmin"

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
REFRESH_TOKEN_EXPIRE_MINUTES = 10080

# 日志配置
LOG_LEVEL = "INFO"
LOG_FILE = "logs/app.log"
```

> 💡 **生成 SECRET_KEY**：
> ```bash
> python3 -c "import secrets; print(secrets.token_hex(32))"
> ```

---

## 第五步：构建前端

### 5.1 安装 Node.js

```bash
# 安装 nvm
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.7/install.sh | bash
source ~/.bashrc

# 安装 Node.js 20
nvm install 20
nvm use 20
```

### 5.2 安装 pnpm

```bash
npm install -g pnpm
```

### 5.3 配置前端环境变量

```bash
cd /opt/fastapiadmin/frontend/web
cp .env.example .env.production
vim .env.production
```

修改以下内容：

```bash
VITE_APP_ENV=production
VITE_APP_TITLE=FastapiAdmin
VITE_API_URL=/
VITE_API_BASE_URL=http://你的服务器IP:8001
VITE_APP_WS_ENDPOINT=ws://你的服务器IP:8001
VITE_BASE_URL=/
VITE_DROP_CONSOLE=true
```

> ️ 把 `你的服务器IP` 替换成实际的服务器公网 IP

### 5.4 安装依赖并构建

```bash
# 安装依赖
pnpm install

# 构建生产版本
pnpm run build:pro
```

### 5.5 复制构建产物

```bash
# 复制到 Nginx 目录
mkdir -p /opt/fastapiadmin/docker/nginx/web
cp -r dist/* /opt/fastapiadmin/docker/nginx/web/

# 验证文件
ls -la /opt/fastapiadmin/docker/nginx/web/
# 应该看到 index.html, js/, css/ 等文件
```

---

## 第六步：配置 Nginx

### 6.1 生成 SSL 证书

```bash
mkdir -p /opt/fastapiadmin/docker/nginx/ssl
cd /opt/fastapiadmin/docker/nginx/ssl

openssl req -x509 -nodes -days 3650 -newkey rsa:2048 \
  -keyout server.key \
  -out server.pem \
  -subj "/C=CN/ST=Beijing/L=Beijing/O=FastapiAdmin/CN=localhost"
```

### 6.2 创建 Nginx 配置

```bash
cd /opt/fastapiadmin/docker
cp docker-compose-example.yaml docker-compose.yaml

cat > nginx/nginx.conf << 'EOF'
worker_processes auto;
error_log /var/log/nginx/error.log warn;
pid /var/run/nginx.pid;

events {
    worker_connections 1024;
}

http {
    include mime.types;
    default_type application/octet-stream;
    sendfile on;
    tcp_nopush on;
    tcp_nodelay on;
    keepalive_timeout 65;
    client_max_body_size 50m;
    server_tokens off;

    gzip on;
    gzip_vary on;
    gzip_proxied any;
    gzip_comp_level 6;
    gzip_min_length 256;
    gzip_types text/plain text/css application/javascript application/json image/svg+xml;

    server {
        listen 80;
        server_name _;
        return 301 https://$host$request_uri;
    }

    server {
        listen 443 ssl;
        server_name _;

        ssl_certificate     /etc/nginx/ssl/server.pem;
        ssl_certificate_key /etc/nginx/ssl/server.key;
        ssl_protocols TLSv1.2 TLSv1.3;

        # 静态资源
        location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|webp|woff|woff2|ttf|eot)$ {
            root /usr/share/nginx/html/web;
            expires 1y;
            add_header Cache-Control "public, immutable";
        }

        # 前端应用
        location / {
            root /usr/share/nginx/html/web;
            index index.html index.htm;
            try_files $uri $uri/ /index.html;
        }

        # API 代理
        location /api/ {
            proxy_pass http://backend:8001/api/;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
        }

        location /static/ {
            proxy_pass http://backend:8001/static/;
        }
    }
}
EOF
```

---

## 第七步：启动服务

### 7.1 启动所有容器

```bash
cd /opt/fastapiadmin/docker
docker compose up -d --build
```

### 7.2 查看启动日志

```bash
docker compose logs -f
```

按 `Ctrl+C` 退出日志查看。

### 7.3 等待服务就绪

```bash
# 等待约 30 秒，让数据库初始化完成
sleep 30

# 查看容器状态
docker compose ps
```

应该看到所有容器状态为 `Up` 或 `healthy`。

---

## 第八步：验证部署

### 8.1 检查后端健康状态

```bash
curl http://localhost:8001/api/v1/common/health
```

应该返回：
```json
{"code":0,"msg":"系统健康","data":{"status":"healthy",...},"status_code":200,"success":true}
```

### 8.2 检查前端

```bash
curl -k https://localhost/ | head -20
```

应该返回 HTML 内容。

### 8.3 检查 Nginx 日志

```bash
docker compose logs nginx --tail 20
```

---

## 第九步：访问系统

### 9.1 配置防火墙

```bash
# 启用 UFW 防火墙
ufw enable

# 开放必要端口
ufw allow 22/tcp      # SSH
ufw allow 80/tcp      # HTTP
ufw allow 443/tcp     # HTTPS
ufw allow 8001/tcp    # 后端 API

# 查看状态
ufw status
```

### 9.2 配置阿里云安全组（如果使用阿里云）

1. 登录 [阿里云控制台](https://ecs.console.aliyun.com)
2. 找到你的 ECS 实例
3. 点击 **安全组** → **配置规则**
4. 添加以下入方向规则：

| 端口范围 | 协议 | 授权对象 | 说明 |
|---------|------|---------|------|
| 22/22 | TCP | 0.0.0.0/0 | SSH |
| 80/80 | TCP | 0.0.0.0/0 | HTTP |
| 443/443 | TCP | 0.0.0.0/0 | HTTPS |
| 8001/8001 | TCP | 0.0.0.0/0 | 后端 API |

### 9.3 访问系统

打开浏览器，访问：

```
https://你的服务器IP
```

**首次访问会提示证书不安全**，点击"高级" → "继续访问"。

### 9.4 登录系统

- **账号**：`admin`
- **密码**：`123456`

> ⚠️ **重要**：登录后请立即修改默认密码！

---

## 常见问题

### 1. 前端页面空白

**原因**：JS/CSS 文件路径不对

**解决**：
```bash
cd /opt/fastapiadmin/frontend/web

# 确保 .env.production 中有 VITE_BASE_URL=/
cat .env.production | grep VITE_BASE_URL

# 重新构建
pnpm run build:pro

# 重新复制
rm -rf /opt/fastapiadmin/docker/nginx/web/*
cp -r dist/* /opt/fastapiadmin/docker/nginx/web/

# 重启 Nginx
cd /opt/fastapiadmin/docker
docker compose restart nginx
```

### 2. Nginx 500 错误

**原因**：SSL 证书不存在或配置错误

**解决**：
```bash
# 检查证书文件
ls -la /opt/fastapiadmin/docker/nginx/ssl/

# 如果不存在，重新生成
cd /opt/fastapiadmin/docker/nginx/ssl
openssl req -x509 -nodes -days 3650 -newkey rsa:2048 \
  -keyout server.key -out server.pem \
  -subj "/C=CN/ST=Beijing/L=Beijing/O=FastapiAdmin/CN=localhost"

# 重启 Nginx
docker compose restart nginx
```

### 3. 后端连接数据库失败

**原因**：密码不一致或 MySQL 未就绪

**解决**：
```bash
# 检查 MySQL 状态
docker compose ps mysql

# 检查后端日志
docker compose logs backend

# 确保 docker/.env 和 backend/env/.env.prod 密码一致
```

### 4. 端口被占用

**解决**：
```bash
# 查看端口占用
lsof -i :80
lsof -i :443
lsof -i :8001

# 修改 docker/.env 中的端口配置
```

### 5. 浏览器提示"您的连接不是私密连接"

**原因**：使用的是自签名 SSL 证书

**解决**：
- Chrome：点击 **"高级"** → **"继续前往（不安全）"**
- Firefox：点击 **"高级"** → **"接受风险并继续"**
- Edge：点击 **"详细信息"** → **"继续前往网页"**

---

## 部署完成检查清单

- [ ] Docker 安装成功
- [ ] 代码克隆成功
- [ ] 环境变量配置完成
- [ ] 前端构建成功
- [ ] SSL 证书生成
- [ ] Nginx 配置完成
- [ ] 所有容器启动成功
- [ ] 后端健康检查通过
- [ ] 防火墙配置完成
- [ ] 阿里云安全组配置完成（如适用）
- [ ] 浏览器可以访问系统
- [ ] 可以正常登录

---

**文档版本**：v1.0  
**最后更新**：2026-07-31  
**适用系统**：Ubuntu 22.04 / 24.04
