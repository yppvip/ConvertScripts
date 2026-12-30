import os

A = "E:/Code/convert/"
B = "E:/Document/项目/ZH6800-智能一致性校核/打印报文/四方打印"
print(os.path.relpath(B, start=A))