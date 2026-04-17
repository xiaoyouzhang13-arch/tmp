#!/usr/bin/env python
"""删除所有聊天记录"""
import os
import django

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'fullwebproject.settings')
django.setup()

from messages_app.models import Message

def delete_all_messages():
    """删除所有聊天记录"""
    # 获取所有消息
    messages = Message.objects.all()
    count = messages.count()
    print(f"找到 {count} 条消息记录")
    
    # 删除所有消息
    messages.delete()
    print(f"已删除 {count} 条消息记录")
    print("删除完成！")

if __name__ == '__main__':
    delete_all_messages()
