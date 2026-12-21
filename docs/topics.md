# StudyFlow V3 的 MQTT 通訊

A01 是超音波感測座位。ESP32 經 Wi-Fi 連到公開示範服務。Node-RED 先比對主題、保留旗標與文字格式，再將符合規則的訊息轉到電腦上的 Mosquitto。本機看板及記錄程式各自訂閱。A02 到 A20 則由電腦模擬，直接使用本機 MQTT。

## 主題規劃

下表的 QoS 和 Retain 是發布端設定。`YOUR_GROUP` 是公開原始碼中的範例代號。私人執行版本與 V3 的接收節點要使用相同代號。

| Broker 與 Topic | 發布端 → 訂閱端 | 內容範例 | QoS | Retain |
|---|---|---|---|---|
| EMQX · `studyflow/YOUR_GROUP/A01/status` | ESP32 → Node-RED | `暫離 10 秒` | 0 | 否 |
| 本機 · `study/real/A01/status` | Node-RED 轉發 → 看板、a01_history.py | `使用中` | 0 | 否 |
| 本機 · `study/sim/A02/status` 至 `study/sim/A20/status` | mqtt_simulation.py → 看板 | `{"seat":"A02","state":"空位","remaining_minutes":0,"source":"sim","minute":6}` | 1 | 否 |
| 本機 · `study/sim/summary` | mqtt_simulation.py → 看板、history.py | `{"total":19,"available":4,"occupied":12,"away":3,"source":"sim","minute":6}` | 1 | 否 |
| 本機 · `study/sim/online` | mqtt_simulation.py → 看板、history.py | `online` 或 `offline` | 1 | 是 |

本機 MQTT 為 `127.0.0.1:1883`，EMQX 示範服務為 `broker.emqx.io:1883`，Node-RED 介面使用 1880。看板用 `study/sim/+/status` 同時訂閱 19 席。A01 暫離使用實際秒數，模擬席使用模擬分鐘，每 5 秒推進 1 分鐘。

## 選擇與斷線處理

- A01 的穩定狀態約每秒送一次。QoS 0 省去回覆確認，偶爾漏一筆可等下一筆。座位訊息不保留，避免重開看板後把上輪座位當成現在的狀態。
- 模擬資料每 5 秒更新一次。QoS 1 有送達確認，允許重複。history.py 會略過連續相同的統計。只有模擬上線狀態保留，方便稍後啟動的程式掌握連線狀態。異常中斷時由本機 Broker 發送遺囑 offline。
- A01 超音波沒有有效回音時，燈熄滅並回報「測不到」。收到狀態後若 8 秒沒有新訊息，V3 顯示「訊號逾時」。正常結束能送出「已離線」。模擬區另有 15 秒逾時，兩區各自判斷。
- MQTT 連不上時 ESP32 會嘗試重連。若 Wi-Fi 啟動失敗，請確認網路後以 F5 重跑。電腦初次連線失敗時先啟動本機 Broker，再執行記錄程式。中斷期間不補資料。
- 公開示範服務不提供本專案所需的身分驗證與隱私保證。只適合用書本做展示，勿上傳帳密、個資或位置。原始距離留在 Thonny，可在本機另外匯入。
