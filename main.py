from flask import Flask, jsonify, request
from TikTokLive import TikTokLiveClient
from TikTokLive.events import CommentEvent
import threading
import time
import os
import json

app = Flask(__name__)

# ===== НАСТРОЙКИ =====
USERNAME = "milana_ccc"  # ТВОЙ ЮЗЕРНЕЙМ
STORED_NICKS = []  # ХРАНИЛИЩЕ НИКОВ
STORED_AVATARS = []  # ХРАНИЛИЩЕ АВАТАРОВ (ДЛЯ РАСШИРЕНИЯ)
last_clear_time = time.time()
is_connected = False

# ===== СОЗДАЕМ КЛИЕНТ TIKTOK =====
client = TikTokLiveClient(unique_id=USERNAME)

@client.on(CommentEvent)
async def on_comment(event: CommentEvent):
    """ФУНКЦИЯ СРАБАТЫВАЕТ ПРИ КАЖДОМ НОВОМ КОММЕНТАРИИ"""
    global STORED_NICKS, last_clear_time
    
    nickname = event.user.nickname
    
    # ОЧИЩАЕМ СПИСОК РАЗ В 60 СЕКУНД
    if time.time() - last_clear_time > 60:
        STORED_NICKS = []
        last_clear_time = time.time()
    
    # ДОБАВЛЯЕМ НИК В СПИСОК, ЕСЛИ ЕГО ТАМ НЕТ
    if nickname and nickname not in STORED_NICKS:
        STORED_NICKS.append(nickname)
        print(f"📝 НОВЫЙ НИК ИЗ ЧАТА: {nickname}")

def start_tiktok_client():
    """ЗАПУСКАЕТ ПОДКЛЮЧЕНИЕ К TIKTOK В ОТДЕЛЬНОМ ПОТОКЕ"""
    global is_connected
    while True:
        try:
            print(f"🔄 ПОДКЛЮЧАЮСЬ К ЧАТУ @{USERNAME}...")
            is_connected = True
            client.run()
        except Exception as e:
            print(f"❌ ОШИБКА ПОДКЛЮЧЕНИЯ: {e}")
            is_connected = False
            print("🔄 ПЕРЕПОДКЛЮЧЕНИЕ ЧЕРЕЗ 10 СЕКУНД...")
            time.sleep(10)

# ===== API ЭНДПОИНТЫ =====

@app.route('/api_roblox', methods=['GET', 'POST'])
def api_roblox():
    """ОСНОВНОЙ API ДЛЯ ROBLOX"""
    global STORED_NICKS
    
    if request.method == 'POST':
        # ЕСЛИ ПРИХОДИТ POST - ОБРАБАТЫВАЕМ ДАННЫЕ ОТ ROBLOX
        try:
            data = request.get_json()
            if data and data.get('action') == 'clear':
                STORED_NICKS = []
                return jsonify({
                    "status": "success",
                    "message": "Список ников очищен"
                })
        except:
            pass
    
    # GET - ВОЗВРАЩАЕМ СПИСОК НИКОВ
    return jsonify({
        "nicks": STORED_NICKS,
        "count": len(STORED_NICKS),
        "status": "online",
        "username": USERNAME,
        "connected": is_connected
    })

@app.route('/api_roblox/status', methods=['GET'])
def api_status():
    """СТАТУС API"""
    return jsonify({
        "status": "online" if is_connected else "offline",
        "username": USERNAME,
        "nicks_count": len(STORED_NICKS),
        "last_clear": last_clear_time,
        "connected_since": "active" if is_connected else "inactive"
    })

@app.route('/api_roblox/clear', methods=['POST'])
def api_clear():
    """ОЧИСТКА СПИСКА НИКОВ"""
    global STORED_NICKS
    STORED_NICKS = []
    return jsonify({
        "status": "success",
        "message": "Список ников очищен",
        "nicks": STORED_NICKS
    })

@app.route('/api_roblox/add', methods=['POST'])
def api_add():
    """ДОБАВЛЕНИЕ НИКА ВРУЧНУЮ (ДЛЯ ТЕСТОВ)"""
    global STORED_NICKS
    try:
        data = request.get_json()
        if data and data.get('nickname'):
            nickname = data.get('nickname')
            if nickname not in STORED_NICKS:
                STORED_NICKS.append(nickname)
                return jsonify({
                    "status": "success",
                    "message": f"Ник {nickname} добавлен",
                    "nicks": STORED_NICKS
                })
            else:
                return jsonify({
                    "status": "error",
                    "message": f"Ник {nickname} уже существует"
                })
    except:
        return jsonify({
            "status": "error",
            "message": "Неверный формат данных"
        })

