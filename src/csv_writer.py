#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CSV 寫入器模組

此模組負責將振動數據寫入 CSV 檔案，支援：
- 自動分檔（根據資料量）
- 精確的時間戳記計算（根據取樣率）
- 確保分檔時時間戳記連續
- 多通道資料寫入（可配置通道數）

版本：4.0.0
"""

import os
import csv
import time
from datetime import datetime, timedelta
from typing import List

# 導入統一日誌系統
try:
    from logger import info, debug, error, warning
except ImportError:
    # 如果無法導入，使用簡單的 fallback
    def info(msg): print(f"[INFO] {msg}")
    def debug(msg): print(f"[Debug] {msg}")
    def error(msg): print(f"[Error] {msg}")
    def warning(msg): print(f"[Warning] {msg}")


class CSVWriter:
    """
    CSV 寫入器類別
    
    此類別負責將振動數據寫入 CSV 檔案，支援自動分檔和精確的時間戳記計算。
    
    使用方式：
        writer = CSVWriter(channels=2, output_dir="./output", label="test", sample_rate=12800)
        writer.add_data_block([x1, y1, x2, y2, ...])
        writer.update_filename()  # 建立新檔案
        writer.close()
    """

    def __init__(self, channels: int, output_dir: str, label: str, sample_rate: int = 12800):
        """
        初始化CSV寫入器

        Args:
            channels: 通道數量
            output_dir: 輸出目錄
            label: 標籤名稱
            sample_rate: 取樣率（Hz），用於計算時間戳記
        """
        self.channels = channels
        self.output_dir = output_dir
        self.label = label
        self.sample_rate = sample_rate
        self.file_counter = 1
        self.current_file = None
        self.writer = None
        self.current_filename = None
        
        # 時間計算相關：使用全域計數器推算時間，避免 jitter
        self.global_start_time = datetime.now()
        self.global_sample_count = 0
        
        # --- 效能優化關鍵設定 ---
        self.last_flush_time = time.time()
        self.flush_interval = 1.0  # 每 1 秒才強制刷新一次硬碟
        
        self._create_output_directory()
        self._create_new_file()

    def _create_output_directory(self) -> None:
        """
        建立輸出目錄
        
        如果目錄不存在，會自動建立。如果目錄已存在，不會報錯。
        
        注意：
            - 使用 exist_ok=True，避免目錄已存在時報錯
            - 如果建立失敗，會輸出錯誤訊息但不會拋出例外
        """
        try:
            os.makedirs(self.output_dir, exist_ok=True)
        except Exception as e:
            error(f"Error creating output directory: {e}")

    def _create_new_file(self) -> None:
        """
        建立新的 CSV 檔案
        
        此方法會建立一個新的 CSV 檔案，檔案命名格式為：
        {timestamp}_{label}_{file_counter:03d}.csv
        
        檔案會包含標題行，並立即刷新到磁碟。
        
        注意：
            - 檔案使用 UTF-8 編碼
            - 檔名會儲存在 current_filename 中（不含路徑和 .csv 後綴），用於 SQL 表名
            - 通道標示：Channel_1, Channel_2, ...
        """
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        filename = f"{timestamp}_{self.label}_{self.file_counter:03d}.csv"
        filepath = os.path.join(self.output_dir, filename)
        
        self.current_filename = f"{timestamp}_{self.label}_{self.file_counter:03d}"

        try:
            # 優化 1: 設定 buffering=131072 (128KB)，減少系統呼叫
            self.current_file = open(
                filepath, 'w', newline='', encoding='utf-8', buffering=131072
            )
            self.writer = csv.writer(self.current_file)

            # 寫入標題
            headers = ['Timestamp'] + [f'Channel_{i+1}' for i in range(self.channels)]
            self.writer.writerow(headers)
            
            # 建立檔案時立即刷新一次，確保檔案確實建立
            self.current_file.flush()

            info(f"New CSV file created: {filename}")

        except Exception as e:
            error(f"Error creating CSV file: {e}")
    
    def get_current_filename(self) -> str:
        """
        取得當前檔名（不含路徑和 .csv 後綴）
        
        此檔名可用於 SQL 表名，格式與 CSV 檔名一致。
        
        Returns:
            str: 當前檔名，例如 "20251124232158_test_001"
        """
        return self.current_filename if self.current_filename else ""

    def add_data_block(self, data: List[float]) -> None:
        """
        新增數據區塊到CSV檔案
        
        此方法會將資料按通道分組（每 channels 個為一組），
        並為每個樣本計算精確的時間戳記。
        
        時間戳記計算方式：
        - 從全局起始時間（global_start_time）開始
        - 根據全局樣本計數（global_sample_count）和取樣率計算時間
        - 確保分檔時時間戳記連續（不會因為分檔而重置時間）
        
        Args:
            data: 振動數據列表，格式為 [X1, Y1, X2, Y2, ...]（根據通道數）
        
        注意：
            - 如果資料長度不是 channels 的倍數，不足的部分會填充 0.0
            - 每次寫入後會立即刷新檔案緩衝區，確保資料即時寫入磁碟
            - 時間戳記使用 ISO 8601 格式（例如：2025-11-24T23:21:58.123456）
        """
        if not self.writer or not data:
            return

        try:
            sample_interval = 1.0 / self.sample_rate

            # 批次準備寫入資料
            rows = []
            for i in range(0, len(data), self.channels):
                # 使用計數器推算精確時間，避免累積誤差
                elapsed_time = self.global_sample_count * sample_interval
                timestamp = self.global_start_time + timedelta(seconds=elapsed_time)
                
                # 優化 2: 格式化時間字串 (包含微秒 %f)
                ts_str = timestamp.strftime('%Y-%m-%d %H:%M:%S.%f')
                
                row = [ts_str]
                # 填入通道資料 (若不足則補 0)
                for j in range(self.channels):
                    if i + j < len(data):
                        row.append(data[i + j])
                    else:
                        row.append(0.0)
                rows.append(row)
                self.global_sample_count += 1

            # 一次寫入多行 (比 writerow 迴圈快)
            self.writer.writerows(rows)

            # 優化 3: 定期刷新 (Time-based Flush)
            # 不要每次都 flush，這會殺死效能
            current_time = time.time()
            if current_time - self.last_flush_time > self.flush_interval:
                self.current_file.flush()
                self.last_flush_time = current_time

        except Exception as e:
            error(f"Error writing CSV data: {e}")

    def update_filename(self) -> None:
        """切換檔案 (分檔功能)"""
        # 關閉舊檔前確保資料寫入
        if self.current_file:
            try:
                self.current_file.flush()
                os.fsync(self.current_file.fileno()) # 確保寫入物理硬碟
                self.current_file.close()
            except Exception as e:
                error(f"Error closing old file: {e}")

        self.file_counter += 1
        self._create_new_file()

    def close(self) -> None:
        """關閉寫入器"""
        if self.current_file:
            try:
                self.current_file.flush()
                os.fsync(self.current_file.fileno()) # 確保寫入物理硬碟
                self.current_file.close()
            except Exception as e:
                error(f"Error closing CSV file: {e}")
            
            self.current_file = None
            self.writer = None

    def __del__(self):
        """解構函數"""
        self.close()