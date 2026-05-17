#!/usr/bin/env python3
"""
api_ping.py - 批量 API 健康检查小工具
从 config.yaml 读取 API 列表，并发检测响应时间和状态码。
支持 --watch 模式持续监控。
"""

import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

try:
    import yaml
except ImportError:
    print("错误: 需要安装 PyYAML，请运行: pip install pyyaml")
    sys.exit(1)

try:
    import requests
except ImportError:
    print("错误: 需要安装 requests，请运行: pip install requests")
    sys.exit(1)

# ── 颜色 ──────────────────────────────────────────────
class C:
    RED    = "\033[91m"
    GREEN  = "\033[92m"
    YELLOW = "\033[93m"
    CYAN   = "\033[96m"
    BOLD   = "\033[1m"
    DIM    = "\033[2m"
    RESET  = "\033[0m"

def color(text, *codes):
    return "".join(codes) + str(text) + C.RESET

# ── 核心逻辑 ──────────────────────────────────────────
def ping_api(api: dict) -> dict:
    """检测单个 API"""
    name = api.get("name", api["url"])
    url = api["url"]
    expected = api.get("expected_status", 200)
    timeout = api.get("timeout", 10)
    method = api.get("method", "GET").upper()
    headers = api.get("headers", {})
    body = api.get("body")

    result = {
        "name": name,
        "url": url,
        "expected_status": expected,
        "timeout": timeout,
    }

    try:
        start = time.monotonic()
        resp = requests.request(
            method, url,
            timeout=timeout,
            headers=headers,
            json=body if body and method in ("POST", "PUT", "PATCH") else None,
            allow_redirects=True,
            verify=api.get("verify_ssl", True),
        )
        elapsed_ms = round((time.monotonic() - start) * 1000, 1)

        result["status_code"] = resp.status_code
        result["elapsed_ms"] = elapsed_ms
        result["ok"] = resp.status_code == expected
        result["error"] = None
    except requests.exceptions.Timeout:
        result["status_code"] = None
        result["elapsed_ms"] = None
        result["ok"] = False
        result["error"] = "超时"
    except requests.exceptions.ConnectionError:
        result["status_code"] = None
        result["elapsed_ms"] = None
        result["ok"] = False
        result["error"] = "连接失败"
    except Exception as e:
        result["status_code"] = None
        result["elapsed_ms"] = None
        result["ok"] = False
        result["error"] = str(e)[:40]

    return result

def load_config(path: str) -> list:
    """加载 config.yaml"""
    p = Path(path)
    if not p.exists():
        print(f"错误: 配置文件不存在: {path}")
        sys.exit(1)
    with open(p) as f:
        cfg = yaml.safe_load(f)
    apis = cfg.get("apis", [])
    if not apis:
        print("错误: config.yaml 中没有找到 apis 列表")
        sys.exit(1)
    return apis

def check_all(apis: list) -> list:
    """并发检测所有 API"""
    results = []
    with ThreadPoolExecutor(max_workers=min(len(apis), 10)) as pool:
        futures = {pool.submit(ping_api, api): api for api in apis}
        for future in as_completed(futures):
            results.append(future.result())
    # 按原顺序排列
    order = {api["url"]: i for i, api in enumerate(apis)}
    results.sort(key=lambda r: order.get(r["url"], 999))
    return results

# ── 输出 ───────────────────────────────────────────────
def status_text(r: dict) -> str:
    if r["error"]:
        return color(f"✘ {r['error']}", C.RED)
    if r["ok"]:
        return color(f"✔ {r['status_code']}", C.GREEN)
    return color(f"✘ {r['status_code']} (期望{r['expected_status']})", C.RED)

def elapsed_text(ms) -> str:
    if ms is None:
        return color("—", C.DIM)
    if ms < 300:
        return color(f"{ms}ms", C.GREEN)
    if ms < 1000:
        return color(f"{ms}ms", C.YELLOW)
    return color(f"{ms}ms", C.RED)

def print_table(results: list):
    """打印表格"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    total = len(results)
    ok_count = sum(1 for r in results if r["ok"])
    fail_count = total - ok_count

    print()
    print(color(f"  🏓 API 健康检查  ", C.CYAN, C.BOLD) + color(f"({now})", C.DIM))
    print(color(f"  {'─'*60}", C.DIM))

    # 表头
    print(f"  {'名称':<20} {'状态':<20} {'耗时':<12} URL")
    print(f"  {'─'*20} {'─'*20} {'─'*12} {'─'*30}")

    for r in results:
        name = r["name"][:20]
        status = status_text(r)
        elapsed = elapsed_text(r.get("elapsed_ms"))
        url = r["url"][:50]
        print(f"  {name:<20} {status:<30} {elapsed:<20} {color(url, C.DIM)}")

    print(color(f"  {'─'*60}", C.DIM))
    summary = f"  共 {total} 个"
    if fail_count > 0:
        summary += color(f", {ok_count} 正常", C.GREEN) + color(f", {fail_count} 异常", C.RED)
    else:
        summary += color(f", 全部正常", C.GREEN)
    print(summary)
    print()

def print_json(results: list):
    """输出 JSON"""
    data = {
        "timestamp": datetime.now().isoformat(),
        "total": len(results),
        "ok": sum(1 for r in results if r["ok"]),
        "fail": sum(1 for r in results if not r["ok"]),
        "results": results,
    }
    print(json.dumps(data, ensure_ascii=False, indent=2))

# ── 主函数 ────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="批量 API 健康检查工具")
    parser.add_argument("-c", "--config", default="config.yaml", help="配置文件路径 (默认: config.yaml)")
    parser.add_argument("--json", action="store_true", help="输出 JSON 格式")
    parser.add_argument("--watch", action="store_true", help="持续监控模式")
    parser.add_argument("--interval", type=int, default=30, help="监控间隔秒数 (默认: 30)")
    args = parser.parse_args()

    apis = load_config(args.config)

    if args.watch:
        print(color("  🔄 持续监控模式 (Ctrl+C 退出)", C.CYAN, C.BOLD))
        try:
            while True:
                results = check_all(apis)
                # 清屏
                print("\033[2J\033[H", end="")
                if args.json:
                    print_json(results)
                else:
                    print_table(results)
                time.sleep(args.interval)
        except KeyboardInterrupt:
            print(color("\n  👋 监控已停止", C.CYAN))
    else:
        results = check_all(apis)
        if args.json:
            print_json(results)
        else:
            print_table(results)
        # 如果有失败项，退出码为 1
        if any(not r["ok"] for r in results):
            sys.exit(1)

if __name__ == "__main__":
    main()
