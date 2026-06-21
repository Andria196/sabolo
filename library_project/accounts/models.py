from django.contrib.auth.models import User
from django.db import models


class Member(models.Model):
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="member")
    phone_number = models.CharField(max_length=20, blank=True)
    address = models.CharField(max_length=255, blank=True)
    membership_date = models.DateField(auto_now_add=True)
    is_active_member = models.BooleanField(default=True)

    class Meta:
        ordering = ["-membership_date"]

    def __str__(self):
        return f"{self.user.username} ({'active' if self.is_active_member else 'inactive'})"
