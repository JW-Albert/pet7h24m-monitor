# HTTP API

除非另外註明，回應皆為 JSON。失敗時 `success` 為 `false`，`message` 通常會說明原因。沒有登入機制。

| 方法 | 路徑 | 用途 |
|---|---|---|
| GET | `/` | 圖表頁面（HTML） |
| GET | `/files_page` | 檔案瀏覽頁面（HTML） |
| GET、POST | `/config` | 設定頁面（HTML），POST 儲存表單 |
| GET | `/data` | 新的圖表資料 |
| GET | `/status` | 是否正在採集 |
| POST | `/start` | 開始採集 |
| POST | `/stop` | 停止採集 |
| GET | `/files?path=` | 列出 `output/PET-7H24M/` 下的資料夾 |
| GET | `/download?path=` | 下載其中的檔案 |

## GET /data

```json
{
  "success": true,
  "data": [0.01, -0.02, 0.03, 0.04],
  "counter": 123,
  "sample_rate": 12800,
  "is_collecting": true
}
```

`data` 依通道順序交錯排列，每 25 個樣本取 1 個。**讀取後資料就會從佇列移除**，第二個用戶端只會拿到剩下的部分。
`sample_rate` 固定為 12800，不是實際的取樣率。圖表頁面每 200 毫秒讀取一次，保留 5,000 個點。

## GET /status

```json
{"success": true, "is_collecting": false, "counter": 0}
```

## POST /start

```bash
curl -X POST http://localhost:8080/start \
  -H 'Content-Type: application/json' \
  -d '{"label": "test_001", "csv_enabled": true, "sql_enabled": false}'
```

| 欄位 | 預設 | 說明 |
|---|---|---|
| `label` | 必填 | 用於資料夾與檔案名稱 |
| `csv_enabled` | `true` | 寫入 CSV |
| `sql_enabled` | `false` | 上傳到資料庫 |
| `sql_host`、`sql_port`、`sql_user`、`sql_password`、`sql_database` | `API/sql.ini` | 覆寫連線設定 |

`csv_enabled` 與 `sql_enabled` 至少要有一個為 `true`。

## POST /stop

立即回應，剩餘的資料在背景處理。
