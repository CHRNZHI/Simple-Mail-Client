#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
安全邮件通信接口
预留用于实现Base64编码表映射协商和一次一变机制
"""

import base64
import random
import string
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

class SecureMailSender:
    """安全邮件发送器（预留接口）"""
    
    def __init__(self):
        self.encoding_table = None
        self.session_key = None
    
    def create_secure_message(self, mail_data):
        """创建安全邮件消息（预留实现）"""
        # 这里预留安全邮件的实现接口
        # 下一个作业需要实现的具体功能：
        # 1. Base64编码表映射协商
        # 2. 一次一变机制
        # 3. 表面是普通MIME，但没有密钥难以解密
        
        print("[安全模式] 创建安全邮件（功能预留）")
        
        # 暂时返回普通邮件
        return self._create_normal_message(mail_data)
    
    def _create_normal_message(self, mail_data):
        """创建普通邮件消息"""
        msg = MIMEMultipart()
        
        msg['From'] = mail_data.get('from_name', mail_data['from'])
        msg['To'] = mail_data['to']
        msg['Subject'] = mail_data['subject']
        msg['X-Secure-Mail'] = 'true'  # 标记为安全邮件
        
        # 添加正文
        text_part = MIMEText(mail_data['content'], 'plain', 'utf-8')
        msg.attach(text_part)
        
        return msg.as_string()
    
    def generate_encoding_table(self):
        """生成自定义Base64编码表（预留）"""
        # 标准Base64字符表
        standard_table = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
        
        # 打乱顺序生成自定义表
        shuffled = list(standard_table)
        random.shuffle(shuffled)
        custom_table = ''.join(shuffled)
        
        return custom_table
    
    def negotiate_encoding(self, peer_table=None):
        """协商编码表（预留）"""
        if peer_table:
            # 与对端协商生成共享编码表
            pass
        else:
            # 生成新的编码表
            self.encoding_table = self.generate_encoding_table()
        
        return self.encoding_table
    
    def encrypt_message(self, message, key):
        """加密消息（预留）"""
        # 这里实现一次一变加密机制
        pass
    
    def decrypt_message(self, encrypted_message, key):
        """解密消息（预留）"""
        pass


class SecureMailReceiver:
    """安全邮件接收器（预留接口）"""
    
    def __init__(self):
        self.encoding_table = None
        self.session_key = None
    
    def parse_secure_message(self, email_message):
        """解析安全邮件（预留）"""
        # 检查是否为安全邮件
        is_secure = email_message.get('X-Secure-Mail') == 'true'
        
        if is_secure:
            print("[安全模式] 检测到安全邮件，需要密钥解密")
            # 预留解密接口
            return self._decrypt_content(email_message)
        else:
            return self._extract_normal_content(email_message)
    
    def _decrypt_content(self, email_message):
        """解密内容（预留）"""
        # 下一个作业实现
        return "【安全邮件内容，需要密钥解密】"
    
    def _extract_normal_content(self, email_message):
        """提取普通内容"""
        if email_message.is_multipart():
            for part in email_message.walk():
                if part.get_content_type() == "text/plain":
                    payload = part.get_payload(decode=True)
                    charset = part.get_content_charset() or 'utf-8'
                    return payload.decode(charset, errors='ignore')
        else:
            payload = email_message.get_payload(decode=True)
            charset = email_message.get_content_charset() or 'utf-8'
            return payload.decode(charset, errors='ignore')
        
        return ""