
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

r"""
======================================================================
文件字符编码及换行符检测工具
======================================================================

一、功能说明

    1. 检测单个文件的字符编码和换行符类型。
    2. 检测指定目录下的所有文件。
    3. 默认递归扫描所有子目录。
    4. 默认优先识别中文编码，减少 GBK 等中文编码被误判为
       ISO-8859-1、ISO-8859-15、Windows-1252 等西欧编码。
    5. 支持 ASCII、UTF-8、UTF-8 BOM、UTF-16、UTF-32、
       GB2312、GBK、GB18030 等字符编码。
    6. 支持 LF、CRLF、CR 和混合换行符检测。
    7. 统计各种换行符的数量。
    8. 自动跳过疑似二进制文件。
    9. 本工具仅检测文件，不修改原始文件。

二、环境要求

    Python 3.8 或以上版本。

    安装第三方依赖：
        python -m pip install chardet

三、使用方法

    1. 检测单个文件：
        python CheckCharsetAndEol.py test.txt

    2. 检测指定目录（递归扫描子目录）：
        python CheckCharsetAndEol.py ./src

    3. 检测当前目录：
        python CheckCharsetAndEol.py .
        python CheckCharsetAndEol.py

    4. 检测目录，但不扫描子目录：
        python CheckCharsetAndEol.py ./src -n

    5. 仅检测指定后缀的文件：
        python CheckCharsetAndEol.py ./src -e .py .java .txt

    6. Windows 路径示例：
        python CheckCharsetAndEol.py "D:\project\src"

    7. 关闭中文编码优先检测，使用自动编码推测：
        python CheckCharsetAndEol.py ./src --auto

    8. 将检测结果保存到文件：
        python CheckCharsetAndEol.py ./src > result.txt

       建议将结果文件保存到待检测目录之外。

    9. 查看帮助信息：
        python CheckCharsetAndEol.py -h

四、换行符类型说明

    LF    : \n      Linux / Unix / 现代 macOS
    CRLF  : \r\n    Windows
    CR    : \r      早期 Mac OS
    MIXED : 混合换行符
    NONE  : 无换行符

五、默认字符编码检测顺序

    1. 空文件
    2. BOM 标记
    3. 无 BOM 的 UTF-16 / UTF-32
    4. ASCII
    5. UTF-8
    6. GB2312
    7. GBK
    8. GB18030
    9. chardet 自动检测

六、注意事项

    1. 字符编码检测具有一定的推测性，无法保证完全准确。
    2. GB2312、GBK、GB18030 存在兼容关系。
       如果文件内容同时符合多种编码，则优先返回字符集
       范围较小的兼容编码，不代表文件原始保存编码。
    3. 纯英文文件可能被识别为 ASCII。
    4. 中文优先模式适合以中文为主的项目。
       对于多语言项目，可以使用 --auto 参数。
    5. 二进制文件识别采用启发式判断，可能存在误判。
    6. 当前脚本一次性读取整个文件，超大文件可能占用
       较多内存。
======================================================================
"""

import argparse
import codecs
import sys
from pathlib import Path

try:
    import chardet
except ImportError:
    raise SystemExit(
        "缺少 chardet 模块，请执行：\n"
        "python -m pip install chardet"
    )


# ============================================================
# 全局配置
# ============================================================

SEPARATOR = "-" * 80
TITLE_SEPARATOR = "=" * 80

# 中文编码检测顺序
CHINESE_ENCODINGS = [
    ("GB2312", "gb2312"),
    ("GBK", "gbk"),
    ("GB18030", "gb18030"),
]

# BOM 标记
# 注意：UTF-32 必须在 UTF-16 之前检测
BOM_TYPES = [
    (codecs.BOM_UTF32_LE, "UTF-32 LE BOM", "utf-32"),
    (codecs.BOM_UTF32_BE, "UTF-32 BE BOM", "utf-32"),
    (codecs.BOM_UTF8, "UTF-8 BOM", "utf-8-sig"),
    (codecs.BOM_UTF16_LE, "UTF-16 LE BOM", "utf-16"),
    (codecs.BOM_UTF16_BE, "UTF-16 BE BOM", "utf-16"),
]


