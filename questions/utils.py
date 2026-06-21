import jwt
import time
from django.conf import settings

def generate_centrifugo_token(user_id: str, channels: list, ttl: int = 3600) -> str:
    payload = {
        "sub": str(user_id),
        "channels": channels,
        "exp": int(time.time()) + ttl
    }
    return jwt.encode(payload, settings.CENTRIFUGO_SECRET, algorithm="HS256")