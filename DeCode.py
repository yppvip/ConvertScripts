"""
将字节码解码为文本
"""

"""
UTF8编码解码为文本
"""
s = r'\xE6\x96\xB0\xE5\xA2\x9E\xE4\xBB\xBD\xE6\x95\xB0\xEF\xBC\x9A'

result = bytes(
    int(x, 16) for x in s.split('\\x') if x
).decode('utf-8')

print(result)