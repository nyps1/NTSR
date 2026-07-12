# NTSR 專案使用者接受度測試案例 (UAT Test Cases)

本文件列出 NTSR 系統在驗收階段供使用者或測試人員（QA）按表操課的使用者接受度測試（UAT）案例清單。

| 測試編號 | 功能模組 | 測試情境 (Scenario) | 前置條件 | 測試步驟 | 預期結果 | 狀態 (Pass/Fail) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **UAT-001** | 使用者登入 | 一般與管理員帳號登入驗證 | 系統已啟動且資料庫已初始化 | 1. 瀏覽至 `http://localhost:5001/login`<br>2. 輸入帳號 `user`，密碼 `user` 登入。<br>3. 登出，再次輸入帳號 `admin`，密碼 `admin123` 登入。 | 1. `user` 登入成功，導向 User Dashboard。<br>2. `admin` 登入成功，導向 Master Data 管理頁。<br>3. 輸入錯誤密碼時顯示提示「帳號或密碼錯誤」。 | [ ] Pending |
| **UAT-002** | 申請單建立 | 一般使用者發起安全風險申請單 | 以 `user` 角色登入系統 | 1. 於 User Dashboard 點擊「+ Create New Request」<br>2. 填寫 PGP 類型為 PGP，選擇 eP6 XLE 專案與 Column 模組。<br>3. 設定「電氣安全風險」為 「Y」，其餘填寫必填欄位並點擊送出。 | 1. 申請單成功建立並跳轉回 My Requests 頁。<br>2. 頁面提示「Request created successfully」。<br>3. 系統自動計算安全風險，該申請單在資料庫中標記為「With Safety Risk (safety_risk = Y)」。 | [ ] Pending |
| **UAT-003** | 申請單檢視 | 申請者進入 My Request 唯讀頁面 | `user` 已建立過申請單 | 1. 進入 User Dashboard 的 Funnel 表格。<br>2. 點擊該申請單右側的「View」按鈕。<br>3. 確認 URL 與頁面欄位是否可編輯。 | 1. 順利進入 `/user/requests/<id>` 詳細頁。<br>2. 頁面為唯讀狀態，沒有任何編輯或審核按鈕，確保申請者無法竄改。 | [ ] Pending |
| **UAT-004** | EHS 階段審核 | EHS 角色進行 CP1 審核與風險變更 | 以 `ehs` 角色登入系統，有待審核之申請單 | 1. 進入 EHS Dashboard，點擊 Funnel 中的「CP1 List」進入清單。<br>2. 點擊該申請單的「View」按鈕，進入審核詳細頁。<br>3. 將 CP1 Result 設為「Passed」，點擊送出。 | 1. 審核成功提交，並自動跳回審核頁。<br>2. 提示「Review detail updated successfully」。<br>3. 該單的 CP1 狀態更新為 Passed，並自動推進至 CP2 待審核清單。 | [ ] Pending |
| **UAT-005** | TC 終端審核 | TC 角色完成 CP3 審核與歸檔 | 以 `tc` 角色登入，有 CP2 Passed 之申請單 | 1. 進入 TC Dashboard，點擊「CP3 Pending」進入待審清單。<br>2. 點擊目標申請單的「View」進入審核詳細頁。<br>3. 將 CP3 Result 設為「Passed」並點擊送出。<br>4. 進入「History」歷史紀錄頁面檢查。 | 1. 審核成功提交，該申請單狀態標記為 Completed。<br>2. 該單從 TC CP3 Pending 列表中消失。<br>3. 該單成功出現在 TC History 與 EHS History 清單中。 | [ ] Pending |
| **UAT-006** | 主資料維護 | 管理員停用與啟用 Product / Project 選項 | 以 `admin` 角色登入系統 | 1. 進入 Master Data 管理頁面。<br>2. 點擊 eP6 XLE 專案旁邊的「Deactivate」按鈕。<br>3. 以 `user` 登入建立新申請，下拉選單檢查是否有 eP6 XLE。 | 1. 點擊 Deactivate 後，狀態改為 Deactivated 且背景變灰色。<br>2. User 建立申請單時，下拉選單不再出現 eP6 XLE。<br>3. 系統保護值（如 N-PGP）不允許被 Deactivate。 | [ ] Pending |
