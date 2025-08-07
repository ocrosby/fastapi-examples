# WebSocket Example

This example demonstrates real-time bidirectional communication using WebSockets in FastAPI, including a complete chat application with room-based messaging.

## Features Demonstrated

- **WebSocket Connections**: Real-time bidirectional communication
- **Room-based Chat**: Multiple chat rooms with separate message streams
- **Connection Management**: Automatic connection tracking and cleanup
- **User Management**: Track users joining/leaving rooms
- **Message Broadcasting**: Send messages to specific rooms or all users
- **Connection Statistics**: Monitor active connections and rooms
- **Interactive UI**: Built-in HTML interface for testing
- **REST API Integration**: Combine WebSocket with REST endpoints

## WebSocket Endpoints

### WebSocket `/ws/{room}/{username}`
Connect to a WebSocket chat room
- **Path Parameters**: 
  - `room`: Room name to join
  - `username`: Username for the connection
- **Message Types**:
  - `chat`: Send a chat message
  - `ping`: Ping the server (responds with pong)

## REST API Endpoints

### GET `/`
HTML interface for testing WebSocket functionality

### GET `/rooms`
Get all active rooms and connection statistics

### GET `/rooms/{room}/users`
Get users currently in a specific room

### POST `/broadcast`
Broadcast a system message to all rooms

### POST `/rooms/{room}/broadcast`
Broadcast a message to a specific room

### GET `/stats`
Get WebSocket connection statistics

## Message Types

### Chat Messages
```json
{
  "type": "chat",
  "username": "john",
  "message": "Hello everyone!",
  "timestamp": "2024-01-01T12:00:00"
}
```

### System Messages
```json
{
  "type": "system",
  "message": "Server maintenance in 5 minutes",
  "timestamp": "2024-01-01T12:00:00"
}
```

### User Events
```json
{
  "type": "user_joined",
  "username": "john",
  "message": "john joined the room",
  "timestamp": "2024-01-01T12:00:00"
}
```

### Room Information
```json
{
  "type": "room_info",
  "room": "general",
  "users": ["john", "jane", "bob"],
  "timestamp": "2024-01-01T12:00:00"
}
```

## Running the Example

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Run the application:
   ```bash
   uvicorn main:app --reload
   ```

3. Open your browser and visit:
   - http://localhost:8000/ - Interactive chat interface
   - http://localhost:8000/docs - API documentation

## Using the Chat Interface

1. **Connect to a Room**:
   - Enter your username
   - Enter a room name (e.g., "general", "tech", "random")
   - Click "Connect"

2. **Send Messages**:
   - Type your message in the input field
   - Press Enter or click "Send"

3. **View Activity**:
   - See when users join/leave the room
   - View all chat messages in real-time
   - See system messages and room information

## Example Usage

### 1. Connect to WebSocket using JavaScript
```javascript
const ws = new WebSocket('ws://localhost:8000/ws/general/john');

ws.onopen = function(event) {
    console.log('Connected to WebSocket');
};

ws.onmessage = function(event) {
    const data = JSON.parse(event.data);
    console.log('Received:', data);
};

// Send a chat message
ws.send(JSON.stringify({
    type: 'chat',
    message: 'Hello everyone!'
}));
```

### 2. Get room information via REST API
```bash
# Get all rooms
curl "http://localhost:8000/rooms"

# Get users in a specific room
curl "http://localhost:8000/rooms/general/users"

# Get connection statistics
curl "http://localhost:8000/stats"
```

### 3. Broadcast messages via REST API
```bash
# Broadcast to all rooms
curl -X POST "http://localhost:8000/broadcast" \
     -H "Content-Type: application/json" \
     -d '{
       "type": "system",
       "message": "Server maintenance in 5 minutes"
     }'

# Broadcast to specific room
curl -X POST "http://localhost:8000/rooms/general/broadcast" \
     -H "Content-Type: application/json" \
     -d '{
       "type": "system",
       "message": "Welcome to the general room!"
     }'
```

## Connection Manager Features

### Automatic Cleanup
- Removes broken connections automatically
- Cleans up empty rooms
- Handles disconnections gracefully

### Room Management
- Dynamic room creation
- User tracking per room
- Room-specific message broadcasting

### User Tracking
- Track user connections with metadata
- Monitor join/leave events
- Provide room statistics

## Key Learning Points

1. **WebSocket Setup**: Using FastAPI's WebSocket support
2. **Connection Management**: Managing multiple WebSocket connections
3. **Message Broadcasting**: Sending messages to specific groups
4. **Error Handling**: Graceful handling of disconnections
5. **State Management**: Tracking connection state and user information
6. **REST + WebSocket**: Combining REST API with WebSocket functionality
7. **Real-time Communication**: Building real-time chat applications

## Advanced Features

### Message Types
- **Chat Messages**: Regular user messages
- **System Messages**: Server announcements
- **User Events**: Join/leave notifications
- **Room Info**: Current room state
- **Ping/Pong**: Connection health checks

### Broadcasting Options
- **Room-specific**: Send to users in a specific room
- **Global**: Send to all connected users
- **Personal**: Send to a specific user
- **Exclude sender**: Broadcast to others but not sender

## Next Steps

After understanding this WebSocket example, explore:
- [Authentication Example](../authentication/) - Add JWT authentication to WebSocket
- [Database Example](../databases/) - Store chat messages in database
- [Background Tasks Example](../background-tasks/) - Process messages asynchronously
- [Rate Limiting Example](../rate-limiting/) - Limit message frequency
