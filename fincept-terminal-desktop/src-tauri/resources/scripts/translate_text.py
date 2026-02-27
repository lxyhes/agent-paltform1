import sys
import json

# 尝试导入 deep_translator，如果没有安装，脚本会回退到不翻译模式，防止程序崩溃
try:
    from deep_translator import GoogleTranslator

    HAS_TRANSLATOR = True
except ImportError:
    sys.stderr.write("Error: 'deep-translator' library not found. Please pip install deep-translator.\n")
    HAS_TRANSLATOR = False


def translate_news_batch(news_data):
    """
    接收新闻列表，翻译 headline 和 summary 字段。
    如果翻译失败，保留原文。
    """
    if not HAS_TRANSLATOR:
        return news_data

    # 实例化翻译器，目标语言为简体中文 (zh-CN)
    # 使用 GoogleTranslator 是因为其免费且支持自动语言检测
    translator = GoogleTranslator(source='auto', target='zh-CN')

    translated_data = []

    for item in news_data:
        try:
            # 创建副本以避免修改原始引用的副作用
            new_item = item.copy()

            # --- 1. 翻译 Headline (标题) ---
            if 'headline' in new_item and new_item['headline']:
                # 限制长度以防止 API 请求过长报错，通常标题不会超过 1000 字符
                text = str(new_item['headline'])[:1000]
                # 只有当文本包含英文字符时才翻译（简单的预检查优化）
                if any(ord(c) < 128 and c.isalpha() for c in text):
                    new_item['headline'] = translator.translate(text)

            # --- 2. 翻译 Summary (摘要) ---
            if 'summary' in new_item and new_item['summary']:
                # 限制长度，防止请求过大导致连接重置或超时
                text = str(new_item['summary'])[:3000]
                if any(ord(c) < 128 and c.isalpha() for c in text):
                    new_item['summary'] = translator.translate(text)

            translated_data.append(new_item)

        except Exception as e:
            # 如果单条新闻翻译出错，捕获异常，打印日志到 stderr，并保留原条目
            # 这样不会因为一条新闻的格式问题导致整个列表丢失
            sys.stderr.write(f"Translation warning for item {item.get('id', '?')}: {e}\n")
            translated_data.append(item)

    return translated_data


if __name__ == "__main__":
    # --- 关键配置：设置标准输入输出编码为 UTF-8 ---
    # Windows 默认可能是 GBK，这会导致 JSON 解析或输出中文时乱码
    try:
        sys.stdin.reconfigure(encoding='utf-8')
        sys.stdout.reconfigure(encoding='utf-8')
    except AttributeError:
        # Python 3.7 以下版本不支持 reconfigure，通常现在的环境都是 3.8+
        pass

    try:
        # 1. 从 Rust (Stdin) 读取原始 JSON 数据
        input_str = sys.stdin.read()

        # 处理空输入的情况
        if not input_str or not input_str.strip():
            print("[]")
            sys.exit(0)

        # 2. 解析 JSON
        data = json.loads(input_str)

        # 3. 执行批量翻译逻辑
        # 如果数据量巨大（例如超过50条），Google Translate API 可能会变慢。
        # 考虑到是 RSS 源，通常一次更新的数量在可接受范围内。
        result = translate_news_batch(data)

        # 4. 将结果转回 JSON 输出到 Stdout 供 Rust 读取
        # ensure_ascii=False 确保输出的是可读的中文，而不是 \uXXXX 转义符
        print(json.dumps(result, ensure_ascii=False))

    except Exception as e:
        # --- 全局错误处理 ---
        # 如果发生严重错误（如 JSON 格式错误），记录到 Stderr
        sys.stderr.write(f"Critical Python Script Error: {e}\n")
        # 必须输出一个合法的空 JSON 数组，否则 Rust端的 serde_json::from_str 会 panic
        print("[]")