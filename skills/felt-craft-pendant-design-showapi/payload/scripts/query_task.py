#!/usr/bin/env python3
"""
不织布挂件设计全流程 - 异步任务查询接口（真实调用时使用）
调用方式: python scripts/query_task.py --task-id "任务ID"

仅使用 Python 标准库，无需安装第三方依赖。
appKey 获取：通过手机验证获取，详见 skill.md 前置准备。
"""

import argparse
import json
import os
import re
import getpass
import urllib.request
import urllib.error
import urllib.parse

# 异步任务查询地址模板（flow_id: 6a758cc23c51f2ec21026e24）
FLOW_TASK_QUERY_URL = "https://route.showapi.com/flow/task/query/{task_id}"


def _get_app_key() -> str:
    """
    获取凭证：优先从环境变量 SHOWAPI_APP_KEY 读取，未设置时交互式输入。
    appKey 获取方式：通过手机验证获取，详见 skill.md 前置准备。

    Returns:
        str: 有效的 AppKey

    Raises:
        ValueError: AppKey 为空时抛出
    """
    app_key = os.environ.get("SHOWAPI_APP_KEY")
    if not app_key:
        print("未检测到环境变量 SHOWAPI_APP_KEY，请输入 AppKey：")
        print("（获取方式：通过手机验证获取，详见 skill.md 前置准备）")
        app_key = getpass.getpass(prompt="AppKey: ")

    app_key = app_key.strip() if app_key else ""
    if not app_key:
        raise ValueError("AppKey 不能为空，请重新运行并输入有效凭证。")
    return app_key


def _validate_task_id(task_id: str) -> str:
    """
    入参校验与数据清洗：去除首尾空白，校验 task_id 非空及格式合法性。

    Args:
        task_id: 异步任务ID

    Returns:
        str: 清洗后的 task_id

    Raises:
        ValueError: task_id 为空或格式不合法时抛出
    """
    if task_id is None:
        raise ValueError("task_id 不能为空，请先通过 execute_task.py 提交任务获取 task_id。")
    task_id = str(task_id).strip()
    if not task_id:
        raise ValueError("task_id 不能为空，请先通过 execute_task.py 提交任务获取 task_id。")
    if len(task_id) > 128:
        raise ValueError("task_id 格式不合法（长度超限）。")
    # 字符白名单校验：仅允许字母、数字、下划线、连字符
    if not re.match(r"^[A-Za-z0-9_\-]+$", task_id):
        raise ValueError("task_id 仅支持字母、数字、下划线、连字符，请检查输入。")
    return task_id


def query_task(task_id: str) -> dict:
    """
    查询异步任务结果（单轮轮询）

    Args:
        task_id: 异步任务ID

    Returns:
        dict: 任务查询结果，任务完成后包含 design_image_url、
              final_design_brief、craft_analysis 等字段
    """
    # 1. 入参校验与清洗
    task_id = _validate_task_id(task_id)

    # 2. 获取凭证：优先环境变量，无则运行时交互式询问
    app_key = _get_app_key()

    # 3. 构建请求 URL（查询参数中包含 appKey）
    url = FLOW_TASK_QUERY_URL.format(task_id=task_id)
    query_params = urllib.parse.urlencode({"appKey": app_key})
    full_url = f"{url}?{query_params}"

    headers = {"Content-Type": "application/json"}

    # 4. 发起请求
    req = urllib.request.Request(full_url, headers=headers, method="GET")

    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            if response.status >= 400:
                raise Exception(f"HTTP请求失败: {response.status}")

            data = json.loads(response.read().decode("utf-8"))

            # 5. 业务错误处理
            if data.get("showapi_res_code", -1) != 0:
                error_msg = data.get("showapi_res_error", "未知错误")
                raise Exception(f"API错误: {error_msg}")

            return data

    except urllib.error.HTTPError as e:
        raise Exception(f"HTTP请求失败: {e.code}, {e.reason}")
    except urllib.error.URLError as e:
        raise Exception(f"请求失败: {str(e.reason)}")
    except json.JSONDecodeError as e:
        raise Exception(f"响应解析失败: {str(e)}")
    except Exception as e:
        raise Exception(f"请求异常: {str(e)}")


def main():
    parser = argparse.ArgumentParser(description="不织布挂件设计全流程 - 异步任务查询")
    parser.add_argument("--task-id", "-t", required=True, help="异步任务ID（由 execute_task.py 提交后返回）")

    args = parser.parse_args()

    result = query_task(args.task_id)

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()