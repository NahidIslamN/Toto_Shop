import stripe
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from .models import OrderItem  # Import your Order model to update the payment status

# Set your secret key
stripe.api_key = settings.STRIPE_TEST_SECRET_KEY
@csrf_exempt
def stripe_webhook(request):
    if request.method == "POST":
        payload = request.body
        sig_header = request.META['HTTP_STRIPE_SIGNATURE']
        endpoint_secret = settings.STRIPE_WEBHOOK_SECRET  # Your webhook secret from Stripe

        # Verify the webhook signature
        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, endpoint_secret
            )
        except ValueError as e:
            return JsonResponse({'message': 'Invalid payload'}, status=400)
        except stripe.error.SignatureVerificationError as e:
            return JsonResponse({'message': 'Invalid signature'}, status=400)

        # Handle different event types
        if event['type'] == 'checkout.session.completed':
            payment_intent = event['data']['object']  # Contains the PaymentIntent
            order_id = payment_intent.get('client_reference_id')

            if not order_id:
                return JsonResponse({'message': 'Order ID not found in metadata'}, status=400)
            
            try:
                # Retrieve the order
                order = OrderItem.objects.get(id=order_id)
                order.is_paid = True  # Update order status to 'Paid'
                order.save()
                return JsonResponse({'message': 'Order successfully updated to paid'}, status=200)

            except OrderItem.DoesNotExist:
                return JsonResponse({'message': f'Order with ID {order_id} not found'}, status=404)

        # Handle other event types as necessary
        return JsonResponse({'message': 'Event type not handled'}, status=200)
