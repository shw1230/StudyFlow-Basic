# StudyFlow 智慧自習座位管理系統

用兩顆超音波感測器判斷一個自習座位是否有人，離席時先保留座位，再把狀態同步到桌上的燈和網頁看板。

## 1. 為什麼想做這個專題

我去圖書館自習時，有時候繞了一圈才發現沒有空位。另一個麻煩是，看到一張空椅子，很難知道原本坐在那裡的人是離開了，還是去裝水。

所以我把座位分成「空位」、「使用中」和「暫離」。如果人很快回來，座位會恢復使用中。等到保留時間結束還沒回來，看板才會顯示空位。

目前做出 **1 個實體座位 A01**。另外 **19 個座位 A02 至 A20** 由 Python 模擬，用來觀察多個座位同時變動時的看板和統計。

## 2. 硬體與接線

| 材料 | 數量 | 用途 |
|---|---:|---|
| ESP-32S 38 腳開發板 | 1 塊 | 執行 MicroPython，接收感測訊號並控制燈號 |
| HC-SR04 | 2 顆 | 輪流量測同一個座位 |
| 共陰極四腳 RGB LED | 1 顆 | 紅燈代表使用中，藍燈代表暫離，綠燈代表空位 |
| 300 Ω 電阻 | 3 顆 | 每個 LED 色腳各串接一顆 |
| 5.1 kΩ、7.5 kΩ、10 kΩ、12 kΩ 電阻 | 各 1 顆 | 分別組成兩路 ECHO 分壓電路 |
| 麵包板、Micro USB 傳輸線 | 各 1 | 固定零件、供電及傳輸程式 |
| 杜邦線 | 公對母、公對公各 8 條 | 依麵包板接線表計算 |

**換線前先拔掉 USB。** 兩顆感測器使用 5 V，與開發板共地。ESP32 的 GPIO 使用 3.3 V 訊號，兩條 ECHO 都要先分壓。

| 零件 | ESP32 接腳 | 接法 |
|---|---|---|
| 第一顆 HC-SR04 | TRIG 接 GPIO 18，ECHO 接 GPIO 32 | ECHO 經 5.1 kΩ 到 GPIO 32，同一接點再經 7.5 kΩ 接地 |
| 第二顆 HC-SR04 | TRIG 接 GPIO 26，ECHO 接 GPIO 27 | ECHO 經 10 kΩ 到 GPIO 27，同一接點再經 12 kΩ 接地 |
| RGB LED | 紅 GPIO 23、綠 GPIO 22、藍 GPIO 21 | 三色各串接 300 Ω，共陰極接 GND |

[麵包板孔位與分壓計算](docs/A01_Hardware.md) · [接線對照圖](docs/A01_Wiring.png)

## 3. 系統架構與硬體爆炸圖

![圖 1　StudyFlow 座位偵測與資料傳輸架構](docs/StudyFlow_Architecture.png)

A01 透過 Wi-Fi 將座位狀態送到公開 EMQX。電腦上的 Node-RED 檢查訊息後，轉送到本機 Mosquitto。只要兩端能連上同一個公開服務，就可以使用不同的網路。模擬座位直接送到本機 Mosquitto。

![圖 2　A01 硬體爆炸圖](docs/A01_Hardware.png)

## 4. 怎麼判斷座位狀態

第一顆讀完後等 100 毫秒再讀第二顆，減少兩顆同時發出超音波的干擾。約每半秒測一輪，連續兩輪判斷一致才確認狀態。

| 量測結果 | 座位反應 |
|---|---|
| 其中一顆量到有效距離在 22 公分以內 | 顯示使用中。若正在暫離，取消倒數 |
| 原本有人，兩顆都量到超過 22 公分 | 進入暫離，開始倒數 10 秒 |
| 倒數結束，兩顆仍然都遠 | 恢復空位 |
| 沒有近距離讀值，且至少一顆測不到 | 顯示測不到，燈熄滅。若暫離中斷，恢復後仍符合暫離條件就重新倒數 |

