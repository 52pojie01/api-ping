# API Ping — 批量 API 健康检查小工具

从 YAML 配置文件读取 API 列表，并发检测所有 API 的响应时间和状态码，输出美观的终端表格。支持 `--watch` 持续监控模式。

## 功能

- ✅ 从 `config.yaml` 读取 API 列表
- ✅ 并发检测，快速获取结果
- ✅ 输出表格（名称 / URL / 状态 / 耗时）
- ✅ 彩色显示：绿色正常、红色异常、黄色慢响应
- ✅ 支持自定义 HTTP 方法、Header、请求体
- ✅ `--watch` 持续监控模式
- ✅ `--json` 输出 JSON（方便对接告警系统）
- ✅ 异常 API 退出码为 1，方便 CI 集成

## 安装依赖

```bash
pip install pyyaml requests
```

## 使用方法

```bash
# 使用默认 config.yaml
python3 api_ping.py

# 指定配置文件
python3 api_ping.py -c my_config.yaml

# JSON 输出
python3 api_ping.py --json

# 持续监控，每 30 秒刷新
python3 api_ping.py --watch

# 自定义刷新间隔（10 秒）
python3 api_ping.py --watch --interval 10
```

## 配置文件格式

```yaml
apis:
  - name: "GitHub API"           # 显示名称
    url: "https://api.github.com" # API 地址
    expected_status: 200          # 期望状态码（默认 200）
    timeout: 10                   # 超时秒数（默认 10）
    method: GET                   # HTTP 方法（默认 GET）
    # headers:                    # 自定义 Header（可选）
    #   Authorization: "Bearer xxx"
    # body:                       # 请求体（可选，POST/PUT/PATCH）
    #   key: value
    # verify_ssl: false           # 跳过 SSL 验证（可选）
```

完整示例见 `config.example.yaml`。

## 输出示例

```
  🏓 API 健康检查  (2026-05-17 15:00:00)
  ────────────────────────────────────────────────────────────
  名称                 状态                 耗时         URL
  ──────────────────── ──────────────────── ──────────── ──────────────────────────────
  GitHub API           ✔ 200                185ms        https://api.github.com
  httpbin GET          ✔ 200                320ms        https://httpbin.org/get
  Google               ✔ 200                95ms         https://www.google.com
  超时测试              ✘ 超时               —            https://httpbin.org/delay/5
  404 测试              ✘ 404 (期望404)      150ms        https://httpbin.org/status/404
  ────────────────────────────────────────────────────────────
  共 5 个, 4 正常, 1 异常
```

## 环境要求

- Python 3.6+
- `pyyaml`
- `requests`

## License

MIT
