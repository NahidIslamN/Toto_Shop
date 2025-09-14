from django.urls import path
from .views import *
from .stripe_webhook import stripe_webhook

urlpatterns = [
    path('products/', ProductListCreateAPIView.as_view(), name='create_product'),
    path('products/<int:pk>/', ProductDetailAPIView.as_view()),
    path('product_list/', ProductListView.as_view()),
    path('product/details/<int:pk>/', ProductDetailsViewPublic.as_view()),
    path("product/myorders/", MyOrdersView.as_view()),
    path('product/myorders/details/<int:pk>/', MyOrderDetails.as_view()),
    path('product/myorders/successed/', stripe_webhook)
]
