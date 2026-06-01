from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import List
from redis.asyncio import Redis, from_url
from shared.config import settings
import asyncio

router = APIRouter(tags=['realtime'])
websocket_router = router


class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        data = message
        for connection in list(self.active_connections):
            try:
                await connection.send_json(data)
            except Exception:
                self.disconnect(connection)


manager = ConnectionManager()


async def listen_alerts():
    redis: Redis = from_url(f'redis://{settings.redis_host}:{settings.redis_port}', encoding='utf-8', decode_responses=True)
    pubsub = redis.pubsub()
    await pubsub.subscribe('alerts.updates')
    async for message in pubsub.listen():
        if message['type'] == 'message':
            await manager.broadcast({'type': 'alert', 'data': message['data']})


listener_task = None


@router.on_event('startup')
async def startup_listener():
    global listener_task
    listener_task = asyncio.create_task(listen_alerts())


@router.on_event('shutdown')
async def shutdown_listener():
    if listener_task:
        listener_task.cancel()


@router.websocket('/ws/updates')
async def websocket_events(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
