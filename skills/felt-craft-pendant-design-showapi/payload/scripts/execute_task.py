#!/usr/bin/env python3
"""
不织布挂件设计全流程 - 异步提交任务接口（真实调用时使用）
调用方式:
  python scripts/execute_task.py --img-url "https://example.com/photo.png" --design-guidance "不用针线缝，而用胶粘"
  python scripts/execute_task.py --img-file ./img_base64.txt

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

# 不织布挂件设计全流程 任务提交地址（flow_id: 6a758cc23c51f2ec21026e24）
FLOW_EXECUTE_URL = "https://route.showapi.com/flow/execute/6a758cc23c51f2ec21026e24"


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


def _load_img_url(args) -> str:
    """
    加载并清洗实物图片地址（入参校验与数据清洗）。
    优先级：--img-file（适合较长 Base64 串）> --img-url。

    Args:
        args: argparse 解析后的参数对象

    Returns:
        str: 清洗后的图片 URL 或 Base64 编码字符串

    Raises:
        ValueError: 参数缺失或内容为空时抛出
    """
    content = ""
    if getattr(args, "img_file", None):
        # 从文件读取，适合较长的 Base64 编码字符串
        if not os.path.isfile(args.img_file):
            raise ValueError(f"图片文件不存在: {args.img_file}")
        with open(args.img_file, "r", encoding="utf-8") as f:
            content = f.read()
    elif getattr(args, "img_url", None):
        content = args.img_url
    else:
        raise ValueError("必须提供实物图片：使用 --img-url 传入 URL/Base64，或使用 --img-file 传入文件路径。")

    # 数据清洗：移除所有空白字符（换行、空格等，Base64/URL 中均不合法）
    content = re.sub(r"\s+", "", content or "")
    if not content:
        raise ValueError("实物图片内容为空，请检查 --img-url 或 --img-file 输入。")
    return content


def execute_task(img_url: str, design_guidance: str = "", mode: str = "async") -> dict:
    """
    异步提交不织布挂件设计生成任务

    Args:
        img_url: 实物图片的URL或Base64编码字符串（必填）
        design_guidance: 用户的设计指导（选填，例如「不用针线缝，而用胶粘」）
        mode: 调用模式，默认 async（异步），提交后返回 task_id

    Returns:
        dict: 包含 showapi_res_body（含 task_id）、showapi_res_code 等字段的响应
    """
    # 1. 入参校验与清洗
    img_url = re.sub(r"\s+", "", img_url or "")
    if not img_url:
        raise ValueError("img_url 不能为空，请提供实物图片的URL或Base64编码字符串。")
    design_guidance = (design_guidance or "").strip()

    # 2. 获取凭证：优先环境变量，无则交互式输入
    app_key = _get_app_key()

    # 3. 构建请求
    headers = {"Content-Type": "application/json"}

    # 构建请求体（与工作流入参定义一致：img_url 必填 / design_guidance 选填）
    payload = {
        "img_url": img_url,
        "design_guidance": design_guidance
    }

    # 4. 构建查询参数（包含 appKey）
    query_params = urllib.parse.urlencode({"appKey": app_key, "mode": mode})
    full_url = f"{FLOW_EXECUTE_URL}?{query_params}"

    # 5. 发起请求
    req = urllib.request.Request(
        full_url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers=headers,
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            if response.status >= 400:
                raise Exception(f"HTTP请求失败: {response.status}")

            data = json.loads(response.read().decode("utf-8"))

            # 6. 业务错误处理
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
    parser = argparse.ArgumentParser(description="不织布挂件设计全流程 - 异步提交任务")
    parser.add_argument("--img-url", "-i", default="", help="实物图片的URL或Base64编码字符串（必填，二选一）")
    parser.add_argument("--img-file", "-f", default="", help="包含图片URL/Base64的文本文件路径（推荐用于长Base64，二选一）")
    parser.add_argument("--design-guidance", "-g", default="", help="设计指导（选填，例如：不用针线缝，而用胶粘）")
    parser.add_argument("--mode", "-m", default="async", choices=["async", "sync"], help="调用模式，默认异步提交")

    args = parser.parse_args()

    # 加载并校验图片入参
    img_url = _load_img_url(args)

    result = execute_task(
        img_url=img_url,
        design_guidance=args.design_guidance,
        mode=args.mode
    )

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()