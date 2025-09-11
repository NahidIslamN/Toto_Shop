
import os

from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from notifications.routing import websocket_urlpatterns
from channels.security.websocket import AllowedHostsOriginValidator
from notifications.custom_auth_midleware import CustomAuthMiddleware
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'toto_shop.settings')


application = ProtocolTypeRouter(
        {
            "http": get_asgi_application(),
            "websocket": AllowedHostsOriginValidator(
                CustomAuthMiddleware(
                    URLRouter(
                        websocket_urlpatterns
                    )
                )
            )
        }       
)
