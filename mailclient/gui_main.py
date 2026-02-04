#!/usr/bin/env python
# -*- coding: utf-8 -*-

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import queue
from datetime import datetime
from config import load_config, save_config
from smtp_client import SMTPClient
from pop3_client import POP3Client
from gui_view import ViewMailDialog
class MailClientGUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("邮件客户端 v1.0")
        self.root.geometry("1000x700")
        
        # 加载配置
        self.config = load_config()
        self.current_account = None
        
        # 消息队列（用于线程间通信）
        self.message_queue = queue.Queue()
        
        # 创建界面
        self.create_widgets()
        
        # 定时检查消息队列
        self.check_queue()
    
    def create_widgets(self):
        """创建界面组件"""
        # 菜单栏
        
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # 文件菜单
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="文件", menu=file_menu)
        file_menu.add_command(label="退出", command=self.root.quit)
        
        # 账户菜单
        account_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="账户", menu=account_menu)
        account_menu.add_command(label="添加账户", command=self.add_account)
        account_menu.add_command(label="管理账户", command=self.manage_accounts)
        
        # 邮件菜单
        mail_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="邮件", menu=mail_menu)
        mail_menu.add_command(label="发送邮件", command=self.send_mail)
        mail_menu.add_command(label="接收邮件", command=self.receive_mail)
        
        # 帮助菜单
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="帮助", menu=help_menu)
        help_menu.add_command(label="关于", command=self.show_about)
        
        # 主界面框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 账户选择区域
        account_frame = ttk.LabelFrame(main_frame, text="账户选择", padding="5")
        account_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        ttk.Label(account_frame, text="选择账户:").grid(row=0, column=0, padx=5)
        
        self.account_var = tk.StringVar()
        self.account_combo = ttk.Combobox(account_frame, textvariable=self.account_var, width=40)
        self.account_combo.grid(row=0, column=1, padx=5)
        self.account_combo.bind('<<ComboboxSelected>>', self.on_account_selected)
        
        # 刷新账户列表
        self.refresh_account_list()
        
        # 快速操作按钮
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=1, column=0, columnspan=2, pady=(0, 10))
        
        ttk.Button(button_frame, text="发送邮件", command=self.send_mail).grid(row=0, column=0, padx=5)
        ttk.Button(button_frame, text="接收邮件", command=self.receive_mail).grid(row=0, column=1, padx=5)
        # ttk.Button(button_frame, text="查看邮件", command=self.view_mail).grid(row=0, column=2, padx=5)
        
        # 邮件列表区域
        list_frame = ttk.LabelFrame(main_frame, text="邮件列表", padding="5")
        list_frame.grid(row=2, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 5))
        
        # 创建邮件列表树
        columns = ('id', 'sender', 'subject', 'date', 'fulldata')  # 使用全小写
        self.mail_tree = ttk.Treeview(list_frame, columns=columns, show='headings')

