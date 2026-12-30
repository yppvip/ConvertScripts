r"""将十六进制报文文本转换为原始二进制文件。

在 PowerShell 中进入脚本所在目录，激活虚拟环境：
    & 'D:/WorkProject/PythonVenv/Python3.13/Paddle/Scripts/Activate.ps1'

用法：python .\HexToBinary.py 输入文件 [输出文件]
请在脚本名前加 python，直接运行 .\HexToBinary.py 会使用 Windows 的文件关联。
输入文件可以没有扩展名。每个字节用两位十六进制数字表示，
例如 1B 40 0D 0A 或 1B400D0A。支持多行报文和空行。

省略输出路径时，在输入文件同目录生成 capture.bin：
    python .\HexToBinary.py 'E:/Document/项目/ZH6800-智能一致性校核/打印报文/南自/南自测试'

如果输出文件已存在，脚本会报错。可指定新的输出路径，例如：
    python .\HexToBinary.py 'E:/Document/项目/ZH6800-智能一致性校核/打印报文/南自/南自测试' .\capture-new.bin

也可以直接调用虚拟环境中的解释器。路径含空格时用引号括起来：
    & 'D:/WorkProject/PythonVenv/Python3.13/Paddle/Scripts/python.exe' .\HexToBinary.py 'E:/Document/项目/ZH6800-智能一致性校核/打印报文/四方打印/四方整理报文CSC326 - 原始.txt' .\CSC326.bin
"""

import argparse
from pathlib import Path


def read_packets(source: Path) -> bytearray:
    """按原文顺序拼接报文，保留报文中的所有字节。"""
    data = bytearray()
    # 串口日志可能带有 UTF-8 BOM，读取时自动跳过。
    with source.open("r", encoding="utf-8-sig") as stream:
        for line_number, line in enumerate(stream, start=1):
            # fromhex 忽略空格、制表符和换行，也支持连续写法如 1B401C26。
            # 逐行解析便于定位错误，文本中的空行不会产生额外字节。
            try:
                data.extend(bytes.fromhex(line))
            except ValueError as error:
                raise ValueError(
                    f"{source} 第 {line_number} 行"
                    "存在非法字符或不完整的十六进制字节"
                ) from error

    if not data:
        raise ValueError(f"{source} 中没有报文数据")
    return data


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("source", type=Path, help="十六进制报文文本路径")
    parser.add_argument(
        "output", type=Path, nargs="?", help="输出路径，默认为输入文件同目录下的 capture.bin"
    )
    args = parser.parse_args()
    output = args.output or args.source.with_name("capture.bin")

    try:
        # 先校验全部报文，再独占创建文件，避免覆盖已有抓包或写入部分报文。
        data = read_packets(args.source)
        with output.open("xb") as stream:
            stream.write(data)
    except FileExistsError:
        parser.error(f"输出文件已存在，请指定其他路径。{output}")
    except (OSError, ValueError) as error:
        parser.error(str(error))

    print(f"已生成 {output}，共 {len(data)} 字节")


if __name__ == "__main__":
    main()
