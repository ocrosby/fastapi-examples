from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import HTMLResponse
from typing import List, Dict, Set
from pydantic import BaseModel
import json
import asyncio
from datetime import datetime
import uvicorn

app = FastAPI(
    title="WebSocket Example",
    description="Real-time communication with WebSockets",
    version="1.0.0"
)

# Connection manager for WebSocket connections
class ConnectionManager:
    def __init__(self):
        # Store active connections by room
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        # Store user information
        self.user_connections: Dict[WebSocket, dict] = {}
    
    async def connect(self, websocket: WebSocket, room: str, username: str):
        await websocket.accept()
        
        # Initialize room if it doesn't exist
        if room not in self.active_connections:
            self.active_connections[room] = set()
        
        # Add connection to room
        self.active_connections[room].add(websocket)
        self.user_connections[websocket] = {
            "username": username,
            "room": room,
            "connected_at": datetime.now()
        }
        
        # Send welcome message
        await self.send_personal_message(
            {
                "type": "system",
                "message": f"Welcome to room '{room}'!",
                "timestamp": datetime.now().isoformat()
            },
            websocket
        )
        
        # Broadcast user joined message
        await self.broadcast_to_room(
            {
                "type": "user_joined",
                "username": username,
                "message": f"{username} joined the room",
                "timestamp": datetime.now().isoformat()
            },
            room,
            exclude_websocket=websocket
        )
        
        # Send current room info
        await self.send_personal_message(
            {
                "type": "room_info",
                "room": room,
                "users": [self.user_connections[conn]["username"] for conn in self.active_connections[room]],
                "timestamp": datetime.now().isoformat()
            },
            websocket
        )
    
    def disconnect(self, websocket: WebSocket):
        if websocket in self.user_connections:
            user_info = self.user_connections[websocket]
            room = user_info["room"]
            username = user_info["username"]
            
            # Remove from room
            if room in self.active_connections:
                self.active_connections[room].discard(websocket)
                if not self.active_connections[room]:
                    del self.active_connections[room]
            
            # Remove user info
            del self.user_connections[websocket]
            
            # Broadcast user left message
            asyncio.create_task(self.broadcast_to_room(
                {
                    "type": "user_left",
                    "username": username,
                    "message": f"{username} left the room",
                    "timestamp": datetime.now().isoformat()
                },
                room
            ))
    
    async def send_personal_message(self, message: dict, websocket: WebSocket):
        try:
            await websocket.send_text(json.dumps(message))
        except:
            # Connection might be closed
            pass
    
    async def broadcast_to_room(self, message: dict, room: str, exclude_websocket: WebSocket = None):
        if room in self.active_connections:
            for connection in self.active_connections[room]:
                if connection != exclude_websocket:
                    try:
                        await connection.send_text(json.dumps(message))
                    except:
                        # Remove broken connections
                        self.active_connections[room].discard(connection)
                        if connection in self.user_connections:
                            del self.user_connections[connection]
    
    async def broadcast_to_all(self, message: dict):
        for room in self.active_connections:
            await self.broadcast_to_room(message, room)
    
    def get_room_users(self, room: str) -> List[str]:
        if room in self.active_connections:
            return [self.user_connections[conn]["username"] for conn in self.active_connections[room]]
        return []
    
    def get_all_rooms(self) -> List[str]:
        return list(self.active_connections.keys())
    
    def get_connection_stats(self) -> dict:
        total_connections = sum(len(connections) for connections in self.active_connections.values())
        return {
            "total_connections": total_connections,
            "total_rooms": len(self.active_connections),
            "rooms": list(self.active_connections.keys())
        }

manager = ConnectionManager()

# Pydantic models for message validation
class ChatMessage(BaseModel):
    message: str
    room: str
    username: str

class SystemMessage(BaseModel):
    type: str
    message: str

