from typing import List, Dict
from fastapi import WebSocket
import json

class ConnectionManager:
    def __init__(self):
        # {channel_id: [websocket1, websocket2]}
        self.active_connections: Dict[int, List[WebSocket]] = {}
        # {user_id: websocket} pour les cibles spécifiques
        self.user_connections: Dict[int, WebSocket] = {}

    async def connect(self, websocket: WebSocket, channel_id: int, user_id: int):
        await websocket.accept()
        if channel_id not in self.active_connections:
            self.active_connections[channel_id] = []
        self.active_connections[channel_id].append(websocket)
        self.user_connections[user_id] = websocket

    def disconnect(self, websocket: WebSocket, channel_id: int, user_id: int):
        if channel_id in self.active_connections:
            self.active_connections[channel_id].remove(websocket)
        if user_id in self.user_connections:
            del self.user_connections[user_id]

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: dict, channel_id: int):
        if channel_id in self.active_connections:
            targets = message.get("targets")
            message_json = json.dumps(message)
            
            for connection in self.active_connections[channel_id]:
                # Si des cibles sont spécifiées, on vérifie si l'utilisateur de cette connexion est ciblé
                if targets:
                    # On retrouve l'user_id associé à la connexion
                    user_id = next((uid for uid, ws in self.user_connections.items() if ws == connection), None)
                    if user_id in targets:
                        await connection.send_text(message_json)
                else:
                    await connection.send_text(message_json)

manager = ConnectionManager()
