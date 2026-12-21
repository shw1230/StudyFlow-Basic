# 在電腦執行，接收 V3 已經轉到本機的 A01 狀態。
import os
from datetime import datetime
import paho.mqtt.client as mqtt
from config import BROKER

TOPIC = "study/real/A01/status"


def read_status(text):
    """把看板的 A01 訊息轉成字典。格式不符就回傳 None。"""
    if text in ["空位", "使用中", "測不到", "已離線"]:
        return {"state": text, "seconds": ""}

    # 暫離訊息有三部分，例如「暫離 10 秒」。
    parts = text.split(" ")
    if len(parts) != 3 or parts[0] != "暫離" or parts[2] != "秒":
        return None
    try:
        left = int(parts[1])
    except ValueError:
        return None
    if 1 <= left <= 600 and str(left) == parts[1]:
        return {"state": "暫離", "seconds": left}
    return None


def save_status(data):
    """每筆狀態都加上電腦的接收時間，按日期分檔並回傳路徑。"""
    now = datetime.now()
    folder = os.path.join("data", "real", "A01")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, now.strftime("%Y-%m-%d.csv"))
    first = not os.path.exists(path) or os.path.getsize(path) == 0
    stamp = now.strftime("%Y-%m-%d %H:%M:%S")
    # 只寫入檢查過的狀態和秒數。空白代表這筆沒有倒數。
    with open(path, "a", encoding="utf-8-sig") as file:
        if first:
            file.write("接收時間,座號,狀態,剩餘秒數\n")
        file.write(f"{stamp},A01,{data['state']},{data['seconds']}\n")
    return path


def on_connect(client, userdata, flags, reason_code, properties):
    """每次連上本機 MQTT，都重新訂閱 A01。"""
    if reason_code == 0:
        client.subscribe(TOPIC, qos=0)
        print("已連上本機 MQTT，等待 A01。請保持 V3 和 ESP32 執行中。")
    else:
        print("連線被拒絕", reason_code)


def on_message(client, userdata, msg):
    """只記錄新收到的有效訊息。寫入失敗時繼續等下一筆。"""
    if msg.topic != TOPIC or msg.retain:
        return
    try:
        text = msg.payload.decode()
        data = read_status(text)
        if data is None:
            print("略過無效的 A01 訊息。")
            return
        path = save_status(data)
        print("A01", text, "已存入", path)
    except (OSError, ValueError) as error:
        print("這筆沒有寫入，請檢查格式或關閉開啟中的 CSV。", error)


if __name__ == "__main__":
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="studyflow-a01-history")
    client.on_connect = on_connect
    client.on_message = on_message
    try:
        client.connect(BROKER, 1883, keepalive=30)
        client.loop_forever()
    except KeyboardInterrupt:
        print("停止記錄 A01。")
    except (OSError, ValueError, RuntimeError) as error:
        print("請確認本機 MQTT 已啟動，再重跑這個程式。", error)
    finally:
        client.disconnect()