**錄影展示的時間設定**

A01 用實際秒數倒數，方便在影片中看完一次離席和釋出。模擬區每 5 秒前進 1 個模擬分鐘，暫離保留 10 個模擬分鐘。正式使用的時間和距離門檻仍要依場地測試。

## 5. MQTT 通訊

公開端是 `broker.emqx.io:1883`，本機端是 `127.0.0.1:1883`。表內的 `YOUR_GROUP` 是範例代號。

| Topic | 發布端 → 訂閱端 | 訊息範例 | QoS | Retain |
|---|---|---|---:|---|
| `studyflow/YOUR_GROUP/A01/status` | ESP32 → Node-RED | `暫離 10 秒` | 0 | 否 |
| `study/real/A01/status` | Node-RED → 看板、實體紀錄程式 | `使用中` | 0 | 否 |
| `study/sim/A02/status` 至 `study/sim/A20/status` | Python → 看板 | `{"seat":"A02","state":"空位","remaining_minutes":0,"source":"sim","minute":6}` | 1 | 否 |
| `study/sim/summary` | Python → 看板、模擬紀錄程式 | `{"total":19,"available":4,"occupied":12,"away":3,"source":"sim","minute":6}` | 1 | 否 |
| `study/sim/online` | Python 或本機 Broker → 看板、模擬紀錄程式 | `online` 或 `offline` | 1 | 是 |

A01 的狀態改變就傳送，維持相同時約每秒更新。使用 QoS 0，漏掉一筆時可等下一次更新。模擬區更新較慢，用 QoS 1 確認送達，紀錄程式會略過連續重複的統計。只保留模擬區的連線狀態，避免把舊座位訊息顯示成現在的狀態。

[主題、離線遺囑與逾時處理](docs/topics.md)

## 6. 安裝與執行

在 VS Code 開啟包含 `pyproject.toml` 和 `uv.lock` 的專案根目錄。以下指令使用 Windows PowerShell。電腦端需要 Python 3.11 以上及 uv。

### 先試一個座位

```powershell
uv sync
uv run src/main.py
```

依序輸入 1、2、直接按 Enter、3、4，觀察 A02 入座、暫離、保留時間減少、回來和離開。輸入 Q 結束。這一步可單獨執行，不需要開發板。

### 啟動本機 MQTT 和看板

1. 開啟 Docker Desktop。已有 `studyflow-mqtt` 容器時，若已停止，執行 `docker start studyflow-mqtt`。已有本機 MQTT 服務在使用 1883 時可直接沿用。
2. 全新環境才需要建立容器。在專案根目錄執行下方兩行。設定檔供單機示範使用，只把連接埠開在本機。

```powershell
$conf = (Resolve-Path .\node-red\mosquitto.conf).Path
docker run -d --name studyflow-mqtt -p 127.0.0.1:1883:1883 --mount "type=bind,source=$conf,target=/mosquitto/config/mosquitto.conf,readonly" eclipse-mosquitto:2
```

