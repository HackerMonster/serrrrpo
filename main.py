from flask import Flask, jsonify, request
from TikTokLive import TikTokLiveClient
from TikTokLive.events import CommentEvent, GiftEvent, FollowEvent
import threading
import time
import os
import requests

app = Flask(__name__)

# =================================================================
#  НАСТРОЙКИ — ДВА АККАУНТА
# =================================================================

ACCOUNTS = {
    "milana_ccc": {
        "nicks": [],
        "gifts": [],
        "last_clear": time.time(),
        "client": None,
        "connected": False
    },
    "1h_game": {
        "nicks": [],
        "gifts": [],
        "last_clear": time.time(),
        "client": None,
        "connected": False
    }
}

# =================================================================
#  СОЗДАЁМ КЛИЕНТОВ
# =================================================================

def create_client(username):
    client = TikTokLiveClient(unique_id=username)
    
    @client.on(CommentEvent)
    async def on_comment(event: CommentEvent):
        nickname = event.comment
        nickname = nickname.strip()
        
        if nickname and nickname != "":
            ACCOUNTS[username]["nicks"].append(nickname)
            print(f"📝 [{username}] НОВЫЙ НИК: {nickname}")
    
    @client.on(GiftEvent)
    async def on_gift(event: GiftEvent):
        nickname = event.user.unique_id
        gift_name = event.gift.name
        repeat_count = event.repeat_count
        
        gift_type = "gift"
        if "ROSE" in gift_name.upper():
            gift_type = "rose"
        elif "POMEGRANATE" in gift_name.upper():
            gift_type = "pomegranate"
        elif "TIKTOK" in gift_name.upper():
            gift_type = "explosion"
        
        ACCOUNTS[username]["gifts"].append({
            "nickname": nickname,
            "gift": gift_name,
            "type": gift_type,
            "count": repeat_count,
            "timestamp": time.time()
        })
        
        print(f"🎁 [{username}] {nickname} отправил {gift_name} x{repeat_count}")
    
    @client.on(FollowEvent)
    async def on_follow(event: FollowEvent):
        nickname = event.user.unique_id
        ACCOUNTS[username]["gifts"].append({
            "nickname": nickname,
            "gift": "Подписка",
            "type": "subscribe",
            "count": 1,
            "timestamp": time.time()
        })
        print(f"🔔 [{username}] ПОДПИСКА! {nickname}")
    
    return client

# =================================================================
#  ЗАПУСК КЛИЕНТОВ
# =================================================================

def run_client(username):
    client = create_client(username)
    ACCOUNTS[username]["client"] = client
    while True:
        try:
            print(f"🔄 [{username}] ПОДКЛЮЧЕНИЕ...")
            ACCOUNTS[username]["connected"] = True
            client.run()
        except Exception as e:
            print(f"❌ [{username}] ОШИБКА: {e}")
            ACCOUNTS[username]["connected"] = False
            time.sleep(10)

# =================================================================
#  API ЭНДПОИНТЫ
# =================================================================

@app.route('/api_roblox/<username>', methods=['GET'])
def api_roblox(username):
    if username not in ACCOUNTS:
        return jsonify({"error": "Аккаунт не найден"}), 404
    
    data = ACCOUNTS[username]
    current_queue = data["nicks"].copy()
    data["nicks"] = []
    return jsonify({
        "nicks": current_queue,
        "count": len(current_queue),
        "username": username
    })

@app.route('/api_gifts/<username>', methods=['GET'])
def api_gifts(username):
    if username not in ACCOUNTS:
        return jsonify({"error": "Аккаунт не найден"}), 404
    
    data = ACCOUNTS[username]
    current_gifts = data["gifts"].copy()
    data["gifts"] = []
    return jsonify({
        "gifts": current_gifts,
        "count": len(current_gifts),
        "username": username
    })

@app.route('/status', methods=['GET'])
def status():
    return jsonify({
        "accounts": {
            name: {
                "status": "online" if data["connected"] else "offline",
                "nicks_queue": len(data["nicks"]),
                "gifts_queue": len(data["gifts"])
            }
            for name, data in ACCOUNTS.items()
        }
    })

@app.route('/')
def home():
    return """
    <h1>🎮 TikTok to Roblox Bridge</h1>
    <p>Аккаунты:</p>
    <ul>
        <li>📡 /api_roblox/milana_ccc → milana_ccc</li>
        <li>📡 /api_roblox/1h_game → 1h_game</li>
    </ul>
    <p>📡 /status — статус всех аккаунтов</p>
    """

# =================================================================
#  KEEP-ALIVE
# =================================================================

def keep_alive():
    url = "https://serrrrpo.onrender.com/"
    while True:
        try:
            requests.get(url, timeout=10)
            print("🏓 KEEP-ALIVE")
        except:
            pass
        time.sleep(300)

# =================================================================
#  ЗАПУСК
# =================================================================

if __name__ == '__main__':
    for username in ACCOUNTS.keys():
        thread = threading.Thread(target=run_client, args=(username,))
        thread.daemon = True
        thread.start()
        time.sleep(1)
    
    keep_alive_thread = threading.Thread(target=keep_alive)
    keep_alive_thread.daemon = True
    keep_alive_thread.start()
    
    print("=" * 60)
    print("🚀 СЕРВЕР ЗАПУЩЕН!")
    print(f"📡 milana_ccc → /api_roblox/milana_ccc")
    print(f"📡 1h_game → /api_roblox/1h_game")
    print("=" * 60)
    
    port = int(os.environ.get('PORT', 10000))
    app.run(host='0.0.0.0', port=port)
