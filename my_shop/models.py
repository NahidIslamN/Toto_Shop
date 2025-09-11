from django.db import models
from api.models import CustomUser

# Create your models here.


from django.db import models

class Product(models.Model):
    product_name = models.CharField(max_length=255)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock_quantity = models.IntegerField(default=0)
    image = models.ImageField(upload_to='product_images/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    stripe_price_id = models.CharField(max_length=255, null=True, blank=True)
    stripe_product_id = models.CharField(max_length=255, null=True, blank=True)

    def __str__(self):
        return self.product_name

    

class OrderItem(models.Model):
    DELEVERY_CHOICES = (
        ("DELEVERED","Delevered"),
        ("PENDING","Pending"),
        ("NOTSTARTED","Not STARTED"),
    )
    customer = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    products = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True)
    quantity = models.PositiveIntegerField()
    is_paid = models.BooleanField(default=False)
    delevary_status = models.CharField(max_length=25, choices=DELEVERY_CHOICES, default="NOTSTARTED")
    checkout_url = models.URLField(null=True, blank=True)
        
    def __str__(self):
        return f"Order {self.products.product_name} - {self.customer.username}"

