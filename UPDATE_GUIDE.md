# FastapiAdmin 代码同步更新指南

> 本文档详细说明如何在本地修改代码后，同步更新到生产服务器。

---

## 📋 目录

1. [完整更新流程](#完整更新流程)
2. [不同场景的更新方式](#不同场景的更新方式)
3. [一键更新脚本](#一键更新脚本)
4. [数据库迁移](#数据库迁移)
5. [回滚操作](#回滚操作)
6. [更新后验证](#更新后验证)
7. [最佳实践](#最佳实践)
8. [常见问题](#常见问题)
9. [更新检查清单](#更新检查清单)

---

## 完整更新流程

### 第一步：本地修改并推送代码

```bash
# 在本地开发环境（Windows）
cd D:\Desktop\FastapiAdmin-master

# 查看修改
git status

# 添加修改
git add .

# 提交
git commit -m "feat: 你的修改说明"

# 推送到 GitHub/Gitee
git push origin main
```

### 第二步：在服务器拉取最新代码

```bash
# SSH 登录服务器
ssh root@47.120.49.37

# 进入项目目录
cd /opt/fastapiadmin

# 拉取最新代码
git pull origin main

# 查看更新内容
git log --oneline -5
```

### 第三步：根据修改内容选择更新方式

根据代码变更类型，选择对应的更新方式（见下一节）。

### 第四步：验证更新

```bash
# 检查容器状态
docker compose ps

# 查看日志
docker compose logs -f backend

# 测试访问
curl -k https://localhost/
```

---

## 不同场景的更新方式

### 场景 A：只修改了后端代码

**适用情况**：修改了 `backend/` 目录下的 Python 文件

```bash
# 重新构建后端镜像
cd /opt/fastapiadmin/docker
docker compose build backend

# 重启后端
docker compose up -d backend

# 查看日志
docker compose logs -f backend
```

---

### 场景 B：只修改了前端代码

**适用情况**：修改了 `frontend/web/` 目录下的 Vue/TypeScript 文件

```bash
cd /opt/fastapiadmin/frontend/web

# 安装新依赖（如果有 package.json 变化）
pnpm install

# 重新构建
pnpm run build:pro

# 复制到 Nginx 目录
rm -rf /opt/fastapiadmin/docker/nginx/web/*
cp -r dist/* /opt/fastapiadmin/docker/nginx/web/

# 重启 Nginx
cd /opt/fastapiadmin/docker
docker compose restart nginx
```

---

### 场景 C：同时修改了前端和后端

**适用情况**：同时修改了前后端代码

```bash
# 1. 更新后端
cd /opt/fastapiadmin/docker
docker compose build backend
docker compose up -d backend

# 2. 更新前端
cd /opt/fastapiadmin/frontend/web
pnpm install  # 如果有依赖变化
pnpm run build:pro
rm -rf /opt/fastapiadmin/docker/nginx/web/*
cp -r dist/* /opt/fastapiadmin/docker/nginx/web/

# 3. 重启所有服务
cd /opt/fastapiadmin/docker
docker compose restart
```

---

### 场景 D：修改了数据库模型

**适用情况**：新增或修改了 SQLAlchemy 模型（`model.py`）

```bash
# 1. 先更新代码
cd /opt/fastapiadmin
git pull origin main

# 2. 执行数据库迁移
docker exec -it backend bash
uv run main.py upgrade --env=prod
exit

# 3. 重启后端
cd /opt/fastapiadmin/docker
docker compose restart backend
```

---

### 场景 E：只修改了配置文件

**适用情况**：修改了 `.env`、`nginx.conf` 等配置文件

```bash
# 重启对应服务
cd /opt/fastapiadmin/docker
docker compose restart backend   # 如果修改了后端配置
docker compose restart nginx     # 如果修改了 Nginx 配置
docker compose restart mysql     # 如果修改了 MySQL 配置
docker compose restart redis     # 如果修改了 Redis 配置
```

---

## 一键更新脚本

### 创建更新脚本

```bash
cat > /opt/update.sh << 'EOF'
#!/bin/bash

echo "========== 开始更新 =========="
echo "时间：$(date '+%Y-%m-%d %H:%M:%S')"

cd /opt/fastapiadmin

# 1. 拉取最新代码
echo " 拉取最新代码..."
git pull origin main

if [ $? -ne 0 ]; then
    echo "❌ 代码拉取失败"
    exit 1
fi

echo "✅ 代码拉取成功"

# 2. 检查是否有依赖变化
if [ -f "frontend/web/package.json" ]; then
    echo "📦 检查前端依赖..."
    cd /opt/fastapiadmin/frontend/web
    pnpm install
fi

# 3. 构建前端
echo "🔨 构建前端..."
cd /opt/fastapiadmin/frontend/web
pnpm run build:pro

if [ $? -ne 0 ]; then
    echo "❌ 前端构建失败"
    exit 1
fi

# 4. 复制前端文件
echo "📂 复制前端文件..."
rm -rf /opt/fastapiadmin/docker/nginx/web/*
cp -r dist/* /opt/fastapiadmin/docker/nginx/web/

# 5. 重新构建后端
echo "🐳 重新构建后端..."
cd /opt/fastapiadmin/docker
docker compose build backend

# 6. 重启所有服务
echo "🔄 重启服务..."
docker compose up -d

echo "========== 更新完成 =========="
echo "查看日志：docker compose logs -f"
EOF

chmod +x /opt/update.sh
```

### 使用更新脚本

```bash
# 执行更新
/opt/update.sh

# 查看日志
cd /opt/fastapiadmin/docker
docker compose logs -f
```

---

## 数据库迁移

### 生成迁移文件

```bash
# 进入后端容器
docker exec -it backend bash

# 生成迁移文件
uv run main.py revision --env=prod

# 查看生成的文件
ls -la app/alembic/versions/

# 退出容器
exit
```

### 应用迁移

```bash
# 进入后端容器
docker exec -it backend bash

# 应用迁移
uv run main.py upgrade --env=prod

# 查看迁移历史
uv run main.py history

# 退出容器
exit
```

### 回滚迁移

```bash
# 回滚上一个版本
docker exec -it backend bash
uv run main.py downgrade --env=prod
exit
```

---

## 回滚操作

### 回滚代码

```bash
cd /opt/fastapiadmin

# 查看提交历史
git log --oneline -10

# 回滚到指定版本
git reset --hard 提交哈希值

# 或者回滚到上一个版本
git reset --hard HEAD~1
```

### 回滚数据库

```bash
# 从备份恢复
docker exec -i mysql mysql -u root -p密码 FastApiAdmin < /opt/backup/fastapiadmin_20260731.sql
```

### 回滚前端

```bash
# 从备份恢复
rm -rf /opt/fastapiadmin/docker/nginx/web/*
tar -xzf /opt/backup/web_20260731.tar.gz -C /opt/fastapiadmin/docker/nginx/web/
docker compose restart nginx
```

### 回滚 Docker 镜像

```bash
# 查看镜像历史
docker images

# 使用旧版本镜像
docker compose up -d --force-recreate backend:旧版本标签
```

---

## 更新后验证

### 1. 检查容器状态

```bash
docker compose ps
```

应该看到所有容器状态为 `Up` 或 `healthy`。

### 2. 检查后端健康状态

```bash
curl http://localhost:8001/api/v1/common/health
```

应该返回：
```json
{"code":0,"msg":"系统健康","data":{"status":"healthy",...},"status_code":200,"success":true}
```

### 3. 查看后端日志

```bash
docker compose logs --tail 50 backend
```

检查是否有错误信息。

### 4. 测试前端访问

```bash
curl -k https://localhost/ | head -20
```

应该返回 HTML 内容。

### 5. 在浏览器中测试功能

访问 `https://你的服务器IP`，测试核心功能：
- 登录功能
- 菜单导航
- 接口配置（如果修改了相关功能）
- 调用日志（如果修改了相关功能）

---

## 最佳实践

### 1. 更新前备份

```bash
# 备份数据库
docker exec mysql mysqldump -u root -p密码 FastApiAdmin | gzip > /opt/backup/db_$(date +%Y%m%d_%H%M%S).sql.gz

# 备份前端
tar -czf /opt/backup/web_$(date +%Y%m%d_%H%M%S).tar.gz -C /opt/fastapiadmin/docker/nginx/web .

# 备份配置文件
cp /opt/fastapiadmin/docker/.env /opt/backup/docker.env.$(date +%Y%m%d)
cp /opt/fastapiadmin/backend/env/.env.prod /opt/backup/backend.env.prod.$(date +%Y%m%d)
```

### 2. 在测试环境先验证

如果有条件，先在测试服务器更新验证，再更新生产环境。

### 3. 选择低峰期更新

避免在业务高峰期更新，选择凌晨或周末进行。

### 4. 保留更新日志

```bash
# 创建更新日志文件
echo "# 更新日志" > /opt/UPDATE_LOG.md

# 每次更新后记录
echo "$(date '+%Y-%m-%d %H:%M:%S') - 更新说明 - 更新人" >> /opt/UPDATE_LOG.md
```

### 5. 使用 Git 标签标记版本

```bash
# 在本地创建标签
git tag -a v1.0.0 -m "版本 1.0.0"
git push origin v1.0.0

# 在服务器查看标签
git tag
git checkout v1.0.0
```

### 6. 自动化更新（谨慎使用）

```bash
# 编辑 crontab
crontab -e

# 每周一凌晨 3 点自动更新（示例）
0 3 * * 1 /opt/update.sh >> /opt/update.log 2>&1
```

> ⚠️ **注意**：自动更新有风险，建议手动更新或在测试环境使用。

---

## 常见问题

### Q1: git pull 冲突怎么办？

```bash
# 查看冲突文件
git status

# 方案一：放弃本地修改，强制拉取
git fetch origin
git reset --hard origin/main

# 方案二：手动解决冲突
# 编辑冲突文件，解决冲突后
git add .
git commit -m "解决冲突"
```

### Q2: 前端构建失败？

```bash
# 清除缓存
cd /opt/fastapiadmin/frontend/web
rm -rf node_modules/.cache
rm -rf dist

# 重新安装依赖
pnpm install

# 重新构建
pnpm run build:pro
```

### Q3: 后端启动失败？

```bash
# 查看详细日志
docker compose logs backend

# 检查环境变量
docker exec backend env | grep DATABASE

# 检查数据库连接
docker exec backend python -c "from app.core.database import async_db_session; print('OK')"

# 进入容器调试
docker exec -it backend bash
python main.py run --env=prod
```

### Q4: 更新后页面还是旧的？

```bash
# 浏览器强制刷新
Ctrl + Shift + R

# 或者清除浏览器缓存

# 检查 Nginx 是否重启
docker compose restart nginx

# 检查前端文件是否更新
ls -la /opt/fastapiadmin/docker/nginx/web/
cat /opt/fastapiadmin/docker/nginx/web/index.html | grep -E '<script|<link'
```

### Q5: 数据库迁移失败？

```bash
# 查看迁移状态
docker exec -it backend bash
uv run main.py current
uv run main.py history

# 强制标记为已迁移（谨慎使用）
uv run main.py stamp head

# 退出容器
exit
```

### Q6: Docker 镜像构建失败？

```bash
# 清理 Docker 缓存
docker system prune -a -f

# 重新构建
docker compose build --no-cache backend

# 查看构建日志
docker compose build backend 2>&1 | tee build.log
```

### Q7: 更新后功能异常？

```bash
# 1. 查看后端日志
docker compose logs --tail 100 backend

# 2. 查看 Nginx 日志
docker compose logs nginx

# 3. 检查数据库连接
docker exec -it mysql mysql -u FastApiAdmin -p密码 FastApiAdmin

# 4. 回滚到上一个版本
cd /opt/fastapiadmin
git reset --hard HEAD~1
docker compose restart
```

---

## 更新检查清单

每次更新后确认以下项目：

### 代码更新
- [ ] 代码拉取成功
- [ ] 没有 Git 冲突
- [ ] 更新日志已记录

### 前端更新
- [ ] 依赖安装成功
- [ ] 前端构建成功
- [ ] 文件复制到 Nginx 目录
- [ ] Nginx 已重启

### 后端更新
- [ ] Docker 镜像构建成功
- [ ] 后端容器启动成功
- [ ] 后端健康检查通过
- [ ] 后端日志无错误

### 数据库更新
- [ ] 数据库迁移已执行（如果需要）
- [ ] 数据库连接正常
- [ ] 数据完整性检查通过

### 功能验证
- [ ] 前端页面可以访问
- [ ] 登录功能正常
- [ ] 菜单导航正常
- [ ] 核心功能测试通过
- [ ] API 接口正常

### 备份与回滚
- [ ] 更新前已备份数据库
- [ ] 更新前已备份前端
- [ ] 回滚方案已准备

---

## 附录：常用命令速查

| 功能 | 命令 |
|------|------|
| 拉取代码 | `git pull origin main` |
| 查看日志 | `docker compose logs -f` |
| 重启服务 | `docker compose restart` |
| 构建镜像 | `docker compose build` |
| 进入容器 | `docker exec -it <容器名> bash` |
| 数据库迁移 | `uv run main.py upgrade --env=prod` |
| 备份数据库 | `docker exec mysql mysqldump -u root -p密码 数据库名 \| gzip > backup.sql.gz` |
| 恢复数据库 | `docker exec -i mysql mysql -u root -p密码 数据库名 < backup.sql` |
| 查看状态 | `docker compose ps` |
| 查看资源 | `docker stats` |

---

**文档版本**：v1.0  
**最后更新**：2026-07-31  
**适用环境**：Ubuntu 22.04 / 24.04 + Docker
