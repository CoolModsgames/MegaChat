from flask import Flask, request
from flask_socketio import SocketIO, emit
import eventlet
import secrets
import os
from datetime import datetime

eventlet.monkey_patch()

app = Flask(__name__)
app.config['SECRET_KEY'] = secrets.token_hex(32)
socketio = SocketIO(app, cors_allowed_origins="*")

# Хранилище данных
users = set()
messages = []
active_users = {}

# HTML интерфейс
HTML = """<!DOCTYPE html>
<html>
<head>
    <title>🚀 МЕГА ЧАТ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <script src="https://cdn.socket.io/4.5.4/socket.io.min.js"></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { 
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; 
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            height: 100vh; 
            display: flex; 
            justify-content: center; 
            align-items: center; 
        }
        .login-box {
            background: rgba(255, 255, 255, 0.95);
            padding: 40px;
            border-radius: 20px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            width: 350px;
            text-align: center;
            backdrop-filter: blur(10px);
        }
        .login-box h2 {
            color: #333;
            margin-bottom: 30px;
            font-size: 32px;
        }
        .login-box h2 span {
            color: #667eea;
        }
        .login-box input {
            width: 100%;
            padding: 12px 15px;
            margin-bottom: 20px;
            border: 2px solid #e0e0e0;
            border-radius: 10px;
            font-size: 16px;
            transition: all 0.3s;
        }
        .login-box input:focus {
            outline: none;
            border-color: #667eea;
            box-shadow: 0 0 0 3px rgba(102,126,234,0.1);
        }
        .login-box button {
            width: 100%;
            padding: 14px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 10px;
            font-size: 16px;
            font-weight: 600;
            cursor: pointer;
            transition: transform 0.2s;
        }
        .login-box button:hover {
            transform: translateY(-2px);
        }
        .error {
            color: #e74c3c;
            margin-bottom: 15px;
            font-size: 14px;
        }
        .chat-container {
            width: 1200px;
            height: 800px;
            background: white;
            border-radius: 20px;
            overflow: hidden;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            display: flex;
        }
        .sidebar {
            width: 300px;
            background: #f8f9fa;
            border-right: 1px solid #dee2e6;
            display: flex;
            flex-direction: column;
        }
        .user-profile {
            padding: 20px;
            background: white;
            border-bottom: 1px solid #dee2e6;
        }
        .user-name {
            font-size: 20px;
            font-weight: bold;
            color: #333;
        }
        .user-status {
            font-size: 14px;
            color: #28a745;
            margin-top: 5px;
        }
        .users-list {
            flex: 1;
            overflow-y: auto;
            padding: 15px;
        }
        .user-item {
            padding: 10px 15px;
            margin-bottom: 8px;
            background: white;
            border-radius: 10px;
            cursor: pointer;
            display: flex;
            align-items: center;
            gap: 10px;
            transition: all 0.3s;
            border: 1px solid #dee2e6;
        }
        .user-item:hover {
            background: #e9ecef;
            transform: translateX(5px);
        }
        .user-item.online {
            border-left: 4px solid #28a745;
        }
        .user-avatar {
            width: 40px;
            height: 40px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            font-weight: bold;
        }
        .main-chat {
            flex: 1;
            display: flex;
            flex-direction: column;
            background: white;
        }
        .chat-header {
            padding: 20px;
            background: #f8f9fa;
            border-bottom: 1px solid #dee2e6;
        }
        .chat-title {
            font-size: 18px;
            font-weight: 600;
            color: #333;
        }
        .messages {
            flex: 1;
            padding: 20px;
            overflow-y: auto;
            display: flex;
            flex-direction: column;
            gap: 10px;
            background: #f8f9fa;
        }
        .message {
            max-width: 70%;
            padding: 12px 16px;
            border-radius: 15px;
            position: relative;
            word-wrap: break-word;
            animation: fadeIn 0.3s ease;
        }
        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(10px); }
            to { opacity: 1; transform: translateY(0); }
        }
        .my-message {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            align-self: flex-end;
            border-bottom-right-radius: 5px;
        }
        .other-message {
            background: white;
            color: #333;
            align-self: flex-start;
            border-bottom-left-radius: 5px;
            box-shadow: 0 2px 5px rgba(0,0,0,0.1);
        }
        .system-message {
            background: #e9ecef;
            color: #6c757d;
            align-self: center;
            font-size: 12px;
            padding: 5px 15px;
            border-radius: 20px;
            max-width: 90%;
        }
        .message-header {
            display: flex;
            justify-content: space-between;
            margin-bottom: 5px;
            font-size: 12px;
            opacity: 0.8;
        }
        .message-sender {
            font-weight: bold;
        }
        .message-time {
            font-size: 10px;
            margin-left: 10px;
        }
        .input-area {
            padding: 20px;
            background: white;
            border-top: 1px solid #dee2e6;
            display: flex;
            gap: 10px;
        }
        .input-area input {
            flex: 1;
            padding: 12px 15px;
            border: 2px solid #e0e0e0;
            border-radius: 25px;
            font-size: 14px;
            transition: all 0.3s;
        }
        .input-area input:focus {
            outline: none;
            border-color: #667eea;
        }
        .input-area button {
            padding: 12px 25px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 25px;
            font-weight: 600;
            cursor: pointer;
            transition: transform 0.2s;
        }
        .input-area button:hover {
            transform: scale(1.05);
        }
        .logout-btn {
            padding: 5px 10px;
            background: #dc3545;
            color: white;
            border: none;
            border-radius: 5px;
            cursor: pointer;
            font-size: 12px;
            margin-left: 10px;
        }
        .online-count {
            padding: 10px 20px;
            background: #e9ecef;
            font-size: 14px;
            color: #495057;
        }
    </style>
</head>
<body>
    <div id="app">
        <!-- Логин форма -->
        <div id="loginForm" style="display: flex; justify-content: center; align-items: center; height: 100vh;">
            <div class="login-box">
                <h2><span>🚀</span> МЕГА ЧАТ</h2>
                <div id="loginError" class="error" style="display: none;"></div>
                <input type="text" id="username" placeholder="Твое имя" autofocus>
                <input type="text" id="inviteCode" placeholder="Код доступа (12345)">
                <button onclick="login()">Войти в чат</button>
            </div>
        </div>
        
        <!-- Чат -->
        <div id="chat" style="display: none;">
            <div class="chat-container">
                <div class="sidebar">
                    <div class="user-profile">
                        <div class="user-name" id="currentUser"></div>
                        <div class="user-status" id="userStatus">🟢 Онлайн</div>
                    </div>
                    <div class="online-count" id="onlineCount">Участников: 0</div>
                    <div class="users-list" id="usersList"></div>
                </div>
                <div class="main-chat">
                    <div class="chat-header">
                        <span class="chat-title">🔊 Общий чат</span>
                        <button class="logout-btn" onclick="logout()">Выйти</button>
                    </div>
                    <div class="messages" id="messages"></div>
                    <div class="input-area">
                        <input type="text" id="messageInput" placeholder="Введите сообщение..." onkeypress="if(event.key==='Enter') sendMessage()">
                        <button onclick="sendMessage()">Отправить</button>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script>
        const socket = io({
            transports: ['websocket', 'polling'],
            reconnection: true,
            reconnectionAttempts: 10
        });
        
        let currentUser = '';
        
        socket.on('connect', function() {
            console.log('✅ Подключено к серверу');
        });
        
        socket.on('connect_error', function(error) {
            console.log('❌ Ошибка подключения:', error);
        });
        
        socket.on('login_success', function(data) {
            currentUser = data.username;
            document.getElementById('currentUser').textContent = currentUser;
            document.getElementById('loginForm').style.display = 'none';
            document.getElementById('chat').style.display = 'block';
            
            // Загружаем историю
            if (data.messages) {
                data.messages.forEach(msg => addMessage(msg));
            }
            
            updateUsersList(data.users);
            updateOnlineCount(data.users.length);
            
            // Системное сообщение
            addSystemMessage('✨ Добро пожаловать в чат!');
        });
        
        socket.on('login_error', function(data) {
            document.getElementById('loginError').textContent = data.error;
            document.getElementById('loginError').style.display = 'block';
        });
        
        socket.on('new_message', function(data) {
            addMessage(data);
        });
        
        socket.on('user_joined', function(data) {
            addSystemMessage('👉 ' + data.username + ' присоединился к чату');
            updateUsersList(data.users);
            updateOnlineCount(data.users.length);
        });
        
        socket.on('user_left', function(data) {
            addSystemMessage('👈 ' + data.username + ' покинул чат');
            updateUsersList(data.users);
            updateOnlineCount(data.users.length);
        });
        
        function login() {
            const username = document.getElementById('username').value.trim();
            const inviteCode = document.getElementById('inviteCode').value.trim();
            
            if (!username) {
                document.getElementById('loginError').textContent = 'Введите имя';
                document.getElementById('loginError').style.display = 'block';
                return;
            }
            
            socket.emit('login', {
                username: username,
                inviteCode: inviteCode || '12345'
            });
        }
        
        function logout() {
            socket.emit('logout');
            document.getElementById('loginForm').style.display = 'flex';
            document.getElementById('chat').style.display = 'none';
            document.getElementById('username').value = '';
            document.getElementById('inviteCode').value = '';
            document.getElementById('messages').innerHTML = '';
        }
        
        function sendMessage() {
            const input = document.getElementById('messageInput');
            const message = input.value.trim();
            
            if (message) {
                const messageData = {
                    id: Date.now() + '-' + Math.random(),
                    message: message,
                    time: new Date().toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})
                };
                
                socket.emit('send_message', messageData);
                input.value = '';
            }
        }
        
        function addMessage(data) {
            const messagesDiv = document.getElementById('messages');
            const msgDiv = document.createElement('div');
            
            const isMyMessage = data.username === currentUser;
            msgDiv.className = 'message ' + (isMyMessage ? 'my-message' : 'other-message');
            
            if (isMyMessage) {
                msgDiv.innerHTML = `
                    <div>${data.message}</div>
                    <div class="message-time" style="text-align: right;">${data.time}</div>
                `;
            } else {
                msgDiv.innerHTML = `
                    <div class="message-header">
                        <span class="message-sender">${data.username}</span>
                        <span class="message-time">${data.time}</span>
                    </div>
                    <div>${data.message}</div>
                `;
            }
            
            messagesDiv.appendChild(msgDiv);
            messagesDiv.scrollTop = messagesDiv.scrollHeight;
        }
        
        function addSystemMessage(text) {
            const messagesDiv = document.getElementById('messages');
            const msgDiv = document.createElement('div');
            msgDiv.className = 'message system-message';
            msgDiv.textContent = text;
            messagesDiv.appendChild(msgDiv);
            messagesDiv.scrollTop = messagesDiv.scrollHeight;
        }
        
        function updateUsersList(users) {
            const list = document.getElementById('usersList');
            list.innerHTML = '';
            
            users.forEach(user => {
                if (user.username !== currentUser) {
                    const div = document.createElement('div');
                    div.className = 'user-item online';
                    div.innerHTML = `
                        <div class="user-avatar">${user.username.charAt(0).toUpperCase()}</div>
                        <span>${user.username}</span>
                    `;
                    list.appendChild(div);
                }
            });
        }
        
        function updateOnlineCount(count) {
            document.getElementById('onlineCount').textContent = `Участников: ${count}`;
        }
    </script>
</body>
</html>
"""

