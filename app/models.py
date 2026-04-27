from django.db import models
from django.contrib.auth.models import AbstractUser
import random

class User(AbstractUser):
    email = models.EmailField(unique=True)
    is_verified = models.BooleanField(default=False)
    auth_code = models.CharField(max_length=6, blank=True, null=True)

    def generate_code(self):
        self.auth_code = str(random.randint(100000, 999999))
        self.save()

class Video(models.Model):
    title = models.CharField(max_length=255, verbose_name="Название")
    description = models.TextField(verbose_name="Описание", blank=True)
    file = models.FileField(upload_to='videos/', verbose_name="Видео файл")
    thumbnail = models.ImageField(upload_to='thumbnails/', verbose_name="Обложка (Превью)")
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='videos')
    views = models.PositiveIntegerField(default=0, verbose_name="Просмотры")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

    class Meta:
        ordering = ['-created_at']

class Comment(models.Model):
    video = models.ForeignKey(Video, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    text = models.TextField(verbose_name="Комментарий")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

class Like(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    video = models.ForeignKey(Video, on_delete=models.CASCADE, related_name='likes')
    
    class Meta:
        # Критически важно: один пользователь — один лайк на видео
        unique_together = ('user', 'video')

class Subscription(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='subscriptions')
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='subscribers')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'author')