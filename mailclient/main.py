#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
邮件客户端GUI版 - 主程序入口
"""

import sys
import os

# 修复Windows下的编码问题
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# 添加当前目录到路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from gui_main import MailClientGUI

def main():
    """主函数"""
    app = MailClientGUI()
    app.run()

if __name__ == "__main__":
    main()