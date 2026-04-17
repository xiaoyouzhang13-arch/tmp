from django.db import models
from django.contrib.auth import get_user_model
import secrets
import string

User = get_user_model()


class APIKey(models.Model):
    """API密钥模型"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='api_keys')
    key = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=100, help_text='密钥名称')
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True, help_text='过期时间，为空表示永不过期')
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return f"{self.name} ({self.user.username})"
    
    @classmethod
    def generate_key(cls):
        """生成随机API密钥"""
        alphabet = string.ascii_letters + string.digits
        return ''.join(secrets.choice(alphabet) for _ in range(40))
    
    def save(self, *args, **kwargs):
        """保存时自动生成密钥"""
        if not self.key:
            self.key = self.generate_key()
        super().save(*args, **kwargs)