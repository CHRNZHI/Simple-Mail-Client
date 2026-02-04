#!/usr/bin/env python
# -*- coding: utf-8 -*-

import tkinter as tk
from tkinter import ttk, messagebox
import getpass

class LoginDialog:
    def __init__(self, parent):
        self.parent = parent
        self.result = None
        
        self.top = tk.Toplevel(parent)
        self.top.title("添加邮件账户")
        self.top.geometry("500x400")
        self.top.transient(parent)
        self.top.grab_set()
        
        self.create_widgets()
    
    def create_widgets(self):
        """创建界面组件"""
        main_frame = ttk.Frame(self.top, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(main_frame, text="添加邮件账户", font=('Arial', 14)).grid(row=0, column=0, columnspan=2, pady=(0, 20))
        
        # 邮箱类型选择
        ttk.Label(main_frame, text="邮箱类型:").grid(row=1, column=0, sticky=tk.W, pady=5)
        
        self.email_type = tk.StringVar(value="qq")
        email_types = [
            ("QQ邮箱", "qq"),
            ("163邮箱", "163"),
            ("中科院邮箱", "cas"),
            ("新浪邮箱", "sina"),
            ("自定义", "custom")
        ]
        
        for i, (text, value) in enumerate(email_types):
            ttk.Radiobutton(main_frame, text=text, variable=self.email_type, 
                           value=value, command=self.on_type_changed).grid(row=2+i, column=0, sticky=tk.W, pady=2)
        
        # 服务器配置框架
        server_frame = ttk.LabelFrame(main_frame, text="服务器配置", padding="10")
        server_frame.grid(row=1, column=1, rowspan=6, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(20, 0))
        
        # SMTP配置
        ttk.Label(server_frame, text="SMTP服务器:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.smtp_server = ttk.Entry(server_frame, width=25)
        self.smtp_server.grid(row=0, column=1, pady=5, padx=(5, 0))
        
        ttk.Label(server_frame, text="SMTP端口:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.smtp_port = ttk.Entry(server_frame, width=10)
        self.smtp_port.grid(row=1, column=1, sticky=tk.W, pady=5, padx=(5, 0))
        
        self.smtp_ssl = tk.BooleanVar(value=True)
        ttk.Checkbutton(server_frame, text="使用SSL", variable=self.smtp_ssl).grid(row=1, column=2, padx=(10, 0))
        
        # POP3配置
        ttk.Label(server_frame, text="POP3服务器:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.pop3_server = ttk.Entry(server_frame, width=25)
        self.pop3_server.grid(row=2, column=1, pady=5, padx=(5, 0))
        
        ttk.Label(server_frame, text="POP3端口:").grid(row=3, column=0, sticky=tk.W, pady=5)
        self.pop3_port = ttk.Entry(server_frame, width=10)
        self.pop3_port.grid(row=3, column=1, sticky=tk.W, pady=5, padx=(5, 0))
        
        self.pop3_ssl = tk.BooleanVar(value=True)
        ttk.Checkbutton(server_frame, text="使用SSL", variable=self.pop3_ssl).grid(row=3, column=2, padx=(10, 0))
        
        # 账户信息
        ttk.Label(main_frame, text="邮箱地址:").grid(row=7, column=0, sticky=tk.W, pady=10)
        self.email = ttk.Entry(main_frame, width=30)
        self.email.grid(row=7, column=1, sticky=tk.W, pady=10, padx=(5, 0))
        
        ttk.Label(main_frame, text="密码/授权码:").grid(row=8, column=0, sticky=tk.W, pady=5)
        self.password = ttk.Entry(main_frame, width=30, show="*")
        self.password.grid(row=8, column=1, sticky=tk.W, pady=5, padx=(5, 0))
        
        ttk.Label(main_frame, text="显示名称:").grid(row=9, column=0, sticky=tk.W, pady=5)
        self.display_name = ttk.Entry(main_frame, width=30)
        self.display_name.grid(row=9, column=1, sticky=tk.W, pady=5, padx=(5, 0))
        
        # 按钮
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=10, column=0, columnspan=2, pady=20)
        
        ttk.Button(button_frame, text="确定", command=self.on_ok).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="取消", command=self.on_cancel).pack(side=tk.LEFT, padx=5)
        
        # 设置默认值
        self.set_default_servers()
    
    def set_default_servers(self):
        """设置默认服务器配置"""
        email_type = self.email_type.get()
        
        if email_type == "qq":
            self.smtp_server.delete(0, tk.END)
            self.smtp_server.insert(0, "smtp.qq.com")
            self.smtp_port.delete(0, tk.END)
            self.smtp_port.insert(0, "465")
            
            self.pop3_server.delete(0, tk.END)
            self.pop3_server.insert(0, "pop.qq.com")
            self.pop3_port.delete(0, tk.END)
            self.pop3_port.insert(0, "995")
            
        elif email_type == "163":
            self.smtp_server.delete(0, tk.END)
            self.smtp_server.insert(0, "smtp.163.com")
            self.smtp_port.delete(0, tk.END)
            self.smtp_port.insert(0, "465")
            
            self.pop3_server.delete(0, tk.END)
            self.pop3_server.insert(0, "pop.163.com")
            self.pop3_port.delete(0, tk.END)
            self.pop3_port.insert(0, "995")
            
        elif email_type == "cas":
            self.smtp_server.delete(0, tk.END)
            self.smtp_server.insert(0, "mail.cstnet.cn")
            self.smtp_port.delete(0, tk.END)
            self.smtp_port.insert(0, "465")
            
            self.pop3_server.delete(0, tk.END)
            self.pop3_server.insert(0, "mail.cstnet.cn")
            self.pop3_port.delete(0, tk.END)
            self.pop3_port.insert(0, "995")
            
        elif email_type == "sina":
            self.smtp_server.delete(0, tk.END)
            self.smtp_server.insert(0, "smtp.sina.com")
            self.smtp_port.delete(0, tk.END)
            self.smtp_port.insert(0, "465")
            
            self.pop3_server.delete(0, tk.END)
            self.pop3_server.insert(0, "pop.sina.com")
            self.pop3_port.delete(0, tk.END)
            self.pop3_port.insert(0, "995")
    
    def on_type_changed(self):
        """邮箱类型改变事件"""
        self.set_default_servers()
    
    def on_ok(self):
        """确定按钮点击事件"""
        # 验证输入
        if not self.email.get():
            messagebox.showerror("错误", "请输入邮箱地址")
            return
        
        if not self.password.get():
            messagebox.showerror("错误", "请输入密码")
            return
        
        if not self.smtp_server.get():
            messagebox.showerror("错误", "请输入SMTP服务器")
            return
        
        if not self.pop3_server.get():
            messagebox.showerror("错误", "请输入POP3服务器")
            return
        
        # 创建账户配置
        self.result = {
            "email": self.email.get(),
            "password": self.password.get(),
            "display_name": self.display_name.get() or self.email.get().split('@')[0],
            "server": {
                "name": self.get_server_name(),
                "smtp_server": self.smtp_server.get(),
                "smtp_port": int(self.smtp_port.get()),
                "smtp_ssl": self.smtp_ssl.get(),
                "pop3_server": self.pop3_server.get(),
                "pop3_port": int(self.pop3_port.get()),
                "pop3_ssl": self.pop3_ssl.get()
            }
        }
        
        self.top.destroy()
    
    def get_server_name(self):
        """获取服务器名称"""
        email_type = self.email_type.get()
        names = {
            "qq": "QQ邮箱",
            "163": "163邮箱",
            "cas": "中科院邮箱",
            "sina": "新浪邮箱",
            "custom": "自定义邮箱"
        }
        return names.get(email_type, "自定义邮箱")
    
    def on_cancel(self):
        """取消按钮点击事件"""
        self.top.destroy()