# === Код доступа ===
ACCESS_CODE = "12345"  # Можешь поменять на свой!

@socketio.on('login')
def handle_login(data):
    username = data['username']
    invite_code = data.get('inviteCode', '')
    
    # Проверка кода доступа
    if invite_code != ACCESS_CODE:
        emit('login_error', {'error': '❌ Неверный код доступа!'})
        return
    
    if username in users:
        emit('login_error', {'error': '❌ Это имя уже занято!'})
        return
    
    users.add(username)
    active_users[request.sid] = {
        'username': username,
        'connected_at': datetime.now()
    }
    
    # Отправляем успешный вход
    emit('login_success', {
        'username': username,
        'messages': messages[-50:],
        'users': [{'username': u} for u in users]
    })
    
    # Уведомляем всех о новом пользователе
    emit('user_joined', {
        'username': username,
        'users': [{'username': u} for u in users]
    }, broadcast=True)

@socketio.on('send_message')
def handle_message(data):
    user = active_users.get(request.sid)
    if user:
        msg_data = {
            'id': data.get('id', str(datetime.now().timestamp())),
            'username': user['username'],
            'message': data['message'],
            'time': data.get('time', datetime.now().strftime('%H:%M'))
        }
        messages.append(msg_data)
        emit('new_message', msg_data, broadcast=True)

@socketio.on('logout')
def handle_logout():
    user = active_users.get(request.sid)
    if user:
        users.discard(user['username'])
        del active_users[request.sid]
        emit('user_left', {
            'username': user['username'],
            'users': [{'username': u} for u in users]
        }, broadcast=True)

@socketio.on('disconnect')
def handle_disconnect():
    user = active_users.get(request.sid)
    if user:
        users.discard(user['username'])
        del active_users[request.sid]
        emit('user_left', {
            'username': user['username'],
            'users': [{'username': u} for u in users]
        }, broadcast=True)

@app.route('/')
def index():
    return HTML

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    socketio.run(app, host='0.0.0.0', port=port, debug=False)
else:
    # Для продакшена на Render
    pass