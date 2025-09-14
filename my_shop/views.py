from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from .models import Product, OrderItem
from .serializers import *
from .tasks import *
from notifications.tasks import sent_notification_to_user_about_order
import stripe
stripe.api_key = 'sk_test_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'
import os



class ProductListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated, IsAdminUser]

    # GET: List all products
    def get(self, request):
        search_key = request.GET.get("search", "")
        # If a search key is provided, filter products by name or description
        if search_key:
            products = Product.objects.filter(
                product_name__icontains=search_key)  # Assuming 'name' is a field in Product
        else:
            products = Product.objects.all().order_by('-created_at')
        
        serializer = ProductSerializer(products, many=True)
        return Response({ "success": True, "message": "Data fetched", "data": serializer.data },status=status.HTTP_200_OK)

    # POST: Create a new product
    def post(self, request):
        serializer = ProductSerializer(data=request.data)
        if serializer.is_valid():
            product = serializer.save()

            # Trigger Celery task in the background for Stripe product creation and image upload
            create_stripe_product_and_upload_image.delay(product.id, product.image.name)
            
            return Response({ "success": True, "message": "Product Created!", "data": serializer.data },status=status.HTTP_201_CREATED)
        return Response({ "success": False, "message": "validation error!", "errors": serializer.errors }, status=status.HTTP_400_BAD_REQUEST)


class ProductDetailAPIView(APIView):
    permission_classes = [IsAuthenticated, IsAdminUser]

    # GET: Retrieve a single product
    def get(self, request, pk):
        try:
            product = Product.objects.get(pk=pk)
        except Product.DoesNotExist:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        
        serializer = ProductSerializer(product)
        return Response({ "success": True, "message": "data fatched!", "data": serializer.data },status=status.HTTP_200_OK)

    # PUT: Update an existing product
    def put(self, request, pk):
        product = None
        try:
            product = Product.objects.get(pk=pk)
        except Product.DoesNotExist:
            return Response({ "success": False, "message": "data not fatched!", "errors": "invalid product id!"}, status=status.HTTP_404_NOT_FOUND)

        serializer = ProductSerializer(product, data=request.data)
        if serializer.is_valid():
            serializer.save()

            # Trigger Celery task in the background for Stripe product update (if necessary)
            update_stripe_product_and_price.delay(product.id, image_path=request.FILES.get(''))

            return Response({ "success": True, "message": "product Updated!", "data": serializer.data },status=status.HTTP_200_OK)
        return Response({ "success": False, "message": "validation error!", "errors": serializer.errors }, status=status.HTTP_400_BAD_REQUEST)

    # DELETE: Delete a product
    def delete(self, request, pk):
        try:
            product = Product.objects.get(pk=pk)
            product.delete()
            return Response({ "success": True, "message": "delete success!", "data":None},status=status.HTTP_200_OK)
        except Product.DoesNotExist:
            return Response({ "success": False, "message": "product not found!", "data":None}, status=status.HTTP_404_NOT_FOUND)
        
    





class ProductListView(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        search_key = request.GET.get("search", "")
        # If a search key is provided, filter products by name or description
        if search_key:
            products = Product.objects.filter(
                product_name__icontains=search_key)  # Assuming 'name' is a field in Product
        else:
            products = Product.objects.all().order_by('-created_at')
        
        serializer = ProductSerializer(products, many=True)
        return Response({ "success": True, "message": "Data fetched", "data": serializer.data },status=status.HTTP_200_OK)


class ProductDetailsViewPublic(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request,pk):
        try:
            porducts = Product.objects.get(id = pk)
            serilizer = ProductSerializerPublic(porducts)
            return Response({ "success": True, "message": "Data fetched", "data": serilizer.data })
        except Product.DoesNotExist:
            return Response({ "success": False, "message": "product not found!","data":None })


    


class MyOrdersView(APIView):
    permission_classes = [IsAuthenticated]
    def get(self,request):
        orders = OrderItem.objects.filter(customer = request.user)
        serilizer = OrderDataViewOnlySerializer(orders, many=True)
        return Response({ "success": True, "message": "Data fetched", "data": serilizer.data})

    def post(self, request):
        try:
            data = request.data
            serializer = OrderCreateSerializer(data = data)
            if serializer.is_valid():
            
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

                serilizer1 = OrderDataViewOnlySerializer(order)

                return Response({ "success": True, "message": "order created", "data": serilizer1.data}, status= status.HTTP_200_OK)
            
            return Response({"success": False, "message": "validation errors", "errors": serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        
        except Product.DoesNotExist:
            return Response({ "success": False, "message": "Try again letter","data":None })
    


class MyOrderDetails(APIView):
    permission_classes = [IsAuthenticated]
    def get(self,request,pk):
        try:
            order_details = OrderItem.objects.get(id = pk)
            if order_details.customer == request.user:
                serializer = OrderDataViewOnlySerializer(order_details)
                return Response({ "success": True, "message": "data fatched","data":serializer.data })
            else:
                return Response({ "success": False, "message": "It is not your order","data":None })
        except OrderItem.DoesNotExist:
            return Response({ "success": False, "message": "Order Not found","data":None })
        
    def post(self, request, pk):
        YOUR_DOMAIN = 'http://127.0.0.1:8000' 
        try:
            # Retrieve the order object
            order = OrderItem.objects.get(id=pk)
            
            # Create the Stripe checkout session
            checkout_session = stripe.checkout.Session.create(
                line_items=[
                    {
                        'price': order.products.stripe_price_id,  # Use the Stripe price ID
                        'quantity': order.quantity,               # Use the quantity from the order
                    },
                ],
                mode='payment',
                success_url=YOUR_DOMAIN + '/',
                cancel_url=YOUR_DOMAIN + '/',
                client_reference_id=str(pk)
            )

            # Return success response with the checkout session URL
            return Response({
                "success": True,
                "message": "Payment session created successfully!",
                "data": {
                    'url': checkout_session.url
                }
            })

        except OrderItem.DoesNotExist:
            return Response({'success': False, 'message': 'Order not found'}, status=404)

        except Exception as e:
            # Return the error message
            return Response({'success': False, 'message': str(e)}, status=500)


    def patch(self,request,pk):
        try:
            order_details = OrderItem.objects.get(id = pk)
            if order_details.customer == request.user:
                serializer = OrderDataViewOnlySerializer(order_details, data = request.data, partial=True)
                if serializer.is_valid():
                    serializer.save()

                    auth_header = request.headers.get('Authorization')
                    parts = auth_header.split()
                    token = parts[1]  
                    message = "your order data update sucessfully. pay the order price and receive your ordr"           
                    sent_notification_to_user_about_order.delay(user_id = request.user.id, order_id = order_details.id, note=message, token = token)

                    return Response({ "success": True, "message": "data fatched","data":serializer.data })
                else:
                    return Response({ "success": False, "message": "Wrong Creadintial","data":serializer.errors})
            else:
                return Response({ "success": False, "message": "It is not your order","data":None })
        except OrderItem.DoesNotExist:
            return Response({ "success": False, "message": "Order Not found","data":None })
        
    