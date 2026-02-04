#!/usr/bin/env python
# -*- coding: utf-8 -*-

import json
import os

CONFIG_FILE = "mail_config.json"

def load_config():
    """加载配置文件"""
    default_config = {
        "version": "1.0",
        "accounts": [],
        "settings": {
            "default_secure": False,
            "timeout": 30,
            "max_mails": 50
        }
    }
    
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                config = json.load(f)
                
            # 确保配置结构完整
            if "accounts" not in config:
                config["accounts"] = []
            if "settings" not in config:
                config["settings"] = default_config["settings"]
                
            return config
        except:
            pass
    
    return default_config

def save_config(config):
    """保存配置文件"""
    try:
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"保存配置失败: {str(e)}")
        return False