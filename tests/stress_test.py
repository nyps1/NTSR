import time
import sys
import concurrent.futures
from urllib.error import URLError
from urllib.request import Request, urlopen

# 自訂壓測參數
CONCURRENT_USERS = 10
TOTAL_REQUESTS = 100
TARGET_URL = "http://localhost:5001/"

def test_http_url(url):
    """測試目標 URL 是否可連通"""
    try:
        req = Request(url, headers={"User-Agent": "Stress-Tester"})
        with urlopen(req, timeout=2) as response:
            return response.status == 200
    except Exception:
        return False

def run_stress_test_with_client():
    """使用 Flask 內部測試客戶端進行本地併發壓力測試（無須啟動真實伺服器）"""
    print("\n[MESSG] 未偵測到運作中的本地伺服器，自動切換至 Flask 內部測試客戶端進行壓測...")
    
    from app import create_app
    app = create_app()
    app.config["TESTING"] = True
    client = app.test_client()
    
    # 預熱
    client.get("/")
    
    def request_task(_):
        start = time.time()
        try:
            # 壓測首頁登入路由
            res = client.get("/login")
            status = res.status_code
        except Exception:
            status = 500
        end = time.time()
        return status, (end - start) * 1000  # 毫秒

    execute_stress_test(request_task)

def run_stress_test_with_url(url):
    """使用 urllib 併發請求對真實運行中的伺服器進行壓力測試"""
    print(f"\n[MESSG] 偵測到本地伺服器運作中，開始對 {url} 進行併發壓力測試...")
    
    def request_task(_):
        start = time.time()
        try:
            req = Request(url, headers={"User-Agent": "Stress-Tester"})
            with urlopen(req, timeout=5) as response:
                status = response.status
        except Exception as e:
            # 捕獲 HTTP 錯誤代碼
            if hasattr(e, "code"):
                status = e.code
            else:
                status = 500
        end = time.time()
        return status, (end - start) * 1000  # 毫秒

    execute_stress_test(request_task)

def execute_stress_test(task_func):
    """執行壓測並統計輸出指標"""
    print(f"[INFO] 併發使用者數: {CONCURRENT_USERS}")
    print(f"[INFO] 總請求次數: {TOTAL_REQUESTS}")
    print("[INFO] 正在執行壓測，請稍候...")
    
    results = []
    start_time = time.time()
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=CONCURRENT_USERS) as executor:
        # 發送併發任務
        futures = [executor.submit(task_func, i) for i in range(TOTAL_REQUESTS)]
        
        for future in concurrent.futures.as_completed(futures):
            results.append(future.result())
            
    end_time = time.time()
    total_duration = end_time - start_time
    
    # 數據指標統計
    success_count = sum(1 for status, _ in results if status in (200, 302))
    failed_count = TOTAL_REQUESTS - success_count
    response_times = [ms for _, ms in results]
    
    avg_response_time = sum(response_times) / len(response_times)
    min_response_time = min(response_times)
    max_response_time = max(response_times)
    rps = TOTAL_REQUESTS / total_duration
    
    # 輸出壓測報告
    print("\n==========================================")
    print("             壓力測試報告                 ")
    print("==========================================")
    print(f"測試總耗時       : {total_duration:.3f} 秒")
    print(f"總發送請求數     : {TOTAL_REQUESTS} 次")
    print(f"成功請求數 (200) : {success_count} 次")
    print(f"失敗請求數       : {failed_count} 次")
    print(f"錯誤率           : {(failed_count/TOTAL_REQUESTS * 100):.1f} %")
    print(f"平均回應時間     : {avg_response_time:.1f} 毫秒")
    print(f"最快回應時間     : {min_response_time:.1f} 毫秒")
    print(f"最慢回應時間     : {max_response_time:.1f} 毫秒")
    print(f"吞吐量 (RPS)     : {rps:.2f} 次/秒")
    print("==========================================\n")

if __name__ == "__main__":
    # 檢測是否有伺服器運行
    if test_http_url(TARGET_URL):
        run_stress_test_with_url(TARGET_URL)
    else:
        run_stress_test_with_client()
