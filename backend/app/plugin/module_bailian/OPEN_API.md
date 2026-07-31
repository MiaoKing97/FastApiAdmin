# 百炼对外中转接口说明

第三方系统 / 机器人通过本平台中转调用阿里云百炼，问答会写入 `bailian_record`（`source=api`），可在「问答记录」「调用统计」中查看。

## 1. 在平台配置应用

1. 进入 **百炼问答 → 应用配置**，新增或编辑智能体。
2. 填写百炼 **App ID**、**API Key**，在「自定义参数」中配置默认 `biz_params`（如 `jqbh`、`isJqr`）。
3. 启用应用，复制详情中的 **对外令牌**（`access_token`）。
4. 可选：点击 **测试连接** 验证百炼是否可达。

## 2. 鉴权

请求头任选其一：

- `X-App-Token: <对外令牌>`
- `Authorization: Bearer <对外令牌>`

无需管理端登录 JWT。

> 若接口返回 401「认证已失效」，请在系统参数 **接口白名单** 中增加：  
> `/api/v1/bailian/open/ask`、`/api/v1/bailian/open/stream`

## 3. 非流式问答

```http
POST /api/v1/bailian/open/ask
Content-Type: application/json
X-App-Token: YOUR_ACCESS_TOKEN

{
  "question": "你好",
  "session_id": "可选-同一值用于多轮",
  "caller": "机器人名称或业务标识",
  "biz_params": {
    "jqbh": "0",
    "isJqr": "2605002091"
  }
}
```

- `biz_params` 与配置中的默认参数合并，请求中的键优先。
- 响应 `data` 含 `answer`、`session_id`、`record_id`、`response_time_ms` 等。

## 4. 流式问答（SSE）

```http
POST /api/v1/bailian/open/stream
Content-Type: application/json
X-App-Token: YOUR_ACCESS_TOKEN

{ "question": "你好", "caller": "bot-1" }
```

响应 `text/event-stream`，每行 `data: {json}`，事件类型：`start`、`delta`、`done`、`error`。

## 5. curl 示例

```bash
curl -X POST "http://YOUR_HOST:8001/api/v1/bailian/open/ask" \
  -H "X-App-Token: YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"question\":\"你好\",\"biz_params\":{\"jqbh\":\"0\",\"isJqr\":\"2605002091\"}}"
```

## 6. 统计

- 每次调用（成功/失败）记一条问答记录。
- **调用统计** 中「网页 / API」区分 `web` 与 `api` 来源。