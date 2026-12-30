# 設定

設定檔為 `API/` 內的 INI 檔，可以直接編輯，也可以在 `/config` 頁面修改。修改後在下次開始採集時生效。
請勿在數值後面加上註解，解析時會被當成數值的一部分；註解要以 `;` 或 `#` 開頭並獨立成行。

## API/PET-7H24M.ini

區段為 `[PET7H24M]`。

| 欄位 | repo 內的值 | 說明 |
|---|---|---|
| `device_ip` | 範例 IP | 設備的 IP，請改成自己的設定 |
| `device_port` | `502` | 會讀取，但程式沒有使用；連線只用到 IP |
| `sample_rate` | `20000` | 取樣率（Hz） |
| `enable_ai0` 至 `enable_ai3` | `1` | 1 為啟用，0 為停用。至少啟用一個，並請從 AI0 開始連續啟用 |
| `gain` | `0` | 增益代碼，意義見廠商手冊 |
| `trigger_mode` | `0` | 0 為軟體觸發 |
| `target_count` | `0` | 0 為連續採集；大於 0 時，讀到指定數量後停止 |
| `data_trans_method` | `0` | 0 為輪詢 |
| `auto_run` | `0` | 0 為關閉 |

只有啟用的通道「數量」會交給函式庫，因此不連續的組合（例如 AI0 和 AI2）可能讀到其他通道。

## API/csv.ini

| 區段 | 欄位 | repo 內的值 | 說明 |
|---|---|---|---|
| `[CSVServer]` | `enabled` | `false` | 開始採集時不會讀取，以網頁上的選項為準 |
| `[DumpUnit]` | `second` | `60` | 每個 CSV 檔的長度（秒） |

## API/sql.ini

| 區段 | 欄位 | repo 內的值 | 說明 |
|---|---|---|---|
| `[SQLServer]` | `enabled` | `false` | 開始採集時以網頁上的選項為準 |
| | `host`、`port`、`user`、`password`、`database` | 佔位文字，port 為 `3306`，資料庫為 `daq-pet7h24m-data` | MySQL 或 MariaDB 的連線設定 |
| `[DumpUnit]` | `second` | `60` | 上傳間隔（秒） |

請勿提交真實的帳號密碼。

## CSV 檔

```text
output/PET-7H24M/<YYYYMMDDHHMMSS>_<標籤>/<YYYYMMDDHHMMSS>_<標籤>_001.csv
```

欄位為 `Timestamp`、`Channel_1` 至 `Channel_N`，N 是啟用的通道數。資料點數達到
取樣率 x 通道數 x `second` 時換到下一個檔案。例如 20,000 Hz、2 個通道、60 秒，每個檔案為 2,400,000 個資料點，
也就是 1,200,000 列。時間戳由開始時間和樣本數推算。

## SQL

資料先寫入輸出資料夾內的 `.sql_temp/`，達到上傳間隔或停止採集時才上傳。上傳失敗時會保留暫存檔。
