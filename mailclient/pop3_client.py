#!/usr/bin/env python
# -*- coding: utf-8 -*-

import socket
import ssl
import email
import logging
from email.header import decode_header
import quopri
import re
import html
from email import policy
from email.parser import BytesParser
import base64

class POP3Client:
    def __init__(self, server, port=995, use_ssl=True):
        self.server = server
        self.port = port
        self.use_ssl = use_ssl
        self.socket = None
        self.connected = False
        self.logged_in = False
        
        # 设置日志
        self.logger = logging.getLogger(__name__)
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
            self.logger.setLevel(logging.INFO)
    
    def connect(self):
        """连接到POP3服务器"""
        try:
            self.logger.info(f"连接到 {self.server}:{self.port}...")
            
            # 创建socket连接
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(30)
            
            if self.use_ssl:
                # SSL连接 - 放宽证书验证
                context = ssl.create_default_context()
                context.check_hostname = False
                context.verify_mode = ssl.CERT_NONE
                
                self.socket = context.wrap_socket(
                    sock, 
                    server_hostname=self.server
                )
                self.socket.settimeout(30)
            else:
                # 非SSL连接
                self.socket = sock
                self.socket.settimeout(30)
            
            # 连接服务器
            self.socket.connect((self.server, self.port))
            
            # 读取欢迎信息
            response = self._recv_line()
            
            if response and response.startswith('+OK'):
                self.logger.info(f"连接成功: {response}")
                self.connected = True
                return True
            else:
                self.logger.error(f"连接失败，服务器响应: {response}")
                return False
                
        except socket.timeout as e:
            self.logger.error(f"连接超时: {str(e)}")
            return False
        except Exception as e:
            self.logger.error(f"连接失败: {str(e)}")
            return False
    
    def _recv_line(self):
        """接收一行数据"""
        try:
            data = b""
            while True:
                chunk = self.socket.recv(1)
                if not chunk:
                    break
                data += chunk
                if data.endswith(b'\r\n'):
                    break
            return data.decode('utf-8', errors='ignore').strip()
        except Exception as e:
            self.logger.debug(f"接收行失败: {str(e)}")
            return ""
    
    def _recv_multiline(self):
        """接收多行数据（用于LIST和RETR命令）"""
        lines = []
        try:
            while True:
                line = self._recv_line()
                if line == '.':
                    break
                if line.startswith('..'):
                    line = line[1:]
                if line:
                    lines.append(line)
                if len(lines) % 100 == 0:  # 每100行记录一次
                    self.logger.debug(f"已接收 {len(lines)} 行")
        except Exception as e:
            self.logger.debug(f"接收多行失败: {str(e)}")
        
        return lines
    
    def login(self, username, password):
        """登录POP3服务器"""
        if not self.connected:
            if not self.connect():
                return False
        
        try:
            # 发送用户名
            self._send_command(f"USER {username}")
            response = self._recv_line()
            
            if not response or not response.startswith('+OK'):
                self.logger.error(f"用户名认证失败: {response}")
                return False
            
            # 发送密码
            self._send_command(f"PASS {password}")
            response = self._recv_line()
            
            if not response or not response.startswith('+OK'):
                self.logger.error(f"密码认证失败: {response}")
                return False
            
            self.logger.info("登录成功")
            self.logged_in = True
            return True
            
        except Exception as e:
            self.logger.error(f"登录失败: {str(e)}")
            return False
    
    def get_stat(self):
        """获取邮箱统计信息"""
        if not self.logged_in:
            self.logger.error("请先登录")
            return False, "Not logged in"
        
        try:
            self._send_command("STAT")
            response = self._recv_line()
            
            if response and response.startswith('+OK'):
                parts = response.split()
                if len(parts) >= 3:
                    count = int(parts[1])
                    size = int(parts[2])
                    return True, {"count": count, "size": size}
            
            return False, response if response else "No response"
            
        except Exception as e:
            self.logger.error(f"获取统计失败: {str(e)}")
            return False, str(e)
    
    def get_mail_list(self, limit=10, reverse=True):
        """获取邮件列表
        Args:
            limit: 获取邮件数量限制
            reverse: 是否反转顺序（最新的在前）
        """
        if not self.logged_in:
            self.logger.error("请先登录")
            return False, "Not logged in"
        
        try:
            # 获取邮件列表
            self._send_command("LIST")
            response = self._recv_line()
            
            if not response or not response.startswith('+OK'):
                return False, f"获取列表失败: {response}"
            
            # 读取列表数据
            mail_list_data = self._recv_multiline()
            mail_list = []
            
            for line in mail_list_data:
                parts = line.split()
                if len(parts) >= 2:
                    mail_id = parts[0]
                    mail_size = parts[1]
                    mail_list.append({"id": mail_id, "size": mail_size})
            
            self.logger.info(f"获取到 {len(mail_list)} 封邮件的列表")
            
            # 如果需要反转顺序（最新的在前）
            if reverse:
                mail_list = list(reversed(mail_list))
            
            # 获取邮件内容（限制数量）
            mails = []
            for i, mail_info in enumerate(mail_list[:limit]):
                self.logger.info(f"获取邮件 {i+1}/{min(limit, len(mail_list))}")
                success, mail = self._get_mail(mail_info["id"])
                if success:
                    mails.append(mail)
            
            return True, mails
            
        except Exception as e:
            self.logger.error(f"获取邮件列表失败: {str(e)}")
            return False, str(e)
    
    
    def _get_mail(self, mail_id):
        """获取单封邮件"""
        try:
            
            self._send_command(f"RETR {mail_id}")
            response = self._recv_line()
            
            if not response or not response.startswith('+OK'):
                return False, f"获取邮件失败: {response}"
            
            # 读取邮件数据
            mail_lines = self._recv_multiline()
            
            if mail_lines:
                # 诊断：查看原始数据
                self.logger.info("=== 邮件原始数据诊断 ===")
                self.logger.info(f"行数: {len(mail_lines)}")
                for i, line in enumerate(mail_lines[:10]):  # 只显示前10行
                    self.logger.info(f"行{i}: {repr(line)}")
                
                mail_content = '\r\n'.join(mail_lines)
                try:
                    # 使用email库解析邮件头部
                    msg = email.message_from_string(mail_content)
                    # 获取头部信息
                    from_header = msg.get('From', '')
                    to_header = msg.get('To', '')
                    subject_header = msg.get('Subject', '')
                    date_header = msg.get('Date', '')
                except:
                    from_header = to_header = subject_header = date_header = ''
                mail_info = self._parse_email_from_raw(mail_content)
                mail_info['id'] = mail_id
                if from_header:
                    mail_info['from'] = self._decode_header_base64_first(from_header)
                if to_header:
                    mail_info['to'] = self._decode_header_base64_first(to_header)
                if subject_header:
                    mail_info['subject'] = self._decode_header_base64_first(subject_header)
                if date_header:
                    mail_info['date'] = date_header
                # 添加原始内容到结果中
                mail_info['raw_preview'] = f"原始内容前500字符: {mail_content}"
                self.logger.info(f"原始邮件总字符数: {len(mail_content)}")
                self.logger.info(f"原始邮件行数: {len(mail_lines)}")

                return True, mail_info
            else:
                return False, "No mail data received"
            
        except Exception as e:
            self.logger.error(f"解析邮件失败: {str(e)}")
            return False, str(e)
   
    def _parse_email_from_raw(self, raw_content):
        """直接从原始内容解析邮件 - 正确解析MIME格式"""
        result = {}
        
        try:
            # 解析头部信息
            headers = {}
            lines = raw_content.split('\n')
            
            # 解析邮件头部（遇到第一个空行前）
            for i, line in enumerate(lines):
                line = line.rstrip('\r')
                if line.strip() == '':
                    break
                if ': ' in line:
                    key, value = line.split(': ', 1)
                    headers[key.lower()] = value
            
            # 填充头部信息
            result['from'] = self._decode_header_base64_first(headers.get('from', '未知发件人'))
            result['to'] = self._decode_header_base64_first(headers.get('to', '未知收件人'))
            result['subject'] = self._decode_header_base64_first(headers.get('subject', '(无主题)'))
            result['date'] = headers.get('date', '未知日期')
            
            # 打印所有头部用于调试
            self.logger.debug("=== 邮件头部 ===")
            for key, value in headers.items():
                self.logger.debug(f"{key}: {value}")
            
            # 从Content-Type中提取boundary
            content_type = headers.get('content-type', '')
            boundary = None
            
            if content_type:
                self.logger.debug(f"Content-Type: {content_type}")
                
                # 方法1：使用正则提取
                import re
                
                # 尝试匹配 boundary="MIME_BOUNDARY"
                match = re.search(r'boundary="([^"]+)"', content_type, re.IGNORECASE)
                if match:
                    boundary = match.group(1)
                else:
                    # 尝试匹配 boundary=MIME_BOUNDARY
                    match = re.search(r'boundary=([^";\s]+)', content_type, re.IGNORECASE)
                    if match:
                        boundary = match.group(1)
            
            self.logger.debug(f"提取到的boundary: {boundary}")
            
            # 如果没找到boundary，尝试手动查找
            if not boundary:
                # 在原始内容中查找 --MIME_BOUNDARY 模式
                import re
                boundary_match = re.search(r'--([A-Za-z0-9_]+)\s*\nContent-Type:', raw_content, re.IGNORECASE)
                if boundary_match:
                    boundary = boundary_match.group(1)
                    self.logger.debug(f"手动找到boundary: {boundary}")
            
            # 解析正文
            parsed_body = None
            
            if boundary:
                # 简化查找逻辑
                start_marker = f'--{boundary}'
                end_marker = f'--{boundary}--'
                
                self.logger.debug(f"开始标记: '{start_marker}'")
                self.logger.debug(f"结束标记: '{end_marker}'")
                
                # 查找开始位置
                start_pos = raw_content.find(start_marker)
                self.logger.debug(f"开始位置: {start_pos}")
                
                if start_pos >= 0:
                    # 移动到开始标记之后
                    content_after_start = raw_content[start_pos + len(start_marker):]
                    
                    # 查找结束位置
                    end_pos = content_after_start.find(end_marker)
                    self.logger.debug(f"结束位置: {end_pos}")
                    
                    if end_pos >= 0:
                        # 提取boundary之间的内容
                        mime_content = content_after_start[:end_pos].strip()
                        self.logger.debug(f"boundary间内容长度: {len(mime_content)}")
                        self.logger.debug(f"boundary间内容前200字符:\n{mime_content}")
                        
                        # 现在mime_content应该包含：
                        # Content-Type: text/plain; charset="utf-8"
                        # Content-Transfer-Encoding: base64
                        # 5bCd6K+V56m65LiA6KGM5p+l55yL5piv5ZCm5Y+v5Lul5q2j56Gu6Kej5p6Q
                        
                        # 按行分割
                        mime_lines = mime_content.split('\n')
                        
                        # 查找base64内容
                        base64_content_lines = []
                        in_base64_section = False

                        for line in mime_lines:
                            line = line.strip()
    
    # 跳过头部行
                            if line.startswith('Content-Type:') or line.startswith('Content-Transfer-Encoding:'):
                                continue
    
    # 如果是base64行
                            if line and re.match(r'^[A-Za-z0-9+/=]+$', line):
                                base64_content_lines.append(line)
                                in_base64_section = True
                            elif in_base64_section and line == '':
        # 遇到空行，base64部分结束
                                break
                            elif in_base64_section:
        # base64部分中的空行或其他内容
                                pass

