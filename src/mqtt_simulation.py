# 程式16 第 24 頁的 MQTT 發布端。離線遺囑與 retained 訊息是期末專題加分項目。
import json
import time
import paho.mqtt.client as mqtt
from config import BROKER, SIMULATION_COUNT, INTERVAL_SECONDS
from simulation import create_seats, summarize, advance


def send_round(client, seats, minute):
    """先送每一席的資料，再送總數，回傳這一輪的統計。"""
    for seat in seats:
        name = seat["seat"]
        seat["source"] = "sim"
        seat["minute"] = minute
        text = json.dumps(seat, ensure_ascii=False)
        client.publish(f"study/sim/{name}/status", text, qos=1)

    counts = summarize(seats)
    counts["source"] = "sim"
    counts["minute"] = minute
    client.publish("study/sim/summary", json.dumps(counts), qos=1)
    return counts


def main():
    """每隔幾秒發布一輪，按 Ctrl+C 停止。"""
    seats = create_seats(SIMULATION_COUNT)
    if not seats:
        print("模擬已關閉。")
        return

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="studyflow-sim")
    # 期末加分項目。突然中斷時，由伺服器代為送出離線通知。
    client.will_set("study/sim/online", "offline", qos=1, retain=True)
    try:
        client.connect(BROKER, 1883, keepalive=15)
        client.loop_start()
        client.publish("study/sim/online", "online", qos=1, retain=True)
        minute = 0
        while True:
            counts = send_round(client, seats, minute)
            print(f"第 {minute} 分鐘 | 空位 {counts['available']} | "
                  f"使用中 {counts['occupied']} | 暫離 {counts['away']}")
            time.sleep(INTERVAL_SECONDS)
            advance(seats)
            minute = minute + 1
    except KeyboardInterrupt:
        client.publish("study/sim/online", "offline", qos=1, retain=True)
        print("已停止模擬。")
    except (OSError, RuntimeError, ValueError) as error:
        print("請確認 MQTT 服務已啟動。", error)
    finally:
        client.disconnect()
        client.loop_stop()


if __name__ == "__main__":
    main()
