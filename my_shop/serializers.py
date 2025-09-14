from rest_framework.serializers import ModelSerializer
from rest_framework import serializers
from .models import Product, OrderItem


class ProductSerializer(ModelSerializer):
    class Meta:
        model = Product
        fields = "__all__"



class ProductSerializerPublic(ModelSerializer):
    class Meta:
        model = Product
        exclude = ["stripe_price_id","stripe_product_id","updated_at"]




class OrderCreateAndUpdateSerializer(ModelSerializer):
    class Meta:
        model = OrderItem
        exclude = ['delevary_status', 'is_paid', ]


class OrderDataViewOnlySerializer(ModelSerializer):
    class Meta:
        model = OrderItem
        fields = "__all__"
        depth = 1


class OrderCreateSerializer(serializers.Serializer):
    products = serializers.IntegerField()
    quantity = serializers.IntegerField()

