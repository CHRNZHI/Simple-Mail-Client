#!/usr/bin/env python
# -*- coding: utf-8 -*-

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox

class SendMailDialog:
    def __init__(self, parent, account):
        self.parent = parent
        self.account = account
        self.result = None
        
        self.top = tk.Toplevel(parent)
        self.top.title("发送邮件")
        self.top.geometry("700x600")
        self.top.transient(parent)
        self.top.grab_set()
        
        self.create_widgets()
    
    def create_widgets(self):
        """创建界面组件"""
        main_frame = ttk.Frame(self.top, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(main_frame, text=f"发件人: {self.account['email']}", font=('Arial', 10)).grid(
            row=0, column=0, columnspan=2, sticky=tk.W, pady=(0, 10))
        
        # 收件人
        ttk.Label(main_frame, text="收件人:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.to_entry = ttk.Entry(main_frame, width=50)
        self.to_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=5, padx=(5, 0))
        
        # 主题
        ttk.Label(main_frame, text="主题:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.subject_entry = ttk.Entry(main_frame, width=50)
        self.subject_entry.grid(row=2, column=1, sticky=(tk.W, tk.E), pady=5, padx=(5, 0))
        
        # 正文
        ttk.Label(main_frame, text="正文:").grid(row=3, column=0, sticky=tk.NW, pady=5)
        self.content_text = scrolledtext.ScrolledText(main_frame, width=50, height=20)
        self.content_text.grid(row=3, column=1, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5, padx=(5, 0))
        
        # 安全发送选项
        self.use_secure = tk.BooleanVar(value=False)
        ttk.Checkbutton(main_frame, text="使用安全发送", variable=self.use_secure).grid(
            row=4, column=1, sticky=tk.W, pady=10)
        
        # 按钮
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=5, column=0, columnspan=2, pady=20)
        
        ttk.Button(button_frame, text="发送", command=self.on_send).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="取消", command=self.on_cancel).pack(side=tk.LEFT, padx=5)
        
        # 配置网格权重
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(3, weight=1)
    
    def on_send(self):
        """发送按钮点击事件"""
        to_email = self.to_entry.get().strip()
        subject = self.subject_entry.get().strip()
        content = self.content_text.get(1.0, tk.END).strip()
        
        if not to_email:
            messagebox.showerror("错误", "请输入收件人")
            return
        
        if not subject:
            messagebox.showerror("错误", "请输入主题")
            return
        
        if not content:
            messagebox.showerror("错误", "请输入正文")
            return
        
        # 创建邮件数据
        self.result = {
            "from": self.account["email"],
            "from_name": self.account.get("display_name", self.account["email"].split('@')[0]),
            "to": to_email,
            "to_name": to_email.split('@')[0],
            "subject": subject,
            "content": content,
            "use_secure": self.use_secure.get()
        }
        
        self.top.destroy()
    
    def on_cancel(self):
        """取消按钮点击事件"""
        self.top.destroy()