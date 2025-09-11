from django.db import models
from api.models import CustomUser
from my_shop.models import OrderItem

# Create your models here.

class Notification(models.Model):
    user = models.ForeignKey(CustomUser, on_delete= models.CASCADE, null=True, blank=True)
    order = models.ForeignKey(OrderItem, on_delete=models.SET_NULL, null=True, blank=True)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self):
        return self.user.email