3. 在同一台電腦啟動 Node-RED。新環境請安裝 Node.js 和 Node-RED，在「管理節點」中安裝 `node-red-dashboard` 3.x。本流程用此版本的介面元件。
4. 開啟 [Node-RED 編輯器](http://127.0.0.1:1880/)。在 [flow.json](node-red/flow.json) 的私人副本內，把 `YOUR_GROUP` 換成自訂英數代號。由右上選單匯入該副本並部署。若原本已部署「StudyFlow 座位看板 V3」，請直接沿用。`StudyFlow_V3.json` 是同一版流程，不要重複匯入。
5. 開啟 [Dashboard](http://127.0.0.1:1880/ui/)，選「StudyFlow 座位看板 V3」。另開終端機執行 `uv run src/mqtt_simulation.py`。此時 A02 至 A20 就會更新，沒有接板子也能觀察 19 席。

### 加入實體座位 A01

1. 用 Thonny 選擇 MicroPython（ESP32）。開發板需有 `umqtt.simple`。先執行 [A01_Dual_Test.py](esp32/A01_Dual_Test.py)，用書本分別靠近兩顆感測器，確認兩邊的距離都會改變。按 Ctrl+C 停止。
2. 將 [wifi_config.example.py](esp32/wifi_config.example.py) 另存為 `wifi_test.py`，只在私人副本填入 Wi-Fi 名稱和密碼，存到 ESP32 根目錄。若板上早已有可用的 `wifi_test.py`，直接沿用。
3. 在 [A01_Live.py](esp32/A01_Live.py) 的私人副本把 `GROUP` 設成與看板相同的代號，按 F5。手靠近任一顆時，確認 A01 顯示使用中。兩顆前方的遮擋物都移開後，觀察暫離倒數和空位。
4. 私人副本請留在開發板或專案外。不要將密碼、使用中的群組代號或私人流程上傳到 GitHub。

### 紀錄與分析

需要同時執行的程式請各開一個終端機，持續執行的程式用 Ctrl+C 停止。

| 指令 | 用途 |
|---|---|
| `uv run src/a01_history.py` | 將 A01 接收時間、座號、狀態和剩餘秒數寫入 `data/real/A01/` |
| `uv run src/a01_distance.py` | 貼上 Thonny 的 A01 距離紀錄，再輸入空行，另存距離 CSV |
| `uv run src/history.py` | 將模擬區的統計按年、月、日期存到 `data/sim/` |
| `uv run src/analysis.py` | 讀取最新的模擬 CSV，計算平均空位、占用率和忙閒時段，輸出 `data/trend.png` |
| `uv run src/test_seat.py` | 檢查單席狀態切換及多席加總 |
| `uv run src/test_a01_history.py` | 檢查 A01 狀態、倒數範圍和距離格式 |

分析程式的 `find_csv` 從 `data/sim` 開始，依序進入年、月兩層資料夾。到第 2 層時只收集 CSV 檔名，遞迴在此停止。占用率把暫離也算進去，因為這些座位還不能給其他人使用。

[測試案例與實際結果](docs/tests.md) · [ESP32 接線和量測紀錄](esp32/README.md)

## 7. 已知問題與未來工作

- 測試時曾發生手靠近、距離卻一直停在約 80 公分的情況。檢查後發現有一條線鬆脫，插回去後讀值才跟著移動。之後遇到相同情況，先看兩顆的原始距離，再檢查接線。
- 超音波只能量到物體距離。書包、椅背或不同坐姿都可能影響判斷。下一步是固定感測器位置，分別測空椅、有人和只放書包三種情形，再調整門檻。
- Wi-Fi 啟動失敗時仍可看本機燈號。檢查熱點後按 F5 重跑。MQTT 傳送失敗時程式會再嘗試連線。看板收到過資料後，A01 約 8 秒未更新會顯示訊號逾時，模擬區約 15 秒未更新會清空顯示。斷線期間不會補登紀錄。
- 公開 MQTT 主題可能被其他人讀取或冒發。目前只做桌面展示，感測距離留在本機。若要在圖書館使用，還需要有權限控管的通訊服務，並與管理人員確認保留時間。

## 8. 參考資料與 AI 使用說明

- 課堂資料包括《程式期末專題》、ESP32 講義、程式 11 的檔案操作、程式 16 的 MQTT 發布與訂閱範例，以及第 10 週的遞迴練習。
- ChatGPT 協助整理接線方式、撰寫與修改 Python 和 MicroPython 程式、建立 Node-RED 流程、設計測試案例，以及製作圖表和文件。
- 我實際接線、分別測試兩顆感測器、排查鬆脫的跳線，並用 Thonny、Node-RED 和匯出的 CSV 核對入座、暫離、回來和倒數結束的結果。測試表有區分實體操作與軟體模擬。
