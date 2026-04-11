from django.contrib.auth.models import AbstractUser
from django.db import models
import uuid


class User(AbstractUser):

    telegram_id = models.BigIntegerField(unique=True, null=True, blank=True)
    telegram_code = models.CharField(max_length=15, unique=True, null=True, blank=True)

    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.telegram_code:
            self.telegram_code = str(uuid.uuid4())[:8]
        super().save(*args, **kwargs)

    def __str__(self):
        return self.username

    class Meta:
        verbose_name = "Foydalanuvchi"
        verbose_name_plural = "Foydalanuvchilar"