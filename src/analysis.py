# 程式11 第 35 頁的 os 路徑操作，搭配第 10 週的遞迴。圖表是期末專題加分項目。
import os
import matplotlib.pyplot as plt


def find_csv(folder, level):
    """從第 0 層開始，依序找年、月。到第 2 層只找 CSV，不再往下。"""
    files = []
    for name in os.listdir(folder):
        path = os.path.join(folder, name)
        if level == 2:
            if name.endswith(".csv"):
                files.append(path)
        elif name.isdigit():
            files.extend(find_csv(path, level + 1))
    return files


def read_rows(path):
    """讀取系統寫出的固定六欄，忽略不完整的資料。"""
    rows = []
    with open(path, encoding="utf-8-sig") as file:
        for line in file:
            if line.startswith("接收時間"):
                continue
            fields = line.split(",")
            if len(fields) != 6:
                continue
            try:
                minute = int(fields[1])
                total = int(fields[2])
                free = int(fields[3])
                used = int(fields[4])
                away = int(fields[5])
                if total > 0 and min(minute, free, used, away) >= 0:
                    if free + used + away == total:
                        rows.append([minute, total, free, used, away])
            except ValueError:
                print("略過一筆格式錯誤的紀錄。")
    return rows


def show_stats(rows):
    """算平均值，找空位最少及最多的模擬分鐘，畫出三條折線。"""
    minutes = []
    free = []
    used = []
    away = []
    rates = []
    for minute, total, available, occupied, reserved in rows:
        minutes.append(minute)
        free.append(available)
        used.append(occupied)
        away.append(reserved)
        rates.append((occupied + reserved) / total * 100)

    busy = free.index(min(free))
    quiet = free.index(max(free))
    print(f"有效紀錄 {len(rows)} 筆")
    print(f"平均空位 {sum(free) / len(free):.2f} 席")
    print(f"平均占用率 {sum(rates) / len(rates):.2f}%")
    print(f"最擁擠｜第 {minutes[busy]} 分鐘，空位 {free[busy]} 席")
    print(f"最空閒｜第 {minutes[quiet]} 分鐘，空位 {free[quiet]} 席")

    # 同一天重開模擬會從第 0 分鐘重算，橫軸改用紀錄順序。
    x = range(1, len(rows) + 1)
    plt.plot(x, free, ".-", label="Available")
    plt.plot(x, used, ".-", label="In use")
    plt.plot(x, away, ".-", label="Away")
    plt.title("StudyFlow")
    plt.xlabel("Record number")
    plt.ylabel("Seats")
    plt.legend()
    plt.grid()
    plt.savefig("data/trend.png")
    print("圖表已存到 data/trend.png")
    plt.show()


if __name__ == "__main__":
    try:
        files = find_csv("data/sim", 0)
        files.sort()
        if files:
            print("讀取", files[-1])
            rows = read_rows(files[-1])
            if rows:
                show_stats(rows)
            else:
                print("最新的 CSV 沒有有效紀錄。")
        else:
            print("目前還沒有 CSV 紀錄。")
    except FileNotFoundError:
        print("尚無紀錄，請先執行 history.py 和 mqtt_simulation.py。")
    except (OSError, ValueError) as error:
        print("讀取紀錄或儲存圖表時發生錯誤。", error)
