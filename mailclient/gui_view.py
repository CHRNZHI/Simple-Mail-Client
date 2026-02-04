#!/usr/bin/env python
# -*- coding: utf-8 -*-

import tkinter as tk
from tkinter import ttk, scrolledtext

class ViewMailDialog:
    def __init__(self, parent, mail_data):
        self.parent = parent
        
        self.top = tk.Toplevel(parent)
        self.top.title("查看邮件")
        self.top.geometry("800x600")
        self.top.transient(parent)
        
        self.create_widgets(mail_data)
    
    def create_widgets(self, mail_data):
        """创建界面组件"""
        main_frame = ttk.Frame(self.top, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 邮件头信息
        header_frame = ttk.LabelFrame(main_frame, text="邮件信息", padding="10")
        header_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 发件人
        from_frame = ttk.Frame(header_frame)
        from_frame.pack(fill=tk.X, pady=2)
        ttk.Label(from_frame, text="发件人:", width=8).pack(side=tk.LEFT)
        ttk.Label(from_frame, text=mail_data.get('from', '未知')).pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # 收件人
        to_frame = ttk.Frame(header_frame)
        to_frame.pack(fill=tk.X, pady=2)
        ttk.Label(to_frame, text="收件人:", width=8).pack(side=tk.LEFT)
        ttk.Label(to_frame, text=mail_data.get('to', '未知')).pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # 主题
        subject_frame = ttk.Frame(header_frame)
        subject_frame.pack(fill=tk.X, pady=2)
        ttk.Label(subject_frame, text="主题:", width=8).pack(side=tk.LEFT)
        ttk.Label(subject_frame, text=mail_data.get('subject', '无主题')).pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # 日期
        date_frame = ttk.Frame(header_frame)
        date_frame.pack(fill=tk.X, pady=2)
        ttk.Label(date_frame, text="日期:", width=8).pack(side=tk.LEFT)
        ttk.Label(date_frame, text=mail_data.get('date', '未知')).pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # 邮件正文
        content_frame = ttk.LabelFrame(main_frame, text="邮件正文", padding="10")
        content_frame.pack(fill=tk.BOTH, expand=True)
        
        content_text = scrolledtext.ScrolledText(content_frame, wrap=tk.WORD)
        content_text.pack(fill=tk.BOTH, expand=True)
        
        # 插入内容
        content = mail_data.get('content', '[无内容]')
        content_text.insert(1.0, content)
        content_text.config(state=tk.DISABLED)  # 设为只读
        
        # 关闭按钮
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(pady=10)
        
        ttk.Button(button_frame, text="关闭", command=self.top.destroy).pack()