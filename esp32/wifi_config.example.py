import network
import time

# 請另存為 wifi_test.py，再於私人副本填入 Wi-Fi 名稱和密碼。
# 只把私人副本存到 ESP32，請勿將它加入 Git。
SSID = ""
PASSWORD = ""

try:
    from umqtt.simple import MQTTClient
    print("MQTT 套件可以使用")
except ImportError:
    print("找不到 umqtt.simple")

station = network.WLAN(network.STA_IF)
station.active(False)
time.sleep(1)
station.active(True)

print("正在連接 Wi-Fi")
station.connect(SSID, PASSWORD)

for i in range(20):
    if station.isconnected():
        break
    time.sleep(1)

if station.isconnected():
    print("Wi-Fi 連線成功")
    print("ESP32 IP", station.ifconfig()[0])
else:
    print("Wi-Fi 連線失敗", station.status())
    station.active(False)