@app.route('/api_roblox/test', methods=['GET'])
def api_test():
    """ТЕСТОВЫЙ ЭНДПОИНТ"""
    return jsonify({
        "status": "success",
        "message": "API работает!",
        "endpoints": [
            "/api_roblox - GET (получить ники), POST (очистить)",
            "/api_roblox/status - GET (статус)",
            "/api_roblox/clear - POST (очистить)",
            "/api_roblox/add - POST (добавить ник)",
            "/api_roblox/test - GET (тест)"
        ]
    })

@app.route('/')
def home():
    """ГЛАВНАЯ СТРАНИЦА"""
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>TikTok to Roblox Bridge</title>
        <style>
            body { font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; background: #f5f5f5; }
            .card { background: white; padding: 20px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); margin-bottom: 20px; }
            h1 { color: #333; }
            .status { color: """ + ("green" if is_connected else "red") + """; font-weight: bold; }
            .endpoint { background: #e8e8e8; padding: 10px; border-radius: 5px; margin: 5px 0; font-family: monospace; }
            .badge { display: inline-block; background: #007bff; color: white; padding: 2px 10px; border-radius: 12px; font-size: 12px; }
            ul { list-style: none; padding: 0; }
            li { margin: 5px 0; }
        </style>
    </head>
    <body>
        <div class="card">
            <h1>🎮 TikTok to Roblox Bridge</h1>
            <p>Статус: <span class="status">""" + ("✅ ОНЛАЙН" if is_connected else "❌ ОФФЛАЙН") + """</span></p>
            <p>Юзернейм: <b>@""" + USERNAME + """</b></p>
            <p>Ников в чате: <b>""" + str(len(STORED_NICKS)) + """</b></p>
        </div>
        
        <div class="card">
            <h3>📡 ДОСТУПНЫЕ ЭНДПОИНТЫ:</h3>
            <ul>
                <li><span class="badge">GET</span> <b>/api_roblox</b> - получить все ники</li>
                <li><span class="badge">POST</span> <b>/api_roblox</b> - очистить список ({"action": "clear"})</li>
                <li><span class="badge">GET</span> <b>/api_roblox/status</b> - статус сервера</li>
                <li><span class="badge">POST</span> <b>/api_roblox/clear</b> - очистить список</li>
                <li><span class="badge">POST</span> <b>/api_roblox/add</b> - добавить ник ({"nickname": "имя"})</li>
                <li><span class="badge">GET</span> <b>/api_roblox/test</b> - тестовый эндпоинт</li>
            </ul>
        </div>
        
        <div class="card">
            <h3>📝 ТЕКУЩИЕ НИКИ:</h3>
            <p>""" + (", ".join(STORED_NICKS[-10:]) if STORED_NICKS else "Нет ников") + """</p>
        </div>
        
        <div class="card">
            <h3>📋 КАК ЭТО РАБОТАЕТ:</h3>
            <ol>
                <li>Зритель пишет свой никнейм в чат стрима</li>
                <li>Сервер ловит этот никнейм через TikTok API</li>
                <li>Roblox забирает список ников по <b>/api_roblox</b></li>
                <li>В игре появляется персонаж с этим ником</li>
            </ol>
        </div>
    </body>
    </html>
    """

# ===== ЗАПУСК СЕРВЕРА =====
if __name__ == '__main__':
    # ЗАПУСКАЕМ ПАРСЕР ЧАТА В ОТДЕЛЬНОМ ПОТОКЕ
    thread = threading.Thread(target=start_tiktok_client)
    thread.daemon = True
    thread.start()
    
    print("=" * 60)
    print("🚀 СЕРВЕР ЗАПУЩЕН!")
    print(f"📡 СЛУШАЕМ ЧАТ @{USERNAME}")
    print(f"🔗 API ДОСТУПЕН ПО АДРЕСУ: https://твой-сервер.onrender.com")
    print(f"📡 ОСНОВНОЙ ЭНДПОИНТ: /api_roblox")
    print("=" * 60)
    
    # ЗАПУСКАЕМ ВЕБ-СЕРВЕР
    port = int(os.environ.get('PORT', 10000))
    app.run(host='0.0.0.0', port=port)