# 合并所有base64行
                        base64_content = ''.join(base64_content_lines)
                        
                        if base64_content:
                            self.logger.debug(f"找到base64内容，长度: {len(base64_content)}")
                            
                            try:
                                try:
                                    decoded_bytes = base64.b64decode(base64_content)
                                    decoded_text = decoded_bytes.decode('utf-8', errors='replace')
                                    parsed_body = decoded_text
                                except:
            # 方法2：如果失败，清理后再试
            # 移除所有空白字符（包括换行、空格等）
                                    import re
                                    b64_clean = re.sub(r'\s+', '', base64_content)
                                    decoded_bytes = base64.b64decode(b64_clean)
                                    decoded_text = decoded_bytes.decode('utf-8', errors='replace')
                                    parsed_body = decoded_text
            
                                self.logger.debug(f"成功解码base64，内容长度: {len(decoded_text)}")
                                self.logger.debug(f"解码后前100字符: {decoded_text[:100]}")
                            except Exception as e:
                                parsed_body = f"Base64解码失败: {str(e)}\nbase64内容: {base64_content[:100]}"
                        else:
                            # 没找到base64，返回原始内容
                            parsed_body = f"未找到base64内容\nMIME内容:\n{mime_content}"
                    else:
                        parsed_body = f"未找到结束标记 {end_marker}"
                else:
                    parsed_body = f"未找到开始标记 {start_marker}"
            
            # 如果还没找到，尝试直接查找base64
            if not parsed_body:
                self.logger.debug("尝试直接查找base64内容")
                
                # 查找类似 =?UTF-8?B? 的编码内容
                import re
                
                # 查找base64编码块
                b64_pattern = r'[A-Za-z0-9+/=]{30,}'
                matches = re.findall(b64_pattern, raw_content)
                
                if matches:
                    for b64_str in matches:
                        try:
                            decoded_bytes = base64.b64decode(b64_str)
                            decoded_text = decoded_bytes.decode('utf-8', errors='ignore')
                            if len(decoded_text) > 5:  # 确保是有效文本
                                parsed_body = decoded_text
                                self.logger.debug(f"直接解码成功: {decoded_text[:100]}")
                                break
                        except:
                            continue
            
            # 设置最终内容
            # if parsed_body:
            #     result['content'] = parsed_body
            
            # else:
            #     # 返回原始内容便于调试
            #     result['content'] = f"[无法解析正文]\n\n原始内容后500字符:\n{raw_content[-500:]}"
            
            if parsed_body and parsed_body.strip():
                result['content'] = parsed_body.strip()
            else:
                # 如果解析失败，尝试直接提取文本内容
                # 查找第一个空行后的所有内容
                lines = raw_content.split('\n')
                for i, line in enumerate(lines):
                    if line.strip() == '':
                        body_lines = lines[i+1:]
                        # 过滤掉MIME边界和其他技术信息
                        clean_lines = []
                        for bline in body_lines:
                            if not bline.startswith('--') and 'boundary' not in bline.lower():
                                clean_lines.append(bline)
                        result['content'] = '\n'.join(clean_lines).strip()
                        break
                if 'content' not in result or not result['content']:
                    # 返回原始内容便于调试
                    result['content'] = f"[无法解析正文]\n\n原始内容后500字符:\n{raw_content[-500:]}"
            
        except Exception as e:
            self.logger.error(f"解析原始邮件失败: {str(e)}")
            import traceback
            error_trace = traceback.format_exc()
            result = {
                'from': "解析失败",
                'to': "解析失败", 
                'subject': "解析失败",
                'date': "解析失败",
                'content': f"解析失败: {str(e)}\n\n错误追踪:\n{error_trace}\n\n原始内容前1000字符:\n{raw_content[:1000]}"
            }
        
        return result
    def _extract_raw_content_only(self, msg):
        """仅提取原始内容，不做任何解析"""
        raw_data = []
        
        try:
            # 1. 首先显示邮件的基本信息
            raw_data.append("=== 邮件原始内容分析 ===")
            
            # 2. 显示Content-Type
            content_type = msg.get_content_type()
            raw_data.append(f"Content-Type: {content_type}")
            
            # 3. 显示邮件是否是多部分
            raw_data.append(f"is_multipart: {msg.is_multipart()}")
            
            # 4. 获取并显示原始payload
            try:
                payload = msg.get_payload()
                raw_data.append(f"\n=== 原始payload信息 ===")
                raw_data.append(f"payload类型: {type(payload)}")
                
                if isinstance(payload, str):
                    raw_data.append(f"字符串长度: {len(payload)}")
                    raw_data.append(f"前500字符预览:\n{payload}")
                    
                    # 显示编码特征
                    if '=?UTF-8?B?' in payload:
                        raw_data.append("发现Base64编码: =?UTF-8?B?...?=")
                    if '=?UTF-8?Q?' in payload:
                        raw_data.append("发现Quoted-Printable编码: =?UTF-8?Q?...?=")
                    if 'quoted-printable' in payload.lower():
                        raw_data.append("发现quoted-printable编码标识")
                    if 'base64' in payload.lower():
                        raw_data.append("发现base64编码标识")
                    
                elif isinstance(payload, list):
                    raw_data.append(f"列表长度: {len(payload)}")
                    for i, item in enumerate(payload[:5]):  # 只显示前5个
                        raw_data.append(f"\n--- 项目 {i} ---")
                        raw_data.append(f"类型: {type(item)}")
                        if isinstance(item, str):
                            raw_data.append(f"字符串长度: {len(item)}")
                            raw_data.append(f"前200字符预览:\n{item}")
                        elif hasattr(item, 'get_content_type'):
                            raw_data.append(f"Content-Type: {item.get_content_type()}")
                            try:
                                item_payload = item.get_payload()
                                if isinstance(item_payload, str):
                                    raw_data.append(f"子内容前200字符:\n{item_payload}")
                            except:
                                pass
                elif payload is None:
                    raw_data.append("payload为None")
                else:
                    raw_data.append(f"payload内容: {str(payload)}")
            except Exception as e:
                raw_data.append(f"获取payload失败: {str(e)}")
            
            # 5. 尝试获取解码后的payload
            try:
                raw_data.append("\n=== 解码后payload尝试 ===")
                decoded_payload = msg.get_payload(decode=True)
                if decoded_payload:
                    raw_data.append(f"解码后字节长度: {len(decoded_payload)}")
                    raw_data.append(f"前500字节预览(十六进制):")
                    
                    # 显示十六进制
                    hex_str = decoded_payload[:100].hex()
                    for i in range(0, len(hex_str), 32):
                        raw_data.append(hex_str[i:i+32])
                    
                    # 尝试UTF-8解码
                    try:
                        utf8_text = decoded_payload.decode('utf-8', errors='ignore')
                        raw_data.append(f"\nUTF-8解码前500字符:")
                        raw_data.append(utf8_text)
                    except:
                        raw_data.append("UTF-8解码失败")
                    
                    # 尝试GBK解码
                    try:
                        gbk_text = decoded_payload.decode('gbk', errors='ignore')
                        raw_data.append(f"\nGBK解码前500字符:")
                        raw_data.append(gbk_text)
                    except:
                        raw_data.append("GBK解码失败")
                else:
                    raw_data.append("解码后payload为空")
            except Exception as e:
                raw_data.append(f"解码payload失败: {str(e)}")
            
            # 6. 如果是多部分邮件，显示各部分信息
            if msg.is_multipart():
                raw_data.append("\n=== 多部分邮件详情 ===")
                parts = list(msg.walk())
                raw_data.append(f"总部分数: {len(parts)}")
                
                for i, part in enumerate(parts):
                    raw_data.append(f"\n--- 部分 {i} ---")
                    raw_data.append(f"Content-Type: {part.get_content_type()}")
                    raw_data.append(f"Content-Transfer-Encoding: {part.get('Content-Transfer-Encoding', '未指定')}")
                    raw_data.append(f"Content-Disposition: {part.get('Content-Disposition', '未指定')}")
                    
                    # 获取part的原始payload
                    try:
                        part_payload = part.get_payload()
                        if isinstance(part_payload, str):
                            raw_data.append(f"payload类型: str, 长度: {len(part_payload)}")
                            raw_data.append(f"前200字符预览:\n{part_payload}")
                        elif isinstance(part_payload, list):
                            raw_data.append(f"payload类型: list, 长度: {len(part_payload)}")
                    except Exception as e:
                        raw_data.append(f"获取part payload失败: {str(e)}")
            
            # 7. 显示完整的邮件头
            raw_data.append("\n=== 完整邮件头 ===")
            for key, value in msg.items():
                raw_data.append(f"{key}: {value}")
            
        except Exception as e:
            raw_data.append(f"\n分析过程中出错: {str(e)}")
        
        return "\n".join(raw_data)
    def _decode_header_base64_first(self, header):
        """优先处理base64解码的邮件头解析"""
        if not header:
            return ''
        
        # 1. 首先尝试直接base64解码
        try:
            # 提取base64部分
            if '=?UTF-8?B?' in header.upper():
                # 找到所有base64编码的部分
                import re
                b64_pattern = r'=\?UTF-8\?B\?([A-Za-z0-9+/=]+)\?='
                matches = re.findall(b64_pattern, header, re.IGNORECASE)
                
                decoded = header
                for b64_str in matches:
                    try:
                        decoded_bytes = base64.b64decode(b64_str)
                        decoded_text = decoded_bytes.decode('utf-8', errors='ignore')
                        # 替换编码部分
                        search_pattern = f'=?UTF-8?B?{b64_str}?='
                        decoded = decoded.replace(search_pattern, decoded_text)
                    except:
                        pass
                
                if decoded != header:
                    return decoded
        except:
            pass
        
        # 2. 使用标准解码方法
        try:
            decoded_parts = decode_header(header)
            result = []
            
            for part, encoding in decoded_parts:
                if isinstance(part, bytes):
                    try:
                        if encoding:
                            result.append(part.decode(encoding, errors='ignore'))
                        else:
                            # 尝试常见编码
                            for enc in ['utf-8', 'gbk', 'gb2312', 'big5']:
                                try:
                                    result.append(part.decode(enc, errors='ignore'))
                                    break
                                except:
                                    continue
                    except:
                        result.append(str(part, errors='ignore'))
                else:
                    result.append(str(part))
            
            decoded_text = ''.join(result)
            return decoded_text.strip()
        except:
            pass
        
        # 3. 返回原始头部
        return str(header)
    
    def _extract_content_reliable_new(self, msg):
        """可靠的内容提取方法 - 无论如何都要有输出"""
        content_parts = []
        
        try:
            # 方法1: 尝试直接获取文本内容
            if msg.is_multipart():
                # 遍历所有部分
                for part in msg.walk():
                    # 跳过附件
                    content_disposition = str(part.get("Content-Disposition", ""))
                    if 'attachment' in content_disposition.lower():
                        continue
                    
                    content_type = part.get_content_type()
                    
                    # 尝试解码payload
                    try:
                        payload = part.get_payload(decode=True)
                        if payload:
                            charset = part.get_content_charset() or 'utf-8'
                            try:
                                decoded = payload.decode(charset, errors='ignore')
                                if content_type == 'text/plain':
                                    content_parts.append(f"[纯文本]: {decoded}")
                                elif content_type == 'text/html':
                                    text_content = self._html_to_text(decoded)
                                    content_parts.append(f"[HTML转文本]: {text_content}")
                                else:
                                    content_parts.append(f"[{content_type}]: {str(payload)}")
                            except:
                                content_parts.append(f"[{content_type} - 解码失败]: {str(payload)}")
                    except:
                        # 尝试直接获取payload
                        try:
                            raw_payload = part.get_payload()
                            if isinstance(raw_payload, str):
                                content_parts.append(f"[原始字符串]: {raw_payload}")
                        except:
                            pass
            else:
                # 单部分邮件
                content_type = msg.get_content_type()
                try:
                    payload = msg.get_payload(decode=True)
                    if payload:
                        charset = msg.get_content_charset() or 'utf-8'
                        decoded = payload.decode(charset, errors='ignore')
                        if content_type == 'text/plain':
                            content_parts.append(f"[纯文本]: {decoded}")
                        elif content_type == 'text/html':
                            text_content = self._html_to_text(decoded)
                            content_parts.append(f"[HTML转文本]: {text_content}")
                        else:
                            content_parts.append(f"[{content_type}]: {decoded}")
                except:
                    try:
                        raw_payload = msg.get_payload()
                        if isinstance(raw_payload, str):
                            content_parts.append(f"[原始字符串]: {raw_payload}")
                    except:
                        pass
            
            # 方法2: 如果还没有内容，尝试简单方法
            if not content_parts:
                try:
                    # 尝试遍历get_payload()
                    payload = msg.get_payload()
                    if isinstance(payload, str):
                        content_parts.append(f"[直接payload字符串]: {payload}")
                    elif isinstance(payload, list):
                        for i, item in enumerate(payload[:3]):
                            if isinstance(item, str):
                                content_parts.append(f"[payload项目{i}]: {item}")
                            else:
                                content_parts.append(f"[payload项目{i}类型]: {type(item)}")
                except:
                    pass
            
            # 方法3: 最终备选方案
            if not content_parts:
                # 收集邮件头信息
                headers_info = []
                for header in ['From', 'To', 'Subject', 'Date', 'Content-Type']:
                    value = msg.get(header, '')
                    if value:
                        headers_info.append(f"{header}: {value}")
                
                if headers_info:
                    content_parts.append("[邮件头信息]:\n" + "\n".join(headers_info))
                else:
                    content_parts.append("[无可用内容]")
            
            # 组合所有内容
            result = "\n---\n".join(content_parts)
            
            # 如果内容过长，截断
            
            
            return result
            
        except Exception as e:
            error_msg = f"[内容提取失败]: {str(e)}"
            # 无论如何都返回一些信息
            try:
                headers_info = []
                for header in ['From', 'To', 'Subject', 'Date', 'Content-Type']:
                    value = msg.get(header, '')
                    if value:
                        headers_info.append(f"{header}: {value}")
                
                if headers_info:
                    error_msg += "\n[邮件头信息]:\n" + "\n".join(headers_info)
            except:
                pass
            
            return error_msg
    
    def _extract_info_from_raw(self, mail_info, raw_content):
        """从原始邮件内容中提取信息"""
        lines = raw_content.split('\r\n')
        
        # 查找From行
        for line in lines:
            if line.lower().startswith('from:'):
                mail_info['from'] = self._decode_header_base64_first(line[5:].strip())
                break
        
        # 查找Subject行
        for line in lines:
            if line.lower().startswith('subject:'):
                mail_info['subject'] = self._decode_header_base64_first(line[8:].strip())
                break
        
        # 查找Date行
        for line in lines:
            if line.lower().startswith('date:'):
                mail_info['date'] = line[5:].strip()
                break
    
    
    
    def _decode_header(self, header):
        """解码邮件头 - 向后兼容"""
        return self._decode_header_base64_first(header)
    
    def _send_command(self, command):
        """发送命令"""
        if not command.endswith('\r\n'):
            command += '\r\n'
        
        self.logger.debug(f"发送命令: {command.strip()}")
        try:
            self.socket.send(command.encode('utf-8'))
            return True
        except Exception as e:
            self.logger.error(f"发送命令失败: {str(e)}")
            return False
    
    def quit(self):
        """退出连接"""
        if self.logged_in:
            try:
                self._send_command("QUIT")
                self._recv_line()
            except:
                pass
        
        if self.connected:
            try:
                self.socket.close()
            except:
                pass
            
            self.connected = False
            self.logged_in = False
            self.logger.info("连接已关闭")
    