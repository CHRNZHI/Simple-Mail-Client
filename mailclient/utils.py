#!/usr/bin/env python
# -*- coding: utf-8 -*-

import re

def validate_email(email):
    """验证邮箱格式"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def parse_email_address(email_str):
    """解析邮箱地址"""
    # 从 "名字 <email@example.com>" 格式中提取邮箱
    match = re.search(r'<(.+?)>', email_str)
    if match:
        return match.group(1)
    return email_str

def format_date(date_str):
    """格式化日期"""
    # 简化日期显示
    if not date_str:
        return ""
    
    # 尝试解析常见日期格式
    return date_str[:16] if len(date_str) > 16 else date_str