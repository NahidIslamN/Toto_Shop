from django.urls import path
from .views import *

urlpatterns = [
    path('products/', ProductListCreateAPIView.as_view(), name='create_product'),
    path('products/<int:pk>/', ProductDetailAPIView.as_view()),
    path('product_list/', ProductListView.as_view()),
    path('product/details/<int:pk>/', ProductDetailsViewPublic.as_view()),
    path("product/myorders/", MyOrdersView.as_view())
]
