from __future__ import annotations
import json
import logging
import os
import sys
import requests  # 替换 httpx，使用更稳健的 requests
import time
from typing import Optional

logger = logging.getLogger(__name__)


# ==============================================================================
# 🛑 DeepSeek 客户端 - 最终修复版 (Requests + 强制Key注入)
# ==============================================================================
class DeepSeekClient:
    """
    稳健版 DeepSeek 客户端。
    1. 强制从 config/secrets.py 读取 Key。
    2. 使用 requests 库处理请求。
    3. 包含 401 错误熔断机制。
    """

    def __init__(self, api_key: str = None):
        # 1. 尝试获取 API Key (优先级: 参数 > 环境变量 > secrets.py)
        self.api_key = api_key

        if not self.api_key:
            self.api_key = os.environ.get("DEEPSEEK_API_KEY", "").strip()

        if not self.api_key:
            # 强制尝试从 secrets.py 导入
            try:
                # 动态寻找路径
                current_dir = os.path.dirname(os.path.abspath(__file__))
                # 假设结构是 .../FutureAgent/qihuo/llm，回退3层到 FutureAgent
                root_path = os.path.dirname(os.path.dirname(os.path.dirname(current_dir)))
                if root_path not in sys.path:
                    sys.path.append(root_path)

                from config.secrets import DEEPSEEK_API_KEY
                self.api_key = DEEPSEEK_API_KEY.strip()
                logger.info("✅ [DeepSeek] 已从 secrets.py 加载 Key")
            except Exception as e:
                logger.warning(f"⚠️ [DeepSeek] 无法从 secrets.py 加载 Key: {e}")

        # 2. 验证 Key
        if self.api_key:
            masked = self.api_key[:8] + "..." + self.api_key[-4:]
            print(f"🔑 [DeepSeek] Client Ready. Key: {masked}")
        else:
            print("❌ [DeepSeek] 致命错误: 未找到 API Key！")

        # 3. 设置 Base URL (官方标准)
        self.base_url = "https://api.deepseek.com/chat/completions"

        # 4. 设置 Headers
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

    def _call_api(self, messages: list, model: str = "deepseek-chat", temperature: float = 0.2,
                  json_mode: bool = False) -> Optional[dict]:
        """统一 API 调用核心"""
        if not self.api_key:
            return None

        payload = {
            "model": model,
            "messages": messages,
            "stream": False,
            "temperature": temperature
        }

        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        # 简单的重试机制
        max_retries = 2
        for attempt in range(max_retries + 1):
            try:
                # print(f"📡 [DeepSeek] Sending Request ({attempt+1}/{max_retries+1})...")
                response = requests.post(
                    self.base_url,
                    headers=self.headers,
                    json=payload,
                    timeout=60  # 60秒超时
                )

                # 严重错误熔断
                if response.status_code == 401:
                    print("❌ [DeepSeek] 401 Unauthorized - Key 无效或过期！停止重试。")
                    print(f"Response: {response.text}")
                    return None

                if response.status_code == 200:
                    return response.json()
                else:
                    print(f"⚠️ [DeepSeek] Error {response.status_code}: {response.text}")

            except requests.exceptions.Timeout:
                print("⚠️ [DeepSeek] 请求超时")
            except Exception as e:
                print(f"⚠️ [DeepSeek] 请求异常: {e}")

            if attempt < max_retries:
                time.sleep(1)  # 失败后等待1秒

        return None

    def analyze_technical_json(self, payload: dict) -> Optional[dict]:
        """专门用于技术分析，要求返回 JSON"""
        system_prompt = (
            "你是资深量化交易研究员。请基于提供的数据输出严格的JSON格式分析结果。"
            "JSON需包含: direction (long/short/neutral), conviction (0.0-1.0), bullets (数组)."
            "不要输出任何Markdown格式，仅输出纯JSON字符串。"
        )

        user_content = json.dumps(payload, ensure_ascii=False)

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content}
        ]

        data = self._call_api(messages, json_mode=True)

        if data:
            content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
            try:
                # 尝试清洗 Markdown 标记 ```json ... ```
                clean_content = content.replace("```json", "").replace("```", "").strip()
                return json.loads(clean_content)
            except json.JSONDecodeError:
                print(f"❌ [DeepSeek] JSON 解析失败: {content[:50]}...")

        return None

    def analyze_technical_json_with_raw(self, payload: dict):
        """兼容旧接口"""
        res = self.analyze_technical_json(payload)
        if res:
            return res, json.dumps(res, ensure_ascii=False), None
        return None, "", "request_failed"

    # 以下为保留的辅助方法，保持接口兼容
    def summarize_technical(self, symbol: str, as_of: str, daily: dict, weekly: dict) -> Optional[str]:
        # 简化版实现
        user_data = {"symbol": symbol, "date": as_of, "daily": daily, "weekly": weekly}
        messages = [
            {"role": "system", "content": "请简要分析以下技术指标，给出中文结论。"},
            {"role": "user", "content": json.dumps(user_data, ensure_ascii=False)}
        ]
        data = self._call_api(messages)
        if data:
            return data.get("choices", [{}])[0].get("message", {}).get("content")
        return None

    def analyze_news_json_with_raw(self, items: list[dict], symbol: str):
        system = "你是资深期货研究员。请基于新闻列表抽取关键事件。输出严格JSON: {events:[], summary:string}。"
        user = {"symbol": symbol, "items": items[:30]}  # 限制长度防止超Token
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": json.dumps(user, ensure_ascii=False)}
        ]
        data = self._call_api(messages, json_mode=True)
        if not data: return None, None, "failed"

        raw = data.get("choices", [{}])[0].get("message", {}).get("content", "")
        try:
            return json.loads(raw), raw, None
        except:
            return None, raw, "parse_error"

    def propose_news_queries_with_raw(self, symbol: str, keywords: list[str], days: int = 7):
        system = "输出严格JSON：{\"queries\": [\"string\"], \"must_keywords\": [\"string\"]}。"
        user = {"symbol": symbol, "keywords": keywords}
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": json.dumps(user, ensure_ascii=False)}
        ]
        data = self._call_api(messages, json_mode=True)
        if not data: return None, None, "failed"

        raw = data.get("choices", [{}])[0].get("message", {}).get("content", "")
        try:
            return json.loads(raw), raw, None
        except:
            return None, raw, "parse_error"