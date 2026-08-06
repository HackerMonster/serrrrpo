from flask import Flask, jsonify
from TikTokLive import TikTokLiveClient
from TikTokLive.events import CommentEvent
import threading
import time
import os

app = Flask(__name__)

# ТВОЙ ЮЗЕРНЕЙМ (то что после @)
USERNAME = "milana_ccc"

# Хранилище для ников
nicks = []
last_clear_time = time.time()

# Создаем клиент для подключения к чату
client = TikTokLiveClient(unique_id=USERNAME)

@client.on(CommentEvent)
async def on_comment(event: CommentEvent):
    """Функция срабатывает при каждом новом комментарии"""
    global nicks, last_clear_time
    
    # Получаем никнейм из чата
    nickname = event.user.nickname
    
    # Очищаем список раз в 60 секунд, чтобы не переполнялся
    if time.time() - last_clear_time > 60:
        nicks = []
        last_clear_time = time.time()
    
    # Добавляем ник в список, если его там нет
    if nickname and nickname not in nicks:
        nicks.append(nickname)
        print(f"📝 Новый ник из чата: {nickname}")

def start_client():
    """Запускает подключение к чату TikTok в отдельном потоке"""
    while True:
        try:
            print(f"🔄 Подключаюсь к чату @{USERNAME}...")
            client.run()
        except Exception as e:
            print(f"❌ Ошибка подключения: {e}")
            print("🔄 Переподключение через 10 секунд...")
            time.sleep(10)

# ===== API ЭНДПОИНТЫ =====

@app.route('/get_nicks', methods=['GET'])
def get_nicks():
    """Отдает список всех ников из чата"""
    return jsonify({
        "nicks": nicks,
        "count": len(nicks)
    })

@app.route('/status', methods=['GET'])
def status():
    """Проверка статуса сервера"""
    return jsonify({
        "status": "online",
        "username": USERNAME,
        "nicks_count": len(nicks),
        "last_clear": last_clear_time
    })

@app.route('/clear', methods=['POST'])
def clear_lists():
    """Очищает список ников (для ручной очистки)"""
    global nicks
    nicks = []
    return jsonify({"status": "cleared", "message": "Список ников очищен"})

@app.route('/')
def home():
    """Главная страница"""
    return """
    <h1>🎮 TikTok to Roblox Bridge</h1>
    <p>Статус: <span style="color:green">✅ Онлайн</span></p>
    <p>Юзернейм: @""" + USERNAME + """</p>
    <p>Ников в чате: <b>""" + str(len(nicks)) + """</b></p>
    <hr>
    <h3>📡 Как это работает:</h3>
    <ol>
        <li>Зритель пишет свой никнейм в чат стрима</li>
        <li>Сервер ловит этот никнейм</li>
        <li>Roblox забирает список ников по API</li>
        <li>В игре появляется персонаж с этим ником</li>
    </ol>
    <hr>
    <h3>🔗 Доступные эндпоинты:</h3>
    <ul>
        <li><b>/get_nicks</b> - получить все ники (JSON)</li>
        <li><b>/status</b> - статус сервера (JSON)</li>
        <li><b>/clear</b> - очистить список (POST)</li>
    </ul>
    <hr>
    <p>📝 Текущие ники: <b>""" + ", ".join(nicks[-10:]) + """</b></p>
    """

if __name__ == '__main__':
    # Запускаем парсер чата в отдельном потоке
    thread = threading.Thread(target=start_client)
    thread.daemon = True
    thread.start()
    
    print("🚀 Сервер запущен!")
    print(f"📡 Слушаем чат @{USERNAME}")
    print("🔗 API доступен по адресу: https://твой-сервер.onrender.com")
    
    # Запускаем веб-сервер
    port = int(os.environ.get('PORT', 10000))
    app.run(host='0.0.0.0', port=port)