# HTML page for testing WebSocket
@app.get("/", response_class=HTMLResponse)
async def get():
    return """
    <!DOCTYPE html>
    <html>
        <head>
            <title>WebSocket Chat</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; }
                .container { max-width: 800px; margin: 0 auto; }
                .form-group { margin-bottom: 15px; }
                label { display: block; margin-bottom: 5px; }
                input, select { width: 100%; padding: 8px; margin-bottom: 10px; }
                button { padding: 10px 20px; background: #007bff; color: white; border: none; cursor: pointer; }
                button:hover { background: #0056b3; }
                #messages { height: 400px; overflow-y: auto; border: 1px solid #ccc; padding: 10px; margin: 10px 0; }
                .message { margin-bottom: 10px; padding: 5px; }
                .system { background: #f8f9fa; color: #6c757d; }
                .user-joined { background: #d4edda; color: #155724; }
                .user-left { background: #f8d7da; color: #721c24; }
                .chat { background: #e9ecef; }
                .timestamp { font-size: 0.8em; color: #6c757d; }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>WebSocket Chat</h1>
                <div class="form-group">
                    <label for="username">Username:</label>
                    <input type="text" id="username" placeholder="Enter your username">
                </div>
                <div class="form-group">
                    <label for="room">Room:</label>
                    <input type="text" id="room" placeholder="Enter room name" value="general">
                </div>
                <button onclick="connect()">Connect</button>
                <button onclick="disconnect()">Disconnect</button>
                <hr>
                <div class="form-group">
                    <label for="messageText">Message:</label>
                    <input type="text" id="messageText" placeholder="Type your message">
                    <button onclick="sendMessage()">Send</button>
                </div>
                <div id="messages"></div>
            </div>
            <script>
                let ws = null;
                
                function connect() {
                    const username = document.getElementById('username').value;
                    const room = document.getElementById('room').value;
                    
                    if (!username || !room) {
                        alert('Please enter username and room');
                        return;
                    }
                    
                    ws = new WebSocket(`ws://localhost:8000/ws/${room}/${username}`);
                    
                    ws.onopen = function(event) {
                        console.log('Connected to WebSocket');
                        document.getElementById('messages').innerHTML += '<div class="message system">Connected to WebSocket</div>';
                    };
                    
                    ws.onmessage = function(event) {
                        const data = JSON.parse(event.data);
                        displayMessage(data);
                    };
                    
                    ws.onclose = function(event) {
                        console.log('Disconnected from WebSocket');
                        document.getElementById('messages').innerHTML += '<div class="message system">Disconnected from WebSocket</div>';
                    };
                }
                
                function disconnect() {
                    if (ws) {
                        ws.close();
                        ws = null;
                    }
                }
                
                function sendMessage() {
                    if (ws && ws.readyState === WebSocket.OPEN) {
                        const message = document.getElementById('messageText').value;
                        if (message.trim()) {
                            ws.send(JSON.stringify({
                                type: 'chat',
                                message: message
                            }));
                            document.getElementById('messageText').value = '';
                        }
                    }
                }
                
                function displayMessage(data) {
                    const messagesDiv = document.getElementById('messages');
                    const messageDiv = document.createElement('div');
                    messageDiv.className = `message ${data.type}`;
                    
                    let content = '';
                    if (data.type === 'chat') {
                        content = `<strong>${data.username}:</strong> ${data.message}`;
                    } else if (data.type === 'user_joined') {
                        content = `<strong>${data.username}</strong> joined the room`;
                    } else if (data.type === 'user_left') {
                        content = `<strong>${data.username}</strong> left the room`;
                    } else if (data.type === 'system') {
                        content = data.message;
                    } else if (data.type === 'room_info') {
                        content = `Room: ${data.room}, Users: ${data.users.join(', ')}`;
                    }
                    
                    messageDiv.innerHTML = content + `<div class="timestamp">${data.timestamp}</div>`;
                    messagesDiv.appendChild(messageDiv);
                    messagesDiv.scrollTop = messagesDiv.scrollHeight;
                }
                
                // Allow Enter key to send message
                document.getElementById('messageText').addEventListener('keypress', function(e) {
                    if (e.key === 'Enter') {
                        sendMessage();
                    }
                });
            </script>
        </body>
    </html>
    """

@app.websocket("/ws/{room}/{username}")
async def websocket_endpoint(websocket: WebSocket, room: str, username: str):
    await manager.connect(websocket, room, username)
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            # Handle different message types
            if message_data.get("type") == "chat":
                # Broadcast chat message to room
                await manager.broadcast_to_room(
                    {
                        "type": "chat",
                        "username": username,
                        "message": message_data["message"],
                        "timestamp": datetime.now().isoformat()
                    },
                    room
                )
            elif message_data.get("type") == "ping":
                # Respond to ping with pong
                await manager.send_personal_message(
                    {
                        "type": "pong",
                        "timestamp": datetime.now().isoformat()
                    },
                    websocket
                )
            else:
                # Unknown message type
                await manager.send_personal_message(
                    {
                        "type": "error",
                        "message": "Unknown message type",
                        "timestamp": datetime.now().isoformat()
                    },
                    websocket
                )
                
    except WebSocketDisconnect:
        manager.disconnect(websocket)

# REST API endpoints for WebSocket management
@app.get("/rooms")
async def get_rooms():
    """Get all active rooms"""
    return {
        "rooms": manager.get_all_rooms(),
        "stats": manager.get_connection_stats()
    }

@app.get("/rooms/{room}/users")
async def get_room_users(room: str):
    """Get users in a specific room"""
    users = manager.get_room_users(room)
    return {
        "room": room,
        "users": users,
        "count": len(users)
    }

@app.post("/broadcast")
async def broadcast_message(message: SystemMessage):
    """Broadcast a system message to all rooms"""
    await manager.broadcast_to_all({
        "type": "system",
        "message": message.message,
        "timestamp": datetime.now().isoformat()
    })
    return {"message": "Broadcast sent successfully"}

@app.post("/rooms/{room}/broadcast")
async def broadcast_to_room_endpoint(room: str, message: SystemMessage):
    """Broadcast a message to a specific room"""
    await manager.broadcast_to_room({
        "type": "system",
        "message": message.message,
        "timestamp": datetime.now().isoformat()
    }, room)
    return {"message": f"Message broadcast to room '{room}' successfully"}

@app.get("/stats")
async def get_stats():
    """Get WebSocket connection statistics"""
    return manager.get_connection_stats()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
