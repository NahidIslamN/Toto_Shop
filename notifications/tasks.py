
from celery import shared_task
from .models import Notification
from my_shop.models import OrderItem

import asyncio
import websockets
import json
from django.http import JsonResponse
from rest_framework_simplejwt.tokens import AccessToken
from api.models import CustomUser  # Adjust the import for your user model




async def send_websocket_message(token, username, message):
    # WebSocket URL with token as query parameter
    ws_url = f"ws://localhost:8000/ws/sc/notification/{username}/?token={token}"

    # Establish the WebSocket connection
    async with websockets.connect(ws_url) as websocket:
        # Prepare the message to send
        message_data = {
            'message': message,
        }
        
        # Send message to the WebSocket server
        await websocket.send(json.dumps(message_data))

        # Wait for a response from the server (optional)
        response = await websocket.recv()
        return response
    


@shared_task
def sent_notification_to_user_about_order(user_id, order_id, note, token):
    user = CustomUser.objects.get(id = user_id)
    order = OrderItem.objects.get(id = order_id)
    notification = Notification.objects.create(
        user = user,
        order = order,
        text = note
    )
    tokens  = token

    response = asyncio.run(send_websocket_message(tokens, user.username, note))


    return "note sent to user successfully"
