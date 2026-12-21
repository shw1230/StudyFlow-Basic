# 選用。把 Thonny 顯示的實測距離存到電腦，不經過公開 MQTT。
import os
from datetime import datetime
from a01_history import read_status


def read_distance(line):
    """從一行 Thonny 輸出取出公分數和狀態。無有效距離就回傳 None。"""
    # 可讀取「A01 6.1 cm 使用中」及「A01 6.1 cm｜使用中｜紅燈」。
    fields = line.replace("｜", " ").split()
    if len(fields) < 4 or fields[0] != "A01" or fields[2] != "cm":
        return None
    try:
        cm = float(fields[1])
    except ValueError:
        return None
    if not 2 <= cm <= 400:
        return None

    if fields[3] in ["使用中", "空位", "確認中"]:
        return [cm, fields[3], ""]
    if fields[3] == "暫離":
        text = " ".join(fields[3:]).replace("暫離 剩餘 ", "暫離 ")
        data = read_status(text)
        if data is not None:
            return [cm, data["state"], data["seconds"]]
    return None


def save_distances(rows):
    """將這一批讀值另存新檔，檔名使用匯入時間。"""
    folder = os.path.join("data", "real", "A01", "distance")
    os.makedirs(folder, exist_ok=True)
    name = datetime.now().strftime("%Y%m%d_%H%M%S_%f.csv")
    path = os.path.join(folder, name)
    with open(path, "x", encoding="utf-8-sig") as file:
        file.write("序號,座號,距離公分,狀態,剩餘秒數\n")
        for i in range(len(rows)):
            cm, state, left = rows[i]
            file.write(f"{i+1},A01,{cm:.1f},{state},{left}\n")
    return path


def main():
    """接收使用者貼上的讀值。輸入空行時儲存。"""
    print("請從 Thonny 複製 A01 的距離紀錄，在這裡貼上。")
    print("每行一筆，最後在空白行按 Enter 存檔。")
    rows = []
    while True:
        try:
            line = input().strip()
        except (EOFError, KeyboardInterrupt):
            break
        if line == "":
            break
        row = read_distance(line)
        if row is None:
            print("這一行沒有有效的 A01 距離，已略過。")
        else:
            rows.append(row)
    if rows:
        try:
            path = save_distances(rows)
            print(f"已將 {len(rows)} 筆距離存入 {path}")
        except OSError as error:
            print("無法儲存，請檢查資料夾權限。", error)
    else:
        print("沒有有效距離，未建立檔案。")


if __name__ == "__main__":
    main()