# ============================================================
# 中文字符检测
# ============================================================

def is_chinese_char(char):
    """判断字符是否属于常见的 CJK 汉字范围。"""

    code = ord(char)

    return (
        0x3400 <= code <= 0x4DBF
        or 0x4E00 <= code <= 0x9FFF
        or 0xF900 <= code <= 0xFAFF
        or 0x20000 <= code <= 0x2EBEF
        or 0x30000 <= code <= 0x323AF
    )


def count_chinese_chars(text):
    """统计文本中的汉字数量。"""

    return sum(
        1 for char in text
        if is_chinese_char(char)
    )


# ============================================================
# 二进制文件检测
# ============================================================

def is_binary(data):
    """
    根据异常控制字符比例判断是否为疑似二进制文件。

    注意：
        UTF-16、UTF-32 编码不能直接使用此函数判断，
        因为这些编码可能包含大量空字节。
    """

    if not data:
        return False

    # 常见二进制文件头
    binary_signatures = (
        b"\x89PNG\r\n\x1a\n",   # PNG
        b"\xff\xd8\xff",        # JPEG
        b"GIF87a",              # GIF
        b"GIF89a",              # GIF
        b"%PDF-",               # PDF
        b"PK\x03\x04",          # ZIP / JAR / DOCX
        b"PK\x05\x06",          # 空 ZIP
        b"\x7fELF",             # Linux ELF
        b"\x1f\x8b",            # GZIP
        b"7z\xbc\xaf\x27\x1c",  # 7-Zip
        b"Rar!\x1a\x07",        # RAR
        b"\xca\xfe\xba\xbe",    # Java Class
        b"\xd0\xcf\x11\xe0",    # OLE 文档
        b"SQLite format 3\x00", # SQLite
    )

    if data.startswith(binary_signatures):
        return True

    # 取前 8192 字节作为检测样本
    sample = data[:8192]

    # 普通文本中允许出现的控制字符
    allowed = {
        9,   # TAB
        10,  # LF
        12,  # FF
        13,  # CR
    }

    control_count = sum(
        1 for byte in sample
        if byte < 32 and byte not in allowed
    )

    # 异常控制字符比例超过 10%，视为疑似二进制文件
    return control_count / len(sample) > 0.1


def is_text_content(text):
    """根据解码后的内容判断是否为疑似文本。"""

    if not text:
        return True

    sample = text[:8192]

    abnormal_count = sum(
        1 for char in sample
        if (
            not char.isprintable()
            and char not in "\t\n\r\f"
        )
    )

    return abnormal_count / len(sample) <= 0.1


# ============================================================
# 字符编码检测
# ============================================================

