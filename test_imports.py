#!/usr/bin/env python3
# 测试导入NumPy和OpenCV

print("开始测试导入...")

try:
    import numpy
    print(f"成功导入NumPy: {numpy.__version__}")
except Exception as e:
    print(f"导入NumPy失败: {e}")

try:
    import cv2
    print(f"成功导入OpenCV: {cv2.__version__}")
except Exception as e:
    print(f"导入OpenCV失败: {e}")

print("测试完成")