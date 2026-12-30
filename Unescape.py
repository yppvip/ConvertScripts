"""
将包含 JSON 转义字符的文本还原成可读文本，并将转换结果保存到 output.txt。
对于每行一个 JSON 对象的日志，展开能解析为 JSON 对象或数组的 payload。
示例：
"Hello\nWorld\t123"
转换为
Hello
World	123
使用示例:
python Unescape.py input.txt
"""
import json
import sys


def json_value_to_text(value: str) -> str:
    """
    将 JSON/程序形式的字符串转换成人可读文本。

    例如：
        "hello\\nworld\\t123"
    转换为：
        hello
        world   123
    """

    value = value.strip()

    # 如果输入本身已经带 JSON 双引号，直接解析
    if value.startswith('"') and value.endswith('"'):
        return json.loads(value)

    # 如果只复制了字符串内容，没有外层双引号
    return json.loads('"' + value + '"')


def json_log_to_text(text: str) -> str:
    lines = text.split("\n")
    for index, line in enumerate(lines):
        if not line.strip():
            continue

        record = json.loads(line)
        if not isinstance(record, dict):
            raise ValueError(f"日志第 {index + 1} 行应为 JSON 对象")

        payload = record.get("payload")
        if isinstance(payload, str) and payload.lstrip().startswith(("{", "[")):
            try:
                decoded_payload = json.loads(payload)
            except json.JSONDecodeError:
                pass
            else:
                record["payload"] = decoded_payload

        lines[index] = json.dumps(record, ensure_ascii=False)

    return "\n".join(lines)


def convert_file(file_path: str):
    with open(file_path, "r", encoding="utf-8") as f:
        encoded_text = f.read()

    try:
        readable_text = json_value_to_text(encoded_text)
    except json.JSONDecodeError:
        if not encoded_text.lstrip().startswith("{"):
            raise
        readable_text = json_log_to_text(encoded_text)

    print("===== 转换结果 =====")
    print(readable_text)

    with open("output.txt", "w", encoding="utf-8") as f:
        f.write(readable_text)

    print("\n已生成 output.txt")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python Unescape.py input.txt")
        sys.exit(1)

    convert_file(sys.argv[1])