def detect_encoding(data, prefer_chinese=True):
    """
    检测文件字符编码。

    参数：
        data           : 文件原始字节数据
        prefer_chinese : 是否优先检测中文编码

    返回：
        name       : 显示的编码名称
        encoding   : Python 解码使用的编码名称
        confidence : chardet 统计置信度，None 表示未计算
        method     : 编码检测方式
    """

    # --------------------------------------------------------
    # 1. 空文件
    # --------------------------------------------------------

    if not data:
        return "EMPTY", "utf-8", None, "空文件"

    # --------------------------------------------------------
    # 2. 优先检测 BOM 标记
    # --------------------------------------------------------

    for bom, name, encoding in BOM_TYPES:
        if data.startswith(bom):
            return name, encoding, None, "BOM 标记"

    # --------------------------------------------------------
    # 3. 检测无 BOM 的 UTF-16 / UTF-32
    # --------------------------------------------------------

    if b"\x00" in data:

        result = chardet.detect(data)

        encoding = result.get("encoding") or ""
        confidence = result.get("confidence") or 0.0

        if encoding.lower().startswith(
            ("utf-16", "utf-32")
        ):
            try:
                text = data.decode(
                    encoding,
                    errors="strict"
                )

                if is_text_content(text):
                    return (
                        encoding.upper(),
                        encoding,
                        confidence,
                        "Unicode 自动检测"
                    )

            except (UnicodeError, LookupError):
                pass

        return (
            "BINARY",
            None,
            None,
            "疑似二进制文件"
        )

    # --------------------------------------------------------
    # 4. 检测疑似二进制文件
    # --------------------------------------------------------

    if is_binary(data):
        return (
            "BINARY",
            None,
            None,
            "疑似二进制文件"
        )

    # --------------------------------------------------------
    # 5. 检测 ASCII
    # --------------------------------------------------------

    if data.isascii():
        return (
            "ASCII",
            "ascii",
            None,
            "ASCII 字节匹配"
        )

    # --------------------------------------------------------
    # 6. 检测 UTF-8
    # --------------------------------------------------------

    try:
        data.decode("utf-8", errors="strict")

        return (
            "UTF-8",
            "utf-8",
            None,
            "UTF-8 严格解码"
        )

    except UnicodeDecodeError:
        pass

    # --------------------------------------------------------
    # 7. 优先检测中文编码
    #
    #    GB2312 -> GBK -> GB18030
    #
    #    避免中文文件被 chardet 错误识别为：
    #        ISO-8859-1
    #        ISO-8859-15
    #        Windows-1252
    #        Windows-1254
    #        其他西欧编码
    # --------------------------------------------------------

    if prefer_chinese:

        for name, encoding in CHINESE_ENCODINGS:

            try:
                text = data.decode(
                    encoding,
                    errors="strict"
                )

                # 排除包含大量异常控制字符的内容
                if not is_text_content(text):
                    continue

                # 统计中文汉字数量
                chinese_count = count_chinese_chars(text)

                # 解码成功且包含汉字，优先返回中文编码
                if chinese_count > 0:

                    return (
                        name,
                        encoding,
                        None,
                        "中文编码优先匹配"
                    )

            except UnicodeDecodeError:
                continue

    # --------------------------------------------------------
    # 8. 使用 chardet 进行兜底检测
    # --------------------------------------------------------

    result = chardet.detect(data)

    encoding = result.get("encoding")
    confidence = result.get("confidence") or 0.0

    if not encoding:
        return (
            "UNKNOWN",
            None,
            confidence,
            "无法识别编码"
        )

    try:
        data.decode(
            encoding,
            errors="strict"
        )

    except (UnicodeError, LookupError):
        return (
            "UNKNOWN",
            None,
            confidence,
            "自动检测编码解码失败"
        )

    return (
        encoding.upper(),
        encoding,
        confidence,
        "chardet 自动检测"
    )


# ============================================================
# 换行符检测
# ============================================================

def detect_newline(text):
    """
    检测文本换行符类型。

    返回：
        newline_type : 换行符类型
        lf_count     : LF 数量
        crlf_count   : CRLF 数量
        cr_count     : CR 数量
    """

    # 优先统计 CRLF
    crlf_count = text.count("\r\n")

    # 排除 CRLF，避免重复统计
    lf_count = text.count("\n") - crlf_count
    cr_count = text.count("\r") - crlf_count

    newline_types = []

    if lf_count > 0:
        newline_types.append("LF")

    if crlf_count > 0:
        newline_types.append("CRLF")

    if cr_count > 0:
        newline_types.append("CR")

    if not newline_types:
        newline_type = "NONE"

    elif len(newline_types) == 1:
        newline_type = newline_types[0]

    else:
        newline_type = (
            "MIXED("
            + "+".join(newline_types)
            + ")"
        )

    return (
        newline_type,
        lf_count,
        crlf_count,
        cr_count
    )


# ============================================================
# 单个文件检测
# ============================================================

