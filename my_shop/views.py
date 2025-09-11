from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from .models import Product, OrderItem
from .serializers import *
from .tasks import *
from notifications.models import Notification
from notifications.tasks import sent_notification_to_user_about_order

class ProductListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated, IsAdminUser]

    # GET: List all products
    def get(self, request):
        products = Product.objects.all()
        serializer = ProductSerializer(products, many=True)
        return Response(serializer.data)

    # POST: Create a new product
    def post(self, request):
        serializer = ProductSerializer(data=request.data)
        if serializer.is_valid():
            product = serializer.save()

            # Trigger Celery task in the background for Stripe product creation and image upload
            create_stripe_product_and_upload_image.delay(product.id, product.image.name)
            
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ProductDetailAPIView(APIView):
    permission_classes = [IsAuthenticated, IsAdminUser]

    # GET: Retrieve a single product
    def get(self, request, pk):
        try:
            product = Product.objects.get(pk=pk)
        except Product.DoesNotExist:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        
        serializer = ProductSerializer(product)
        return Response(serializer.data)

    # PUT: Update an existing product
    def put(self, request, pk):
        product = None
        try:
            product = Product.objects.get(pk=pk)
        except Product.DoesNotExist:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)

        serializer = ProductSerializer(product, data=request.data)
        if serializer.is_valid():
            serializer.save()

            # Trigger Celery task in the background for Stripe product update (if necessary)
            update_stripe_product_and_price.delay(product.id, image_path=request.FILES.get(''))

            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    # DELETE: Delete a product
    def delete(self, request, pk):
        try:
            product = Product.objects.get(pk=pk)
        except Product.DoesNotExist:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        
        # delete_stripe_product_and_price.delay(product.id)

        product.delete()

        
        return Response(status=status.HTTP_204_NO_CONTENT)
    

class ProductListView(APIView):
    def get(self, request):
        porducts = Product.objects.filter()
        serilizer = ProductSerializerPublic(porducts, many=True)
        return Response({ "success": True, "message": "Data fetched", "data": serilizer.data })
    


class ProductDetailsViewPublic(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request,pk):
        try:
            porducts = Product.objects.get(id = pk)
            serilizer = ProductSerializerPublic(porducts)
            return Response({ "success": True, "message": "Data fetched", "data": serilizer.data })
        except Product.DoesNotExist:
            return Response({ "success": False, "message": "Try again letter","data":None })


    


class MyOrdersView(APIView):
    permission_classes = [IsAuthenticated]
    def get(self,request):
        orders = OrderItem.objects.filter(customer = request.user)
        serilizer = OrderDataViewOnlySerializer(orders, many=True)
        return Response({ "success": True, "message": "Data fetched", "data": serilizer.data})

    def post(self, request):
        try:
            data = request.data
            customar = request.user
            porducts = Product.objects.get(id = int(data["products"]))
            quantity = int(data['quantity'])
            order = OrderItem.objects.create(
                    customer = customar,
                    products = porducts,
                    quantity = quantity
            )
            order.save()

            # sent_note_to_user_about_his_order
            notification_massage = f"Thank you for your Order! Product Name : {order.products.product_name}. Price :{order.products.price} , pay the price and received your order!"

            auth_header = request.headers.get('Authorization')
            parts = auth_header.split()
            token = parts[1]             
            sent_notification_to_user_about_order.delay(user_id = customar.id, order_id = order.id, note=notification_massage, token = token)

            serilizer = OrderDataViewOnlySerializer(order)

            return Response({ "success": True, "message": "Data fetched", "data": serilizer.data})
        
        except Product.DoesNotExist:
            return Response({ "success": False, "message": "Try again letter","data":None })
    


class MyOrderDetails(APIView):
    permission_classes = [IsAuthenticated]
    def get(self,request,pk):
        try:
            order_details = OrderItem.objects.get(id = pk)
        except OrderItem.DoesNotExist:
            return Response({ "success": False, "message": "Order Not found","data":None })
        
    