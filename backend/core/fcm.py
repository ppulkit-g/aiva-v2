import uuid
from firebase_admin import messaging
from backend.core.auth import init_firebase


def send_incoming_call_push(
    fcm_token: str,
    server_url: str,
    token: str,
    room_name: str,
    caller_name: str,
    modality: str,
    reason: str,
) -> str:
    init_firebase()
    msg = messaging.Message(
        data={
            "type": "INCOMING_AI_CALL",
            "call_id": str(uuid.uuid4()),
            "server_url": server_url,
            "token": token,
            "room_name": room_name,
            "caller_name": caller_name,
            "modality": modality,
            "reason": reason,
        },
        android=messaging.AndroidConfig(priority="high"),
        token=fcm_token,
    )
    return messaging.send(msg)