def check_file(file_path, prefer_chinese=True):
    """
    检测单个文件。

    返回：
        status : success / skip / error
        result : 检测结果字典
    """

    try:

        # 必须以二进制方式读取文件
        # 避免 Python 自动转换换行符
        data = file_path.read_bytes()

        file_size = len(data)

        # 检测字符编码
        name, encoding, confidence, method = (
            detect_encoding(
                data,
                prefer_chinese=prefer_chinese
            )
        )

        # 跳过疑似二进制文件
        if name == "BINARY":

            print(f"[跳过] 疑似二进制文件：{file_path}")

            return "skip", None

        # 无法识别编码
        if encoding is None:

            print(f"[失败] 无法识别编码：{file_path}")

            return "error", None

        # 根据检测出的编码进行严格解码
        text = data.decode(
            encoding,
            errors="strict"
        )

        # 检查解码后的文本内容
        if not is_text_content(text):

            print(f"[跳过] 疑似非文本文件：{file_path}")

            return "skip", None

        # 检测换行符
        newline_type, lf, crlf, cr = (
            detect_newline(text)
        )

        # 统计中文汉字数量
        chinese_count = count_chinese_chars(text)

        # 判断文件末尾是否存在换行符
        end_newline = text.endswith(
            ("\r\n", "\n", "\r")
        )

        # 统计换行符总数
        newline_count = lf + crlf + cr

        # 统计文本行数
        if not text:
            line_count = 0
        elif end_newline:
            line_count = newline_count
        else:
            line_count = newline_count + 1

        # 编码置信度显示
        if confidence is None:
            confidence_text = "未计算"
        else:
            confidence_text = f"{confidence:.2%}"

        # 输出检测结果
        print(f"文件路径     : {file_path}")
        print(f"文件大小     : {file_size:,} Bytes")
        print(f"字符编码     : {name}")
        print(f"检测方式     : {method}")
        print(f"编码置信度   : {confidence_text}")
        print(f"中文汉字数量 : {chinese_count:,}")
        print(f"换行符类型   : {newline_type}")
        print(f"LF   数量    : {lf:,}")
        print(f"CRLF 数量    : {crlf:,}")
        print(f"CR   数量    : {cr:,}")
        print(f"换行符总数   : {newline_count:,}")
        print(f"文本行数     : {line_count:,}")
        print(
            f"末尾换行符   : "
            f"{'有' if end_newline else '无'}"
        )

        print(SEPARATOR)

        result = {
            "path": str(file_path),
            "size": file_size,
            "encoding": name,
            "newline": newline_type,
            "confidence": confidence,
            "method": method,
            "chinese_count": chinese_count,
            "lf": lf,
            "crlf": crlf,
            "cr": cr,
            "line_count": line_count,
            "end_newline": end_newline,
        }

        return "success", result

    except Exception as exc:

        print(f"[失败] 文件：{file_path}")
        print(f"错误原因：{exc}")
        print(SEPARATOR)

        return "error", None


# ============================================================
# 文件扫描
# ============================================================

