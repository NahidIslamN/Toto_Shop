from channels.consumer import AsyncConsumer
from channels.exceptions import StopConsumer
# import asyncio


class NotificationConsumer(AsyncConsumer):

    async def websocket_connect(self,event):
        self.room_name = self.scope['url_route']['kwargs']['username']
        self.room_group_name = f"notification_{self.room_name}"
        self.user = self.scope.get("user")
      



        # Add this channel to the group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )

        if self.user.username == self.room_name:

            await self.send(
                {
                    "type":"websocket.accept",
                    "text":"connected"
                }
            )
        else:
            await self.send(
                {
                    "type":"websocket.discard",
                    'text':"disconnected"
                }                
            )

    async def websocket_receive(self,event):
        message = event['text']

        # Send message to the group
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "chat.message",
                "message": message,
            }
        )

    async def chat_message(self, event):
        message = event['message']
        await self.send(
            {
                "type":"websocket.send",
                "text":message
            }
        )



    async def websocket_discard(self,event):

        await StopConsumer()

