# 部署

## 平台

只支援 ARM64 的 Linux。程式從 `src/include/hsdaq/LinuxArm64/libhsdaq.so` 載入廠商函式庫，
不會搜尋其他位置。

## deploy.sh

適用於 Debian 與 Ubuntu：

- 缺少 `python3`、`pip3` 或 `venv` 時以 `apt-get` 安裝，此時需要以 `sudo` 執行
- 建立 `venv/`（已存在則沿用），並安裝 `src/requirements.txt`

腳本會檢查一個不存在的函式庫路徑，這個警告可以忽略。只有在缺少 `API/PET-7H24M.ini` 時才會產生預設檔，
但產生的是舊格式，目前的程式讀不到；請改從 repo 還原該檔案。

## run.sh

```bash
./run.sh              # 預設 port 8080，log 存檔
./run.sh 3000         # 指定 port
./run.sh 8080 nolog   # 不存 log
```

log 存在 `logs/app_<時間>.log`，每次啟動時會刪除超過 3 天的檔案。找不到 `ttyUSB0` 的警告可以忽略，本設備不使用序列埠。

`connection.sh` 是獨立的 OpenVPN 連線腳本，`run.sh` 不會呼叫它。

## 網路

伺服器在所有網路介面上監聽，預設 port 為 8080。沒有登入機制，請只在可信任的網路使用。

## 疑難排解

| 症狀 | 檢查 |
|---|---|
| 啟動後馬上結束，顯示無法載入 `libhsdaq.so` | `uname -m` 是否為 `aarch64`？用 `file` 確認函式庫是 ARM64 版本 |
| 設備初始化失敗 | `device_ip` 是否正確？`ping` 得到設備嗎？防火牆是否阻擋？ |
| 顯示已開始但沒有資料 | 查看 log。掃描啟動失敗或緩衝區溢位只會記錄在 log |
| 圖表曲線不正確 | 圖表固定以 2 個通道解讀，請以 CSV 檔為準，或只啟用 AI0 和 AI1 |
| 沒有 CSV 檔 | 是否選擇儲存 CSV？`output/` 是否可寫入？磁碟空間是否足夠？ |
| SQL 上傳失敗 | 檢查 `API/sql.ini`，以及資料庫是否允許遠端連線。未上傳的資料在 `.sql_temp/` |
