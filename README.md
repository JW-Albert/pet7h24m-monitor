# pet7h24m-monitor

以乙太網路讀取泓格（ICP DAS）PET-7H24M 的類比輸入，在瀏覽器顯示即時訊號，並存成 CSV 檔或寫入
MySQL/MariaDB。

## 為什麼做

PET-7H24M 透過廠商的 HSDAQ 函式庫取得資料，程式必須持續取走緩衝區內的樣本，否則緩衝區會溢位並停止掃描。
本專案把讀取、存檔、上傳資料庫和網頁顯示放在不同的執行緒，彼此以佇列相接，寫檔或資料庫變慢時不會直接拖住讀取。
操作都在瀏覽器完成，採集主機不需要接螢幕。

## 驗證狀態

**尚未驗證。** 本 repo 沒有實機測試紀錄，也沒有自動化測試。

## 快速開始

只能在 **ARM64 的 Linux**（`uname -m` 顯示 `aarch64`）執行，因為程式只會載入 ARM64 版的 `libhsdaq.so`。
沒有模擬模式；在其他平台上，程式啟動時載入函式庫失敗就會結束。

```bash
git clone https://github.com/JW-Albert/pet7h24m-monitor.git && cd pet7h24m-monitor
python3 -m venv venv && source venv/bin/activate
pip install -r src/requirements.txt
nano API/PET-7H24M.ini                  # 把 device_ip 改成設備的 IP
python src/main.py --port 8080
```

開啟 `http://localhost:8080/`，輸入標籤並選擇儲存方式（CSV、SQL 至少一項）後開始採集。CSV 檔會出現在
`output/PET-7H24M/<時間>_<標籤>/`。

## 硬體

| 項目 | 說明 |
|---|---|
| 設備 | 泓格 PET-7H24M，類比輸入 AI0 至 AI3 |
| 連接方式 | 乙太網路，採集主機必須能連到設備的 IP |
| 介面 | 廠商的 HSDAQ 函式庫（`libhsdaq.so`，ARM64） |
| 取樣率 | 預設 20,000 Hz，設定檔註解的建議值為 10,000、20,000、50,000、128,000 Hz |

## 系統架構

```mermaid
flowchart LR
    H["PET-7H24M"] -->|乙太網路，HSDAQ| R["讀取執行緒"]
    R --> C["收集執行緒"]
    C -->|每 25 個樣本取 1 個| W["網頁佇列"] --> B["瀏覽器圖表"]
    C --> Q1["CSV 佇列"] --> F["CSV 檔"]
    C --> Q2["SQL 佇列"] --> T["暫存檔"] --> D["MySQL / MariaDB"]
```

Flask 伺服器與所有執行緒都在同一個程序中，只有圖表的資料會減少點數。詳見
[docs/architecture.md](docs/architecture.md)。

| 路徑 | 內容 |
|---|---|
| `src/main.py` | 網頁伺服器、佇列與分檔 |
| `src/pet7h24m.py` | 呼叫 HSDAQ 函式庫讀取設備 |
| `src/csv_writer.py`、`src/sql_uploader.py` | 儲存 |
| `API/` | 設定檔（INI） |
| `docs/` | 說明文件，以及廠商手冊與 SDK 範例 |

## 設計決策

- **每個用途各有一個佇列。** 資料庫變慢不會延誤 CSV 或圖表。代價是使用較多記憶體，而且佇列滿了會丟棄資料。
- **SQL 資料先寫入暫存檔再上傳。** 上傳失敗時檔案仍會保留。代價是資料要等一個上傳間隔才會進資料庫。
- **圖表每 25 個樣本只取 1 個。** 這樣瀏覽器才不會變慢。代價是沒有先濾波，圖表會有混疊，分析時請使用 CSV 檔。

## 限制

會影響資料正確性的項目：

- **圖表固定以 2 個通道解讀資料。** 預設設定啟用 4 個通道，此時圖表的曲線不正確；CSV 會使用實際的通道數。
- **請從 AI0 開始連續啟用通道。** 程式只把「啟用的通道數」交給函式庫，沒有指定是哪幾個。例如只啟用 AI0 和 AI2 時，
  讀到的很可能是前兩個通道。這是由程式碼推論，尚未在設備上確認。
- **停止採集時會遺失最後一小段資料。** 讀取佇列會直接清空，而且不會等待寫入執行緒處理完畢。
- 如果某個區塊剛好在檔案結尾結束，它會同時寫入該檔和下一個檔案。
- 佇列滿了會遺失樣本：讀取佇列為 1,000 個區塊，丟棄最舊的；CSV 與 SQL 佇列各 50,000 個區塊，丟棄最新的。

其他限制：

- 緩衝區溢位或連續 5 次讀取錯誤後，讀取會停止且不會自動恢復。請查看 log，再停止並重新開始採集。
- 掃描啟動失敗只會寫入 log，網頁仍會顯示已開始。
- `/data` 回報的 `sample_rate` 固定為 12800，與實際設定無關。
- 每個樣本區塊只會送給一個瀏覽器。同時開兩個圖表頁面時，各自只會看到部分訊號。
- 沒有登入機制，請只在可信任的網路使用。

## 文件

- [設定](docs/configuration.md)：INI 檔、輸出檔案與資料表
- [部署](docs/deployment.md)：腳本與疑難排解
- [HTTP API](docs/api.md)
- [架構](docs/architecture.md)
- [更新紀錄](CHANGELOG.md)

## 相關專案

本專案由 [prowavedaq-monitor](https://github.com/JW-Albert/prowavedaq-monitor) 改寫而來，該專案讀取
ProWaveDAQ 三軸振動感測器。

## 授權

[MIT](LICENSE)。HSDAQ 函式庫與標頭檔（`src/include/`）、`docs/` 內的廠商手冊和 SDK 範例為第三方內容，
不在此授權範圍內。