# 设置列
        self.mail_tree.heading('id', text='#')
        self.mail_tree.heading('sender', text='发件人')
        self.mail_tree.heading('subject', text='主题')
        self.mail_tree.heading('date', text='日期')
        self.mail_tree.heading('fulldata', text='')  # 空标题

        self.mail_tree.column('id', width=50)
        self.mail_tree.column('sender', width=150)
        self.mail_tree.column('subject', width=200)
        self.mail_tree.column('date', width=120)
        self.mail_tree.column('fulldata', width=0, stretch=False)  # 宽度为0，不显示
        # 滚动条
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.mail_tree.yview)
        self.mail_tree.configure(yscrollcommand=scrollbar.set)
        
        self.mail_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        # 邮件详情区域
        detail_frame = ttk.LabelFrame(main_frame, text="邮件详情", padding="5")
        detail_frame.grid(row=2, column=1, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 详情文本框
        self.detail_text = scrolledtext.ScrolledText(detail_frame, width=50, height=30)
        self.detail_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 日志区域
        log_frame = ttk.LabelFrame(main_frame, text="日志", padding="5")
        log_frame.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(10, 0))
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=8, width=100)
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 配置网格权重
        main_frame.columnconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(2, weight=1)
        list_frame.rowconfigure(0, weight=1)
        list_frame.columnconfigure(0, weight=1)
        detail_frame.rowconfigure(0, weight=1)
        detail_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        log_frame.columnconfigure(0, weight=1)
        
        # 绑定事件
        self.mail_tree.bind('<Double-Button-1>', self.on_mail_double_click)
    
    def refresh_account_list(self):
        """刷新账户列表"""
        accounts = self.config.get("accounts", [])
        account_names = [f"{acc['email']} ({acc['server']['name']})" for acc in accounts]
        self.account_combo['values'] = account_names
        
        if account_names:
            self.account_combo.current(0)
            self.on_account_selected()
    
    def on_account_selected(self, event=None):
        """账户选择事件"""
        selected = self.account_var.get()
        if selected:
            for account in self.config.get("accounts", []):
                account_str = f"{account['email']} ({account['server']['name']})"
                if account_str == selected:
                    self.current_account = account
                    self.log(f"已选择账户: {account['email']}")
                    break
    
    def add_account(self):
        """添加账户"""
        from gui_login import LoginDialog
        dialog = LoginDialog(self.root)
        self.root.wait_window(dialog.top)
        
        if dialog.result:
            self.config["accounts"].append(dialog.result)
            save_config(self.config)
            self.refresh_account_list()
            self.log("账户添加成功")
    
    def manage_accounts(self):
        """管理账户"""
        from tkinter import simpledialog
        
        accounts = self.config.get("accounts", [])
        if not accounts:
            messagebox.showinfo("提示", "没有配置的账户")
            return
        
        # 创建管理窗口
        manage_window = tk.Toplevel(self.root)
        manage_window.title("管理账户")
        manage_window.geometry("500x400")
        
        # 账户列表
        listbox = tk.Listbox(manage_window, width=60, height=15)
        listbox.pack(pady=10, padx=10, fill=tk.BOTH, expand=True)
        
        for i, account in enumerate(accounts):
            listbox.insert(tk.END, f"{i+1}. {account['email']} ({account['server']['name']})")
        
        # 按钮框架
        button_frame = ttk.Frame(manage_window)
        button_frame.pack(pady=10)
        
        def delete_account():
            selection = listbox.curselection()
            if selection:
                index = selection[0]
                if messagebox.askyesno("确认", "确定要删除这个账户吗？"):
                    del accounts[index]
                    save_config(self.config)
                    listbox.delete(selection[0])
                    self.refresh_account_list()
        
        ttk.Button(button_frame, text="删除选中账户", command=delete_account).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="关闭", command=manage_window.destroy).pack(side=tk.LEFT, padx=5)
    
    def send_mail(self):
        """发送邮件"""
        if not self.current_account:
            messagebox.showwarning("警告", "请先选择一个账户")
            return
        
        from gui_send import SendMailDialog
        dialog = SendMailDialog(self.root, self.current_account)
        self.root.wait_window(dialog.top)
        
        if dialog.result:
            # 在新线程中发送邮件
            threading.Thread(target=self.send_mail_thread, args=(dialog.result,), daemon=True).start()
    
    def send_mail_thread(self, mail_data):
        """发送邮件线程"""
        try:
            self.log("正在连接到SMTP服务器...")
            
            account = self.current_account
            smtp_config = account["server"]
            
            client = SMTPClient(
                smtp_config["smtp_server"],
                smtp_config["smtp_port"],
                smtp_config["smtp_ssl"]
            )
            
            if client.login(account["email"], account["password"]):
                self.log("登录成功，正在发送邮件...")
                
                success, message = client.send_mail(mail_data)
                if success:
                    self.queue_message("success", "邮件发送成功！")
                else:
                    self.queue_message("error", f"邮件发送失败: {message}")
            else:
                self.queue_message("error", "SMTP登录失败")
            
            client.quit()
            
        except Exception as e:
            self.queue_message("error", f"发送邮件时出错: {str(e)}")
    
    def receive_mail(self):
        """接收邮件"""
        if not self.current_account:
            messagebox.showwarning("警告", "请先选择一个账户")
            return
        
        # 清空邮件列表
        for item in self.mail_tree.get_children():
            self.mail_tree.delete(item)
        
        self.detail_text.delete(1.0, tk.END)
        
        # 在新线程中接收邮件
        threading.Thread(target=self.receive_mail_thread, daemon=True).start()
    
    def receive_mail_thread(self):
        """接收邮件线程"""
        try:
            self.log("正在连接到POP3服务器...")
            
            account = self.current_account
            pop3_config = account["server"]
            
            client = POP3Client(
                pop3_config["pop3_server"],
                pop3_config["pop3_port"],
                pop3_config["pop3_ssl"]
            )
            
            if client.login(account["email"], account["password"]):
                self.log("登录成功，正在获取邮件列表...")
                
                success, stat = client.get_stat()
                if success:
                    self.queue_message("info", f"共有 {stat['count']} 封邮件")
                
                success, mails = client.get_mail_list(limit=10, reverse=True)
                if success and mails:
                    self.queue_message("info", f"成功获取 {len(mails)} 封邮件")
                    
                    # 更新邮件列表
                    for i, mail in enumerate(mails):
                        self.queue_message("mail", (i+1, mail))
                else:
                    self.queue_message("error", "获取邮件失败")
            else:
                self.queue_message("error", "POP3登录失败")
            
            client.quit()
            
        except Exception as e:
            self.queue_message("error", f"接收邮件时出错: {str(e)}")
    
    def view_mail(self):
        """查看选中的邮件"""
        selection = self.mail_tree.selection()
        if not selection:
            messagebox.showwarning("警告", "请先选择一封邮件")
            return
        
        item_id = selection[0]
        
        # 从treeview中获取存储的完整邮件数据
        try:
            # 尝试从tags获取数据
            mail_str = self.mail_tree.item(item_id, 'values')
            full_data_str = self.mail_tree.set(item_id, 'full_data')
            
            if full_data_str and full_data_str != '{}':
                # 这里需要将字符串转换回字典
                # 由于我们存储的是str(mail)，需要解析
                import ast
                try:
                    mail_data = ast.literal_eval(full_data_str)
                except:
                    # 如果解析失败，创建简单数据
                    mail_data = {
                        'from': mail_str[1] if len(mail_str) > 1 else '未知',
                        'subject': mail_str[2] if len(mail_str) > 2 else '无主题',
                        'date': mail_str[3] if len(mail_str) > 3 else '未知',
                        'content': '[无法获取完整内容]'
                    }
            else:
                # 如果没有存储完整数据，使用基本信息
                mail_data = {
                    'from': mail_str[1] if len(mail_str) > 1 else '未知',
                    'subject': mail_str[2] if len(mail_str) > 2 else '无主题',
                    'date': mail_str[3] if len(mail_str) > 3 else '未知',
                    'content': '[请重新接收邮件以查看完整内容]'
                }
            
            # 显示邮件详情
            self.show_mail_detail(mail_data)
            
        except Exception as e:
            self.log(f"查看邮件失败: {str(e)}")
            messagebox.showerror("错误", f"查看邮件失败: {str(e)}")
    
    def on_mail_double_click(self, event):
        """邮件双击事件"""
        self.view_full_mail()
    
    def show_mail_detail(self, mail_data):
        """显示邮件详情"""
        self.detail_text.delete(1.0, tk.END)
        
        # 安全地获取邮件数据
        from_value = mail_data.get('from', '未知发件人')
        subject_value = mail_data.get('subject', '(无主题)')
        date_value = mail_data.get('date', '未知日期')
        content_value = mail_data.get('content', '[无内容]')
        
        # 构建显示内容
        detail = "="*60 + "\n"
        detail += f"发件人: {from_value}\n"
        detail += f"收件人: {self.current_account['email'] if self.current_account else '未知'}\n"
        detail += f"主题: {subject_value}\n"
        detail += f"日期: {date_value}\n"
        detail += "="*60 + "\n\n"
        detail += "邮件内容：\n"
        detail += "="*60 + "\n"
        detail += f"{content_value}\n"
        
        self.detail_text.insert(1.0, detail)
    
    def view_full_mail(self):
        """查看完整邮件"""
        selection = self.mail_tree.selection()
        if not selection:
            messagebox.showwarning("警告", "请先选择一封邮件")
            return
    
        item_id = selection[0]
    
    # 获取存储的完整邮件数据
        try:
        # 从tags获取完整邮件数据
            mail_json = self.mail_tree.set(item_id, 'fulldata')
        
            if not mail_json or mail_json == '':
                messagebox.showinfo("提示", "该邮件没有存储完整内容")
                return
        
            import json
            mail_data = json.loads(mail_json)
        
        # 创建查看邮件窗口
            from gui_view import ViewMailDialog
            ViewMailDialog(self.root, mail_data)
        except Exception as e:
            self.log(f"打开邮件详情失败: {str(e)}")
            messagebox.showerror("错误", f"打开邮件详情失败: {str(e)}")
            
    def log(self, message):
        """添加日志"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_message = f"[{timestamp}] {message}\n"
        
        # 在主线程中更新GUI
        self.root.after(0, self._update_log, log_message)
    
    def _update_log(self, message):
        """更新日志文本框"""
        self.log_text.insert(tk.END, message)
        self.log_text.see(tk.END)
    
    def queue_message(self, msg_type, content):
        """将消息放入队列"""
        self.message_queue.put((msg_type, content))
    
    def check_queue(self):
        """检查消息队列"""
        try:
            while True:
                msg_type, content = self.message_queue.get_nowait()
                
                if msg_type == "success":
                    self.log(f"✓ {content}")
                    messagebox.showinfo("成功", content)
                elif msg_type == "error":
                    self.log(f"✗ {content}")
                    messagebox.showerror("错误", content)
                elif msg_type == "info":
                    self.log(f"ℹ {content}")
                elif msg_type == "mail":
                    # 更新邮件列表
                    index, mail = content
                    try:
        # 获取显示的文本
                        from_text = mail.get('from', '未知')
                        subject_text = mail.get('subject', '无主题')
                        date_text = mail.get('date', '未知')
        
        # 截断显示文本
                        from_display = from_text[:30] if from_text else '未知'
                        subject_display = subject_text[:40] if subject_text else '无主题'
                        date_display = date_text[:16] if date_text else '未知'
        
        # 插入到treeview
                        item_id = self.mail_tree.insert('', tk.END, values=(
                            index,
                            from_display,
                            subject_display,
                            date_display,
                            ''  # full_data 列显示为空
                            ))
        
        # 将完整邮件数据存储为item的tag
                        self.mail_tree.item(item_id, tags=(str(index),))
        # 将完整邮件数据存储在自定义属性中
                        import json
                        mail_json = json.dumps(mail, ensure_ascii=False, default=str)
                        self.mail_tree.set(item_id, 'fulldata', mail_json)
                    except Exception as e:
                        self.log(f"添加邮件到列表失败: {str(e)}")
        except queue.Empty:
            pass
        
        # 每100ms检查一次队列
        self.root.after(100, self.check_queue)
    
    def show_about(self):
        """显示关于信息"""
        about_text = """邮件客户端 v1.0
        
功能特性：
• 支持SMTP发送邮件
• 支持POP3接收邮件
• 支持多种邮箱服务
• 图形化界面操作
• 支持安全邮件（预留）

支持的邮箱：
• 中科院邮箱 (cstnet.cn)
• QQ邮箱 (qq.com)
• 163邮箱 (163.com)
• 新浪邮箱 (sina.com)

作者：陈陟君，Deepseek,Chatgpt"""
        
        messagebox.showinfo("关于", about_text)
    
    def run(self):
        """运行程序"""
        self.root.mainloop()