# 程式16 第 23 頁的 MQTT 訂閱端，加入期末要求的寫檔及例外處理。
import os
import json
from datetime import datetime
import paho.mqtt.client as mqtt
from config import BROKER

# 記住上一筆，避免同一筆統計連續存兩次。
memory = {"last": None}


def valid_counts(data):
    """驗證模擬分鐘和座位數，回傳 True 或 False。"""
    if type(data) != dict or "source" not in data or data["source"] != "sim":
        return False
    for key in ["minute", "total", "available", "occupied", "away"]:
        if key not in data or type(data[key]) != int or data[key] < 0:
            return False
    total = data["available"] + data["occupied"] + data["away"]
    return total == data["total"] and total > 0


def save_row(data):
    """每一天使用一個 CSV 檔案，回傳存檔位置。"""
    now = datetime.now()
    folder = os.path.join("data", "sim", now.strftime("%Y"), now.strftime("%m"))
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, now.strftime("%Y-%m-%d.csv"))

    # 欄位只有時間和整數，欄位內不會有逗號。
    stamp = now.strftime("%Y-%m-%d %H:%M:%S")
    row = f"{stamp},{data['minute']},{data['total']},"
    row = row + f"{data['available']},{data['occupied']},{data['away']}"
    new_file = not os.path.exists(path)
    with open(path, "a", encoding="utf-8-sig") as file:
        if new_file:
            file.write("接收時間,模擬分鐘,總席數,空位,使用中,暫離\n")
        file.write(row + "\n")
    return path


def on_connect(client, userdata, flags, reason_code, properties):
    """連線成功後訂閱上線狀態和座位統計。"""
    if reason_code == 0:
        client.subscribe("study/sim/online", qos=1)
        client.subscribe("study/sim/summary", qos=1)
        print("已連線，等待座位統計。")
    else:
        print("連線失敗", reason_code)


def on_message(client, userdata, msg):
    """收到訊息後，先確認內容再存檔。"""
    if msg.topic == "study/sim/online":
        memory["last"] = None
        return
    if msg.retain:
        return  # 不重複記錄伺服器保留的舊統計。
    try:
        data = json.loads(msg.payload.decode())
        if not valid_counts(data):
            print("座位資料有誤，略過這一筆。")
            return
        if data == memory["last"]:
            return
        path = save_row(data)
        memory["last"] = data
        print(f"第 {data['minute']} 分鐘，空位 {data['available']} 席，存入 {path}")
    except (OSError, ValueError) as error:
        print("這筆沒有寫入。", error)


if __name__ == "__main__":
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="studyflow-history")
    client.on_connect = on_connect
    client.on_message = on_message
    try:
        client.connect(BROKER, 1883, keepalive=60)
        client.loop_forever()
    except KeyboardInterrupt:
        print("停止記錄。")
    except (OSError, ValueError, RuntimeError) as error:
        print("請檢查 MQTT 服務。", error)
