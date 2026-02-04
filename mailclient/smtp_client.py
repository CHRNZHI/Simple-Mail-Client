#!/usr/bin/env python
# -*- coding: utf-8 -*-
from email.utils import formataddr
import socket
import ssl
import base64
import logging
import email.utils
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import Header
import quopri

class SMTPClient:
    def __init__(self, server, port=465, use_ssl=True):
        self.server = server
        self.port = port
        self.use_ssl = use_ssl
        self.socket = None
        self.connected = False
        self.logged_in = False
        self.ehlo_sent = False
        
        # 设置日志
        self.logger = logging.getLogger(__name__)
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
            self.logger.setLevel(logging.INFO)
    
    def connect(self):
        """连接到SMTP服务器"""
        try:
            self.logger.info(f"连接到 {self.server}:{self.port}...")
            
            # 创建socket连接
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(30)  # 设置超时
            
            if self.use_ssl:
                # SSL连接
                context = ssl.create_default_context()
                self.socket = context.wrap_socket(sock, server_hostname=self.server)
                self.socket.connect((self.server, self.port))
                
                # 读取欢迎信息
                response = self._receive()
                self.logger.info(f"服务器响应: {response}")
                
                if not response.startswith('220'):
                    raise Exception(f"连接失败: {response}")
                
                # SSL连接后需要发送EHLO
                success = self._send_ehlo()
                if not success:
                    raise Exception("EHLO失败")
                
            else:
                # 非SSL连接
                self.socket = sock
                self.socket.connect((self.server, self.port))
                
                # 读取欢迎信息
                response = self._receive()
                self.logger.info(f"服务器响应: {response}")
                
                if not response.startswith('220'):
                    raise Exception(f"连接失败: {response}")
                
                # 发送EHLO
                success = self._send_ehlo()
                if not success:
                    raise Exception("EHLO失败")
            
            self.connected = True
            return True
            
        except Exception as e:
            self.logger.error(f"连接失败: {str(e)}")
            return False
    
    def _send_ehlo(self):
        """发送EHLO命令"""
        try:
            hostname = socket.gethostname()
            if not hostname or hostname == 'localhost':
                hostname = 'localhost.localdomain'
            
            self._send(f"EHLO {hostname}")
            response = self._receive()
            
            if response.startswith('250'):
                self.logger.info(f"EHLO成功")
                self.ehlo_sent = True
                return True
            else:
                # 尝试HELO
                self.logger.warning(f"EHLO失败，尝试HELO: {response}")
                self._send(f"HELO {hostname}")
                response = self._receive()
                
                if response.startswith('250'):
                    self.logger.info("HELO成功")
                    self.ehlo_sent = True
                    return True
                else:
                    self.logger.error(f"HELO失败: {response}")
                    return False
                    
        except Exception as e:
            self.logger.error(f"发送EHLO/HELO失败: {str(e)}")
            return False
    
    def login(self, username, password):
        """登录SMTP服务器"""
        if not self.connected:
            if not self.connect():
                return False
        
        if not self.ehlo_sent:
            if not self._send_ehlo():
                return False
        
        try:
            # 发送AUTH LOGIN
            self._send("AUTH LOGIN")
            response = self._receive()
            
            if not response.startswith('334'):
                # 尝试其他认证方式
                self.logger.warning(f"AUTH LOGIN失败: {response}")
                return self._try_alternative_auth(username, password)
            
            # 发送用户名
            username_b64 = base64.b64encode(username.encode()).decode()
            self._send(username_b64)
            response = self._receive()
            
            if not response.startswith('334'):
                self.logger.error(f"用户名认证失败: {response}")
                return False
            
            # 发送密码
            password_b64 = base64.b64encode(password.encode()).decode()
            self._send(password_b64)
            response = self._receive()
            
            if not response.startswith('235'):
                self.logger.error(f"密码认证失败: {response}")
                return False
            
            self.logger.info("登录成功")
            self.logged_in = True
            return True
            
        except Exception as e:
            self.logger.error(f"登录失败: {str(e)}")
            return False
    
    def _try_alternative_auth(self, username, password):
        """尝试其他认证方式"""
        try:
            # 尝试PLAIN认证
            self.logger.info("尝试PLAIN认证...")
            
            # 构建PLAIN认证字符串
            auth_string = f"\0{username}\0{password}"
            auth_b64 = base64.b64encode(auth_string.encode()).decode()
            
            self._send(f"AUTH PLAIN {auth_b64}")
            response = self._receive()
            
            if response.startswith('235'):
                self.logger.info("PLAIN认证成功")
                self.logged_in = True
                return True
            
            self.logger.error(f"所有认证方式都失败: {response}")
            return False
            
        except Exception as e:
            self.logger.error(f"尝试其他认证方式失败: {str(e)}")
            return False
    
    def send_mail(self, mail_data):
        """发送邮件"""
        if not self.logged_in:
            self.logger.error("请先登录")
            return False, "Not logged in"
        
        try:
            # 设置发件人
            from_addr = mail_data['from']
            self._send(f"MAIL FROM: <{from_addr}>")
            response = self._receive()
            
            if not response.startswith('250'):
                return False, f"设置发件人失败: {response}"
            
            # 设置收件人
            to_addr = mail_data['to']
            self._send(f"RCPT TO: <{to_addr}>")
            response = self._receive()
            
            if not response.startswith('250'):
                return False, f"设置收件人失败: {response}"
            
            # 开始数据传输
            self._send("DATA")
            response = self._receive()
            
            if not response.startswith('354'):
                return False, f"开始数据传输失败: {response}"
            
            # 创建邮件
            if mail_data.get('use_secure', False):
                # 使用安全发送（预留接口）
                message = self._create_secure_message(mail_data)
            else:
                # 普通邮件
                message = self._create_message(mail_data)
            
            # 发送邮件数据
            self.logger.debug("发送邮件数据...")
            self._send(message)
            
            # 结束数据传输
            self._send(".")
            response = self._receive()
            
            if not response.startswith('250'):
                return False, f"发送邮件失败: {response}"
            
            self.logger.info("邮件发送成功")
            return True, "Mail sent successfully"
            
        except Exception as e:
            self.logger.error(f"发送邮件失败: {str(e)}")
            return False, str(e)
    
    def _create_secure_message(self, mail_data):
        """创建安全邮件消息（预留接口）"""
        # 这里暂时返回普通邮件，安全功能待实现
        self.logger.info("[安全模式] 创建邮件（安全功能待实现）")
        return self._create_message(mail_data)
    
    def _create_message(self, mail_data):
        """创建符合RFC5322、RFC822、RFC2047标准的邮件消息"""
        # 提取邮件数据
        from email.header import Header
        from email.utils import formataddr
        msg = MIMEMultipart()
        from_name = Header(mail_data.get('from_name', mail_data['from'].split('@')[0]), 'utf-8').encode()
        msg['From'] = formataddr((from_name, mail_data['from']))
    
    # 设置To头部
        to_name = Header(mail_data.get('to_name', mail_data['to'].split('@')[0]), 'utf-8').encode()
        msg['To'] = formataddr((to_name, mail_data['to']))
        msg = MIMEMultipart()
        from_email = mail_data['from']
        from_name = mail_data.get('from_name', from_email.split('@')[0])
        
        to_email = mail_data['to']
        to_name = mail_data.get('to_name', to_email.split('@')[0])
        subject = mail_data['subject']
        content = mail_data['content']
        
        # 构建符合RFC标准的邮件头部
        headers = []
        
        # 1. From头部 (RFC5322, RFC2047)
        from_header = self._format_address(from_name, from_email)
        headers.append(f"From: {from_header}")
        
        # 2. To头部
        to_header = self._format_address(to_name, to_email)
        headers.append(f"To: {to_header}")
        
        # 3. Subject头部 (RFC2047)
        subject_header = self._encode_header(subject)
        headers.append(f"Subject: {subject_header}")
        
        # 4. Date头部 (RFC822)
        headers.append(f"Date: {email.utils.formatdate(localtime=True)}")
        
        # 5. Message-ID
        message_id = email.utils.make_msgid(domain=from_email.split('@')[-1])
        headers.append(f"Message-ID: {message_id}")
        
        # 6. MIME-Version
        headers.append("MIME-Version: 1.0")
        
        # 7. Content-Type
        headers.append("Content-Type: multipart/mixed; boundary=\"MIME_BOUNDARY\"")
        
        # 构建邮件正文
        message = []
        
        # 添加头部
        message.extend(headers)
        message.append("")  # 空行分隔头部和正文
        
        # 添加MIME边界
        message.append("--MIME_BOUNDARY")
        message.append("Content-Type: text/plain; charset=\"utf-8\"")
        message.append("Content-Transfer-Encoding: base64")
        message.append("")
        
        # 对正文进行base64编码
        content_encoded = base64.b64encode(content.encode('utf-8')).decode('ascii')
        # 每76字符换行（符合RFC标准）
        for i in range(0, len(content_encoded), 76):
            message.append(content_encoded[i:i+76])
        
        # 结束MIME部分
        message.append("--MIME_BOUNDARY--")
        message.append("")  # 最后以空行结束
        
        # 转换为完整消息
        full_message = "\r\n".join(message)
        
        # 记录消息头部用于调试
        self.logger.debug(f"邮件头部:\n" + "\n".join(headers))
        
        return full_message
    
    def _format_address(self, name, email_addr):
        """格式化邮件地址，符合RFC5322和RFC2047标准"""
        # 检查名称是否只包含ASCII字符
        try:
            name.encode('ascii')
            # 纯ASCII，直接使用
            return f"{name} <{email_addr}>"
        except UnicodeEncodeError:
            # 包含非ASCII字符，需要编码 (RFC2047)
            encoded_name = self._encode_header(name)
            return f"{encoded_name} <{email_addr}>"
    
    def _encode_header(self, text):
        """编码邮件头部文本，符合RFC2047标准"""
        if not text:
            return ""
        
        # 检查是否只包含ASCII字符
        try:
            text.encode('ascii')
            return text
        except UnicodeEncodeError:
            # 包含非ASCII字符，使用Base64编码 (RFC2047)
            # 格式: =?charset?encoding?encoded-text?=
            encoded_bytes = text.encode('utf-8')
            encoded_text = base64.b64encode(encoded_bytes).decode('ascii')
            return f"=?UTF-8?B?{encoded_text}?="
    
    def _create_simple_message(self, mail_data):
        """创建简单邮件消息（备用方法）"""
        # 这个方法使用更简单的格式，避免复杂的MIME处理
        from_email = mail_data['from']
        from_name = mail_data.get('from_name', from_email.split('@')[0])
        to_email = mail_data['to']
        subject = mail_data['subject']
        content = mail_data['content']
        
        # 构建简单邮件
        message_lines = []
        
        # From头部 - 使用最简单的格式
        if from_name and from_name != from_email:
            # 尝试纯ASCII名称
            try:
                from_name.encode('ascii')
                message_lines.append(f"From: {from_name} <{from_email}>")
            except:
                # 使用邮箱地址作为From
                message_lines.append(f"From: {from_email}")
        else:
            message_lines.append(f"From: {from_email}")
        
        # To头部
        message_lines.append(f"To: {to_email}")
        
        # Subject头部
        try:
            subject.encode('ascii')
            message_lines.append(f"Subject: {subject}")
        except:
            # 简单处理非ASCII主题
            message_lines.append(f"Subject: {subject.encode('ascii', 'ignore').decode('ascii')}")
        
        # Date
        message_lines.append(f"Date: {email.utils.formatdate(localtime=True)}")
        
        # 空行分隔头部和正文
        message_lines.append("")
        
        # 正文
        message_lines.append(content)
        
        return "\r\n".join(message_lines)
    
    def quit(self):
        """退出连接"""
        if self.connected:
            try:
                self._send("QUIT")
                response = self._receive()
                self.logger.info(f"退出响应: {response}")
            except Exception as e:
                self.logger.warning(f"退出时出错: {str(e)}")
            
            try:
                self.socket.close()
            except:
                pass
            
            self.connected = False
            self.logged_in = False
            self.ehlo_sent = False
            self.logger.info("连接已关闭")
    
    def _send(self, data):
        """发送数据"""
        if not data.endswith('\r\n'):
            data += '\r\n'
        
        # 记录发送的数据（隐藏敏感信息）
        log_data = data.strip()
        if 'AUTH LOGIN' in log_data or 'AUTH PLAIN' in log_data:
            # 隐藏认证信息
            lines = log_data.split('\r\n')
            filtered_lines = []
            for line in lines:
                if line.startswith('AUTH'):
                    filtered_lines.append(line)
                elif len(line) > 20 and ' ' not in line:
                    # 可能是Base64编码的凭据
                    filtered_lines.append('***[hidden]***')
                else:
                    filtered_lines.append(line)
            log_data = '\r\n'.join(filtered_lines)
        
        self.logger.debug(f"发送: {log_data}")
        try:
            self.socket.send(data.encode('utf-8'))
            return True
        except Exception as e:
            self.logger.error(f"发送失败: {str(e)}")
            return False
    
    def _receive(self):
        """接收数据"""
        try:
            response = ""
            self.socket.settimeout(30)  # 设置接收超时
            
            while True:
                chunk = self.socket.recv(1024).decode('utf-8', errors='ignore')
                if not chunk:
                    break
                response += chunk
                if response.endswith('\r\n'):
                    break
                # 检查多行响应
                if len(response) > 4 and response[-3:] == '\r\n' and response[-4] not in ['-', ' ']:
                    # 以数字开头且不以'-'结尾，表示单行响应完成
                    lines = response.split('\r\n')
                    if len(lines) >= 2 and lines[-2][:3].isdigit() and lines[-2][3] == ' ':
                        break
            
            # 记录响应（隐藏敏感信息）
            log_response = response.strip()
            if '334' in log_response and 'VXNlcm5hbWU6' in log_response:
                log_response = "334 VXNlcm5hbWU6 (username challenge)"
            elif '334' in log_response and 'UGFzc3dvcmQ6' in log_response:
                log_response = "334 UGFzc3dvcmQ6 (password challenge)"
            
            self.logger.debug(f"收到: {log_response}")
            return response.strip()
            
        except socket.timeout:
            self.logger.warning("接收超时")
            return ""
        except Exception as e:
            self.logger.error(f"接收失败: {str(e)}")
            return ""