def scan_path(
    path,
    recursive=True,
    extensions=None,
    prefer_chinese=True
):
    """扫描指定文件或目录，并汇总检测结果。"""

    stats = {
        "success": 0,
        "skip": 0,
        "error": 0,
    }

    # 字符编码分布统计
    encoding_stats = {}

    # 换行符类型分布统计
    newline_stats = {}

    # 混合换行符文件列表
    mixed_files = []

    # --------------------------------------------------------
    # 检查路径
    # --------------------------------------------------------

    if not path.exists():

        print(f"[错误] 路径不存在：{path}")

        return 1

    if path.is_file():

        files = [path]

    elif path.is_dir():

        if recursive:
            files = path.rglob("*")
        else:
            files = path.glob("*")

    else:

        print(f"[错误] 不支持的路径类型：{path}")

        return 1

    # --------------------------------------------------------
    # 遍历文件
    # --------------------------------------------------------

    try:

        for file_path in files:

            # 跳过目录及其他非普通文件
            if not file_path.is_file():
                continue

            # 根据文件后缀过滤
            if extensions:

                if file_path.suffix.lower() not in extensions:
                    continue

            # 检测文件
            status, result = check_file(
                file_path,
                prefer_chinese=prefer_chinese
            )

            stats[status] += 1

            if status != "success":
                continue

            # 统计字符编码分布
            encoding = result["encoding"]

            encoding_stats[encoding] = (
                encoding_stats.get(encoding, 0) + 1
            )

            # 统计换行符类型分布
            newline = result["newline"]

            newline_stats[newline] = (
                newline_stats.get(newline, 0) + 1
            )

            # 记录混合换行符文件
            if newline.startswith("MIXED"):

                mixed_files.append(
                    result["path"]
                )

    except OSError as exc:

        print(f"[错误] 扫描目录失败：{exc}")

        stats["error"] += 1

    # --------------------------------------------------------
    # 输出汇总结果
    # --------------------------------------------------------

    print(TITLE_SEPARATOR)
    print("检测结果汇总")
    print(TITLE_SEPARATOR)

    print(f"检测文件总数 : {sum(stats.values()):,}")
    print(f"检测成功     : {stats['success']:,}")
    print(f"跳过文件     : {stats['skip']:,}")
    print(f"检测失败     : {stats['error']:,}")

    # 字符编码统计
    print()
    print("字符编码分布：")
    print(SEPARATOR)

    if encoding_stats:

        for name, count in sorted(
            encoding_stats.items(),
            key=lambda item: (-item[1], item[0])
        ):
            print(f"{name:<25} : {count:,}")

    else:
        print("无检测结果")

    # 换行符统计
    print()
    print("换行符类型分布：")
    print(SEPARATOR)

    if newline_stats:

        for name, count in sorted(
            newline_stats.items(),
            key=lambda item: (-item[1], item[0])
        ):
            print(f"{name:<25} : {count:,}")

    else:
        print("无检测结果")

    # 混合换行符文件
    if mixed_files:

        print()
        print("存在混合换行符的文件：")
        print(SEPARATOR)

        for index, file_path in enumerate(
            mixed_files,
            start=1
        ):
            print(f"{index}. {file_path}")

    print(TITLE_SEPARATOR)
    print("检测完成")
    print(TITLE_SEPARATOR)

    # 存在检测失败时返回非零退出码
    return 1 if stats["error"] else 0


# ============================================================
# 程序入口
# ============================================================

def main():
    """解析命令行参数并启动检测。"""

    parser = argparse.ArgumentParser(
        description=(
            "检测文件或目录的字符编码及换行符类型"
        ),
        formatter_class=argparse.RawTextHelpFormatter
    )

    parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="待检测的文件或目录，默认为当前目录"
    )

    parser.add_argument(
        "-n",
        "--no-recursive",
        action="store_true",
        help="不递归扫描子目录"
    )

    parser.add_argument(
        "-e",
        "--extensions",
        nargs="+",
        help="指定文件后缀，例如：-e .py .java .txt"
    )

    parser.add_argument(
        "--auto",
        action="store_true",
        help="关闭中文编码优先检测"
    )

    args = parser.parse_args()

    # 获取绝对路径
    path = Path(args.path).expanduser().resolve()

    # 处理文件后缀
    extensions = None

    if args.extensions:

        extensions = {
            "." + ext.lower().lstrip(".")
            for ext in args.extensions
        }

    # 是否递归扫描
    recursive = not args.no_recursive

    # 是否优先检测中文编码
    prefer_chinese = not args.auto

    # 输出运行参数
    print(TITLE_SEPARATOR)
    print("文件字符编码及换行符检测工具")
    print(TITLE_SEPARATOR)

    print(f"检测路径     : {path}")
    print(
        f"递归扫描     : "
        f"{'是' if recursive else '否'}"
    )
    print(
        f"中文编码优先 : "
        f"{'是' if prefer_chinese else '否'}"
    )

    if extensions:

        print(
            "文件后缀过滤 : "
            + ", ".join(sorted(extensions))
        )

    else:

        print("文件后缀过滤 : 不限制")

    print(TITLE_SEPARATOR)

    return scan_path(
        path=path,
        recursive=recursive,
        extensions=extensions,
        prefer_chinese=prefer_chinese
    )


if __name__ == "__main__":

    try:

        sys.exit(main())

    except KeyboardInterrupt:

        print("\n[中断] 用户取消检测")

        sys.exit(130)
