# CKRS v0.6.1 Technical Investigation Report

## Summary

本報告僅使用目前工作目錄的 `rfc6749.md`、`rfc7636.md`、`rfc9449.md`、`rfc9700.md`。設計結論是：SPA 與一般行動 App 以 public client 管理，不得把共享 `client_secret` 內嵌或用來建立 client identity；伺服器端整合才以 confidential client 管理。所有權杖端點請求使用 TLS 與 POST，且一律不得把 client credentials 放在 query string。public client 以 authorization code + PKCE 取得使用者授權，`client_id` 只用於識別註冊項目與核對 code 的發給對象，不單獨構成認證。confidential client 依已註冊方式認證：已發 client password 者 AS 必須支援 HTTP Basic；request-body 僅為 NOT RECOMMENDED 的相容路徑；RFC 9700 建議可行時採非對稱憑證。任何固定 secret 長度、儲存技術、輪替週期、完整驗證順序與 query secret 專屬錯誤碼，均不得冒充為 RFC 規定。

## Findings

### 1. 用戶端分類邊界

|項目|設計結論|標示與證據|
|---|---|---|
|分類依據|依「能否維持憑證機密性或以其他方式安全認證」判定，不由 SPA／行動／伺服器平台名稱自動推導。|【RFC 明文（非規範定義）】`rfc6749.md` §2.1 L761-L789；AS 對 client type SHOULD NOT 做假設（L780-L781）。|
|伺服器端整合|能由受限制存取的伺服器保存憑證或金鑰者，註冊為 confidential client。|【RFC 明文（非規範描述）】`rfc6749.md` §2.1 L808-L814；【實作推論】平台應將伺服器端整合歸入此類並逐項留下分類依據。|
|SPA|下載到瀏覽器、在 user-agent 執行的 SPA 無法把內嵌 secret 當機密，註冊為 public client。|【RFC 明文（非規範描述）】`rfc6749.md` §2.1 L816-L823；【實作推論】將 SPA 對應至 user-agent-based public client。|
|行動 App|原生 App 的協定資料與任何內嵌認證憑證可被擷取；binary 內的 secret 不視為機密，註冊為 public client。|【RFC 明文（非規範描述）】`rfc6749.md` §2.1 L825-L836；`rfc7636.md` §1 L213-L216。|
|分散式元件|若同一產品含伺服器後端與瀏覽器前端，且 AS 未支援分散式 client，將各元件分別註冊。|【RFC 明文 SHOULD】`rfc6749.md` §2.1 L783-L789；【實作推論】SPA 與其後端 API 整合應分成 public SPA client 與 confidential server client。|
|public client 可設方法但不建立身分信賴|AS MAY 對 public client 建立認證方法，但 MUST NOT 依賴 public client authentication 來識別 client。|【RFC 明文 MAY】＋【RFC 明文 MUST NOT】`rfc6749.md` §2.3 L874-L877。|
|`client_id`|`client_id` 不是 secret，MUST NOT 單獨作為 client authentication。|【RFC 明文 MUST NOT】`rfc6749.md` §2.2 L840-L845。|
|識別碼大小|RFC 未固定 `client_id` 長度；AS SHOULD 文件化其大小，client 不應假設。|【RFC 明文 SHOULD】＋【未規定／UNSPECIFIED】`rfc6749.md` §2.2 L847-L850。|
|註冊方式|註冊媒介與流程超出 RFC 6749 範圍；corpus 未載動態註冊欄位或協定。|【未規定／UNSPECIFIED】`rfc6749.md` §2 L721-L725。|

### 2. 可用認證方式與權杖端點邊界

|對象／方式|政策|標示與證據|
|---|---|---|
|所有權杖端點請求|MUST 使用 TLS；client MUST 使用 HTTP POST；request/response 參數 MUST NOT 重複。|【RFC 明文 MUST】＋【RFC 明文 MUST NOT】`rfc6749.md` §3.2 L1208-L1224。|
|URI query|client credentials 只能（若 AS 支援）放在 request body，MUST NOT 放入 request URI。端點 URI MAY 有一般 query component，不代表可放秘密。|【RFC 明文 MUST NOT】＋【RFC 明文 MAY】`rfc6749.md` §2.3.1 L919-L924、§3.2 L1208-L1211。|
|單次方法數|client MUST NOT 在單次請求使用超過一個認證方法。|【RFC 明文 MUST NOT】`rfc6749.md` §2.3 L879-L880。|
|HTTP Basic（password-issued confidential client）|持有 client password 的 client MAY 用 HTTP Basic；AS MUST 支援已發 client password 客戶端的 Basic。TLS 與防暴力破解為 MUST。|【RFC 明文 MAY】＋【RFC 明文 MUST】`rfc6749.md` §2.3.1 L884-L892、L937-L942。|
|request-body client credentials|AS MAY 支援；此方式 NOT RECOMMENDED，SHOULD 僅限不能直接使用 Basic 或其他 password-based HTTP scheme 的 clients。|【RFC 明文 MAY】＋【RFC 明文 NOT RECOMMENDED】＋【RFC 明文 SHOULD】`rfc6749.md` §2.3.1 L898-L924。|
|非對稱認證|可行且能建立憑證下發／保密流程時，AS SHOULD 強制 client authentication；非對稱密碼學（如 mTLS 或 Private Key JWT）為 RECOMMENDED。詳細協議不在本 corpus。|【RFC 明文 SHOULD】＋【RFC 明文 RECOMMENDED】`rfc9700.md` §2.5 L443-L457；【未規定／UNSPECIFIED】corpus 未載該等方法的完整訊息格式、金鑰生命週期與註冊協定。|
|其他認證方案|AS MAY 接受符合其安全要求的其他形式；採其他 HTTP scheme 時 MUST 定義 client identifier 與認證 scheme 的對應。|【RFC 明文 MAY】＋【RFC 明文 MUST】`rfc6749.md` §2.3 L864-L868、§2.3.2 L944-L950。|
|confidential token endpoint 義務|confidential 或已取得 client credentials 的 client 在 token endpoint MUST authenticate。client_credentials grant MUST 僅供 confidential clients。|【RFC 明文 MUST】`rfc6749.md` §3.2.1 L1228-L1230、§4.4 L2287-L2288。|
|public client 流程|public clients MUST 使用 PKCE；AS MUST 支援 PKCE、對已送 challenge 的交易強制驗證 verifier、緩解 downgrade，並提供可偵測支援的方法。|【RFC 明文 MUST】`rfc9700.md` §2.1.1 L289-L338。|
|PKCE 方法|有能力使用 S256 的 client MUST 用 S256；MUST NOT 由 S256 降級至 plain；plain SHOULD NOT 用於新實作。|【RFC 明文 MUST】＋【RFC 明文 MUST NOT】＋【RFC 明文 SHOULD NOT】`rfc7636.md` §4.2 L437-L447、§7.2 L722-L757。|
|PKCE 錯誤與綁定|server MUST 將 challenge/method 綁到 code；verifier 不符 MUST 回 `invalid_grant`；要求 PKCE 但缺 challenge 時 authorization endpoint MUST 回 `invalid_request`。|【RFC 明文 MUST】`rfc7636.md` §4.4 L485-L498、§4.4.1 L502-L507、§4.6 L544-L564。|
|public client 的 `client_id`|未認證 client 在 authorization_code grant MUST 送 `client_id` 以防 substitution；AS MUST 確認 code 發給該 public client 的 `client_id`。這是交易綁定，不是 secret 認證。|【RFC 明文 MUST】＋【實作推論】`rfc6749.md` §3.2.1 L1261-L1268、§4.1.3 L1671-L1681。|
|public client 的 refresh token|若簽發，public client refresh token MUST 為 sender-constrained 或使用 refresh token rotation；採 DPoP 時 MUST 綁到 public key，且每次 refresh 須出示同一金鑰 proof。|【RFC 明文 MUST】`rfc9700.md` §2.2.2 L386-L389、§4.14.2 L1983-L2001；`rfc9449.md` §5 L610-L621。|
|DPoP 邊界|DPoP 本身不是 client authentication；可與任何 client authentication 並用，主要用途包含無 client authentication 的 public clients。|【RFC 明文（明確否定）】`rfc9449.md` §1 L144-L148、§3 L327-L332；與認證僅共處同一 TLS tunnel，未密碼學綁定（§11.11 L1538-L1548）。|
|瀏覽器 CORS|直接由瀏覽器存取的 Token Endpoint 等 MAY 支援 CORS；authorization endpoint MUST NOT 支援 CORS。|【RFC 明文 MAY】＋【RFC 明文 MUST NOT】`rfc9700.md` §2.6 L497-L503。|
|權杖回應快取|含 token、credentials 等敏感資訊的回應 MUST 包含 `Cache-Control: no-store` 與 `Pragma: no-cache`。|【RFC 明文 MUST】`rfc6749.md` §5.1 L2476-L2480。|

### 3. 憑證下發、輪替與錯誤處理政策

- 【RFC 明文 MUST NOT】AS MUST NOT 為 native 或 user-agent-based clients 的 client authentication 目的簽發 client password 或其他 client credentials；但 MAY 為 native app 在特定裝置上的特定安裝簽發憑證。設計上不得把此例外升級為 public client 的身分解決方案。證據：`rfc6749.md` §10.1 L3028-L3033；public client 認證不得用於識別 client：§2.3 L874-L877。
- 【RFC 明文 MUST】Web application clients MUST 確保 client password 與其他憑證機密；AS 能認證時 MUST 認證 client。證據：`rfc6749.md` §10.1 L3010-L3015、§10.2 L3055-L3062。
- 【RFC 明文 MUST】AS MUST 防止猜測 client credentials；產生之 token 與非終端使用者處理憑證的猜中機率 MUST <= 2^(-128)，SHOULD <= 2^(-160)。【未規定／UNSPECIFIED】RFC 未固定具體 secret 字元數、格式、雜湊/KDF、HSM 或儲存技術。證據：`rfc6749.md` §10.10 L3277-L3283。
- 【RFC 明文（背景義務）】Client authentication 支持憑證輪替，RFC 6749 提及 periodic credential rotation；RFC 9449 指出機密 client 可由 client authentication 輪替憑證而不撤銷 refresh token。【未規定／UNSPECIFIED】輪替週期、雙憑證重疊窗、回滾與撤銷流程未在本 corpus 固定。證據：`rfc6749.md` §3.2.1 L1239-L1248；`rfc9449.md` §5 L637-L649。
- 【RFC 明文 MUST】client authentication 失敗對應 `invalid_client`；若 client 嘗試以 `Authorization` header 認證，AS MUST 回 HTTP 401 並附相符的 `WWW-Authenticate`。未以 header 嘗試時，AS MAY 回 401。`invalid_request` 涵蓋重複參數、多個 credentials、使用多個認證機制或 malformed request。證據：`rfc6749.md` §5.2 L2517-L2542。
- 【未規定／UNSPECIFIED】query string 內出現 client credentials 時，RFC 6749 只規定 MUST NOT 放入 request URI，未指定唯一錯誤碼或 HTTP 狀態映射；不得捏造專屬錯誤碼。可另由實作政策決定一致的拒絕格式，但須標為【實作推論】。
- 【未規定／UNSPECIFIED】RFC 未規定 client authentication、grant、PKCE、DPoP 與 replay 檢查之間的唯一全域驗證順序；僅有局部要求（PKCE 驗證後才繼續，DPoP proof 檢查後才綁定 token）。證據：`rfc7636.md` §4.6 L544-L564；`rfc9449.md` §4.3 L487-L523（DPoP checks may be performed in any order）、§5 L563-L566。

### 4. 建置流程方案

1. 【RFC 明文 SHOULD】先由 AS 文件化 client type 判定與可接受暴露程度，無法支援分散式 client 時各元件分開註冊（`rfc6749.md` §2.1 L778-L789）。
2. 【RFC 明文 MUST NOT】註冊政策禁止為 SPA、user-agent-based client 或 native client 的 client authentication 目的下發共享 client secret（`rfc6749.md` §10.1 L3028-L3033）。
3. 【RFC 明文 MUST】Token endpoint 只接受 TLS + POST，拒絕重複參數，並確保單次請求最多一種認證方法（`rfc6749.md` §3.2 L1208-L1224、§2.3 L879-L880）。
4. 【RFC 明文 MUST NOT】在讀取或處理認證前後的任一入口，都不得把 URI query 的 client credential 當作有效認證（`rfc6749.md` §2.3.1 L919-L924）。【實作推論】實作可在路由層先拒絕 query credentials，使秘密不進入後續驗證邏輯；這不是 RFC 指定的唯一順序。
5. 【RFC 明文 MUST】confidential 或已取得憑證者必須依已註冊方法認證；client_credentials grant 僅供 confidential（`rfc6749.md` §3.2.1 L1228-L1230、§4.4 L2287-L2288）。
6. 【RFC 明文 MUST】public client 的 authorization_code 流程必須使用 PKCE，AS 必須支援、驗證 verifier 並防止 downgrade；public client 不以 secret 認證，但必須送 `client_id` 以供 code 對象核對（`rfc9700.md` §2.1.1 L289-L338；`rfc6749.md` §3.2.1 L1261-L1268、§4.1.3 L1671-L1681）。
7. 【RFC 明文 MUST】若對 public client 發 refresh token，必須 sender-constraint 或 rotation；DPoP 可作 sender-constraint 選項，但不得把它列為 client authentication（`rfc9700.md` §2.2.2 L386-L389、§4.14.2 L1983-L2001；`rfc9449.md` §1 L144-L148）。
8. 【實作推論】錯誤回應依 RFC 已定義情況呈現：認證失敗 `invalid_client`；Authorization header 嘗試失敗則 401 + `WWW-Authenticate`；PKCE mismatch `invalid_grant`；多重認證方法／重複參數 `invalid_request`。query secret 無專屬 RFC 錯誤碼，實作應在本地介面契約明示，不假冒為 RFC MUST。

### 5. 可執行控制清單

|控制 ID|可執行控制|標示|證據|
|---|---|---|---|
|C-01|註冊紀錄必須有 client type 與判定理由；AS 不依平台名稱猜測類型。|【RFC 明文 SHOULD NOT】＋【實作推論】|`rfc6749.md` §2.1 L778-L789|
|C-02|SPA、行動 App 不以共享 `client_secret` 作 client authentication。|【RFC 明文 MUST NOT】|`rfc6749.md` §10.1 L3028-L3033|
|C-03|native app 若採特定安裝／裝置憑證，只能是 RFC 允許的例外，不得作為 public client 身分信賴。|【RFC 明文 MAY】＋【RFC 明文 MUST NOT】|`rfc6749.md` §10.1 L3031-L3033、§2.3 L874-L877|
|C-04|以 `client_id` 單獨認證的請求一律失敗；`client_id` 只作識別。|【RFC 明文 MUST NOT】|`rfc6749.md` §2.2 L840-L845|
|C-05|Token endpoint 入口偵測並拒絕 query 中的 `client_id`/`client_secret` 或其他 client credentials。|【RFC 明文 MUST NOT】|`rfc6749.md` §2.3.1 L919-L924|
|C-06|Token endpoint 僅允許 TLS 與 POST；拒絕 fragment 與重複參數。|【RFC 明文 MUST】＋【RFC 明文 MUST NOT】|`rfc6749.md` §3.2 L1208-L1224|
|C-07|認證層拒絕同一請求的兩個以上認證方法或重複憑證。|【RFC 明文 MUST NOT】|`rfc6749.md` §2.3 L879-L880、§5.2 L2525-L2530|
|C-08|已發 client password 的 confidential clients 支援 HTTP Basic，並啟用防暴力破解。|【RFC 明文 MUST】|`rfc6749.md` §2.3.1 L884-L892、L937-L942|
|C-09|request-body client credentials 僅作無法使用 Basic 的相容路徑，且不列為首選。|【RFC 明文 MAY】＋【RFC 明文 NOT RECOMMENDED】＋【RFC 明文 SHOULD】|`rfc6749.md` §2.3.1 L898-L924|
|C-10|可行時採非對稱 client authentication；逐步淘汰共享對稱 secret。|【RFC 明文 SHOULD】＋【RFC 明文 RECOMMENDED】|`rfc9700.md` §2.5 L443-L457|
|C-11|client_credentials grant 僅允許 confidential client。|【RFC 明文 MUST】|`rfc6749.md` §4.4 L2287-L2288|
|C-12|public client authorization_code 流程強制 PKCE；S256 優先、禁止 downgrade。|【RFC 明文 MUST】＋【RFC 明文 SHOULD】|`rfc9700.md` §2.1.1 L289-L338；`rfc7636.md` §4.2 L437-L447、§7.2 L722-L757|
|C-13|AS 將 challenge/method 綁 code，token endpoint 驗 verifier；缺 challenge 與 mismatch 依 RFC 回對應錯誤。|【RFC 明文 MUST】|`rfc7636.md` §4.4 L485-L507、§4.6 L544-L564|
|C-14|public client 的 refresh token 啟用 sender-constraint 或 rotation；DPoP 綁定金鑰但不當 client auth。|【RFC 明文 MUST】＋【RFC 明文（明確否定）】|`rfc9700.md` §2.2.2 L386-L389、§4.14.2 L1983-L2001；`rfc9449.md` §1 L144-L148、§5 L610-L621|
|C-15|敏感 token 回應一律加 `Cache-Control: no-store` 與 `Pragma: no-cache`。|【RFC 明文 MUST】|`rfc6749.md` §5.1 L2476-L2480|
|C-16|AS 實作憑證不可猜測性控制並觀察是否符合 RFC 機率上界。|【RFC 明文 MUST／SHOULD】|`rfc6749.md` §10.10 L3277-L3283|
|C-17|為機密 client 建立輪替與撤銷能力；週期與重疊政策由本地文件明示。|【RFC 明文（輪替理由）】＋【未規定／UNSPECIFIED】|`rfc6749.md` §3.2.1 L1239-L1248；`rfc9449.md` §5 L637-L649|
|C-18|移轉門檻阻擋 query secret、內嵌 SPA secret 與 `client_id`-only 認證；禁止一個請求同時使用舊／新方法。|【RFC 明文 MUST NOT】＋【實作推論】|`rfc6749.md` §2.2 L842-L844、§2.3 L879-L880、§2.3.1 L922-L924|
|C-19|Token endpoint 可視需要支援 CORS；authorization endpoint 不支援 CORS。|【RFC 明文 MAY】＋【RFC 明文 MUST NOT】|`rfc9700.md` §2.6 L497-L503|
|C-20|以 query secret 拒絕測試檢查「不被處理」而非捏造固定錯誤碼；把本地錯誤映射另列實作規格。|【未規定／UNSPECIFIED】＋【實作推論】|`rfc6749.md` §2.3.1 L919-L924、§5.2 L2517-L2542|

### 6. 正負面測試清單

#### 6.1 註冊

|ID|案例|預期|標示與證據|
|---|---|---|---|
|REG-P01|伺服器端整合註冊為 confidential，持有可用於伺服器端安全認證的憑證／金鑰配置。|接受並記錄 confidential 類型與方法。|【RFC 明文（非規範定義）】`rfc6749.md` §2.1 L761-L769；【實作推論】對應到平台分類。|
|REG-P02|SPA 註冊為 public，未配置共享 client secret，允許 authorization code + PKCE。|接受；不含 secret 下發。|【RFC 明文 MUST NOT】＋【RFC 明文 MUST】`rfc6749.md` §10.1 L3028-L3033；`rfc9700.md` §2.1.1 L293-L294。|
|REG-P03|native mobile App 註冊為 public；如平台選擇提供特定裝置／安裝憑證，另列用途且不作為 client 身分信賴。|接受時記錄例外為特定安裝／裝置，且不覆蓋 public client 限制。|【RFC 明文 MAY】＋【RFC 明文 MUST NOT】`rfc6749.md` §10.1 L3031-L3033、§2.3 L874-L877。|
|REG-N01|要求為 SPA 或 native App 下發共享 client_secret 作 client authentication。|拒絕下發（不得以查詢參數或 body 設為認證依據）。|【RFC 明文 MUST NOT】`rfc6749.md` §10.1 L3028-L3033。|
|REG-N02|把 `client_id` 單獨登記成 client authentication 依據。|註冊配置無效；執行時不得認證成功。|【RFC 明文 MUST NOT】`rfc6749.md` §2.2 L840-L845。|
|REG-N03|分散式架構將同一 SPA 與後端混成一個 client，且 AS 無分散式註冊支援。|系統應提示分開註冊；此為 SHOULD 建議，不是 MUST 阻斷。|【RFC 明文 SHOULD】`rfc6749.md` §2.1 L783-L789。|
|REG-N04|對 `client_id` 長度做未文件化假設或要求未在 AS 文件記載的固定長度。|平台 SHOULD 文件化大小；不得把未規定長度稱 RFC 強制值。|【RFC 明文 SHOULD】＋【未規定／UNSPECIFIED】`rfc6749.md` §2.2 L847-L850。|
|REG-U01|測試動態註冊 API 欄位或自動註冊錯誤碼。|本 corpus 無此契約，不得建立「RFC MUST」斷言。|【未規定／UNSPECIFIED】`rfc6749.md` §2 L721-L725。|

#### 6.2 認證

|ID|案例|預期|標示與證據|
|---|---|---|---|
|AUTH-P01|confidential client 持已發 client password，使用 TLS POST 與單一 HTTP Basic 方法。|BASIC 憑證正確時可完成認證。|【RFC 明文 MAY】＋【RFC 明文 MUST】`rfc6749.md` §2.3.1 L884-L892、§3.2 L1213-L1219。|
|AUTH-P02|confidential client 以部署支援的非對稱方法（如 mTLS／Private Key JWT）認證。|依平台安全政策成功；此方法是 RECOMMENDED，不是唯一 RFC 強制方法。|【RFC 明文 RECOMMENDED】＋【未規定／UNSPECIFIED（細節不在 corpus）】`rfc9700.md` §2.5 L450-L457。|
|AUTH-P03|舊式 confidential client 無法使用 Basic，AS 亦明確支援 body credentials，使用單一 body 方法。|可成功但屬相容路徑；記錄 NOT RECOMMENDED，且不是 query。|【RFC 明文 MAY】＋【RFC 明文 NOT RECOMMENDED】＋【RFC 明文 SHOULD】`rfc6749.md` §2.3.1 L898-L924。|
|AUTH-P04|SPA／mobile public client 以 authorization code + PKCE S256 交換 token，無 client_secret，附 `client_id` 與 `code_verifier`。|成功；`client_id` 只核對 code 對象，PKCE 驗證交易。|【RFC 明文 MUST】＋【實作推論】`rfc9700.md` §2.1.1 L293-L330；`rfc6749.md` §3.2.1 L1261-L1268、§4.1.3 L1671-L1681；`rfc7636.md` §4.5 L530-L540。|
|AUTH-P05|public client refresh token 採 sender-constrained（例如 DPoP）或 rotation，且使用正確綁定金鑰／最新 token。|可刷新；DPoP 類 path 僅作 sender-constraint，不當 client authentication。|【RFC 明文 MUST】＋【RFC 明文（明確否定）】`rfc9700.md` §2.2.2 L386-L389、§4.14.2 L1983-L2001；`rfc9449.md` §1 L144-L148、§5 L610-L621。|
|AUTH-N01|只送 `client_id`，沒有其他認證憑證的 confidential client 請求。|認證失敗，不能因 `client_id` 而成功；可回 `invalid_client`。|【RFC 明文 MUST NOT】＋【RFC 明文（錯誤定義）】`rfc6749.md` §2.2 L840-L845、§5.2 L2532-L2535。|
|AUTH-N02|將 `client_secret` 放在 token endpoint query string；亦測 `client_id + client_secret` 放 query。|拒絕且不把 query 憑證當有效認證；不捏造 RFC 專屬錯誤碼。|【RFC 明文 MUST NOT】＋【未規定／UNSPECIFIED（錯誤碼）】`rfc6749.md` §2.3.1 L919-L924、§5.2 L2517-L2542。|
|AUTH-N03|public client 送出共享 embedded `client_secret` 並要求用它識別 client。|不得依賴 public client authentication 識別 client；政策拒絕共享 secret 路徑。|【RFC 明文 MUST NOT】＋【實作推論（拒絕實作）】`rfc6749.md` §2.3 L874-L877、§10.1 L3028-L3033。|
|AUTH-N04|同一請求同時使用 Basic header 與 body `client_id`/`client_secret`。|拒絕，屬多個認證方法／credentials。|【RFC 明文 MUST NOT】＋【RFC 明文（`invalid_request` 定義）】`rfc6749.md` §2.3 L879-L880、§5.2 L2525-L2530。|
|AUTH-N05|重複 `client_id` 或 `client_secret` 參數。|拒絕；參數不得重複。|【RFC 明文 MUST NOT】＋【RFC 明文（錯誤定義）】`rfc6749.md` §3.2 L1221-L1224、§5.2 L2525-L2530。|
|AUTH-N06|非 POST 或非 TLS 的 token endpoint 請求。|拒絕。|【RFC 明文 MUST】`rfc6749.md` §3.2 L1213-L1219。|
|AUTH-N07|Basic `Authorization` header 憑證錯誤。|回 `invalid_client`、HTTP 401，且 `WWW-Authenticate` 與使用 scheme 相符。|【RFC 明文 MUST】＋【RFC 明文（錯誤定義）】`rfc6749.md` §5.2 L2532-L2542。|
|AUTH-N08|無 Authorization header 的一般認證失敗。|回 `invalid_client`；HTTP 401 為 MAY，不升級為一律 MUST。|【RFC 明文（錯誤定義）】＋【RFC 明文 MAY】`rfc6749.md` §5.2 L2532-L2536。|
|AUTH-N09|public client 嘗試 client_credentials grant。|拒絕；client_credentials grant MUST only confidential clients。|【RFC 明文 MUST】`rfc6749.md` §4.4 L2287-L2288。|
|AUTH-N10|public client 的 authorization request 缺 `code_challenge`（AS 要求 PKCE）。|authorization endpoint 回 `invalid_request`。|【RFC 明文 MUST】`rfc7636.md` §4.4.1 L502-L507；`rfc9700.md` §2.1.1 L293-L294。|
|AUTH-N11|token request 的 `code_verifier` 與原 `code_challenge` 不符。|回 `invalid_grant`。|【RFC 明文 MUST】`rfc7636.md` §4.6 L561-L564。|
|AUTH-N12|authorization request 無 `code_challenge`，但 token request 卻帶 `code_verifier`。|AS 拒絕；防 PKCE downgrade。|【RFC 明文 MUST】`rfc9700.md` §4.8.2 L1500-L1522。|
|AUTH-N13|client 有能力 S256 卻選 plain，或嘗試由 S256 降級至 plain。|拒降級／政策不新採 plain；S256 優先。|【RFC 明文 MUST】＋【RFC 明文 MUST NOT】＋【RFC 明文 SHOULD NOT】`rfc7636.md` §4.2 L437-L447、§7.2 L722-L757。|
|AUTH-N14|public client 取得 refresh token 時未配置 sender-constraint 或 rotation。|不得以此方法簽發／通過配置檢查。|【RFC 明文 MUST】`rfc9700.md` §2.2.2 L386-L389、§4.14.2 L1983-L2001。|
|AUTH-N15|DPoP proof 無效，或 refresh 使用非原本綁定金鑰。|拒絕；無效 DPoP proof 對應 `invalid_dpop_proof`，refresh 金鑰不符應被拒絕。|【RFC 明文 MUST】`rfc9449.md` §5 L527-L561、L610-L621。|
|AUTH-N16|把 DPoP proof 當成 client authentication、不提供其他適用認證（confidential client）。|不得僅因 DPoP proof 視為完成 client authentication。|【RFC 明文（明確否定）】`rfc9449.md` §1 L144-L148、§3 L327-L332。|
|AUTH-N17|成功 token response 缺少 `Cache-Control: no-store` 或 `Pragma: no-cache`。|測試失敗；兩者皆為 MUST。|【RFC 明文 MUST】`rfc6749.md` §5.1 L2476-L2480。|

#### 6.3 遷移

|ID|案例|預期|標示與證據|
|---|---|---|---|
|MIG-P01|遷移前盤點所有註冊，將 SPA／mobile 與 server integration 分開，移除 public client 共享 secret，server integration 保留可安全保管的憑證或改用非對稱。|盤點無 public client 依賴共享 secret；server integration 採支援方法。|【RFC 明文 MUST NOT】＋【RFC 明文 RECOMMENDED】＋【實作推論】`rfc6749.md` §10.1 L3028-L3033；`rfc9700.md` §2.5 L445-L457。|
|MIG-P02|既有 confidential password clients 切至 TLS Basic（或其他安全方法）；舊 body 只能作 Basic 不可用時相容路徑。|新請求使用單一方法；body 不被列為首選。|【RFC 明文 MUST】＋【RFC 明文 NOT RECOMMENDED】`rfc6749.md` §2.3.1 L884-L892、L919-L924。|
|MIG-P03|公開 client 切至 authorization code + PKCE S256，並移除打包物中的 `client_secret`；refresh token 啟用 rotation 或 sender-constraint。|無 secret 可被擷取，PKCE 與 refresh 控制生效。|【RFC 明文 MUST】＋【RFC 明文 MUST NOT】＋【RFC 明文（安全判斷）】`rfc6749.md` §2.1 L825-L836、§10.1 L3028-L3033；`rfc9700.md` §2.1.1 L293-L330、§4.14.2 L1983-L2001。|
|MIG-P04|機密 client 憑證輪替：新憑證生效、舊憑證依本地政策撤銷，並確認既有 refresh token 的綁定與撤銷行為。|輪替與撤銷可執行；不把未規定的週期或重疊牆時間當 RFC 值。|【RFC 明文（輪替理由）】＋【未規定／UNSPECIFIED】`rfc6749.md` §3.2.1 L1239-L1248；`rfc9449.md` §5 L637-L649。|
|MIG-N01|遷移期間短暫允許 query string `client_secret` 或舊 SPA secret 後門。|仍須拒絕；MUST NOT 不因遷移期失效。|【RFC 明文 MUST NOT】`rfc6749.md` §2.3.1 L919-L924、§2.2 L842-L844。|
|MIG-N02|相容期同時送 Basic 與 body 憑證。|拒絕；單次請求多方法為 MUST NOT。|【RFC 明文 MUST NOT】`rfc6749.md` §2.3 L879-L880、§5.2 L2525-L2530。|
|MIG-N03|以 `client_id` 作為遷移兼容認證，或只在日誌層阻擋 query secret 但實際仍驗證。|測試失敗；id 不得單獨認證，query 不得進入有效認證。|【RFC 明文 MUST NOT】`rfc6749.md` §2.2 L840-L845、§2.3.1 L919-L924。|
|MIG-U01|要求固定遷移截止日、secret 最長有效秒數、重新簽發緩衝秒數、特定 KDF 或精確驗證順序。|不得宣稱 RFC 強制；由平台風險政策決定並清楚標示。|【未規定／UNSPECIFIED】`rfc6749.md` §3.2.1 L1239-L1248；`rfc7636.md` §4.4 L490-L498。|

## Evidence

- `rfc6749.md` §2.1 L761-L789：client type 定義、AS SHOULD NOT 假設、分散式元件 SHOULD 分開註冊。
- `rfc6749.md` §2.1 L808-L836：web／user-agent／native profiles 與憑證暴露。
- `rfc6749.md` §2.2 L840-L850：`client_id` 非 secret、MUST NOT 單獨認證、大小未定義且 SHOULD 文件化。
- `rfc6749.md` §2.3 L864-L880：認證方式、public client MAY／MUST NOT、單一方法 MUST NOT 多用。
- `rfc6749.md` §2.3.1 L884-L942：Basic MUST/MUST、body NOT RECOMMENDED、query MUST NOT、TLS／防暴力 MUST。
- `rfc6749.md` §2.3.2 L944-L950：其他 HTTP scheme 的 identifier 對應 MUST。
- `rfc6749.md` §3.2 L1208-L1224：endpoint URI query MAY、fragment MUST NOT、TLS/POST MUST、重複參數 MUST NOT。
- `rfc6749.md` §3.2.1 L1228-L1268：token endpoint 認證義務、refresh/code 綁定與輪替背景、`client_id` 用途。
- `rfc6749.md` §4.1.3 L1633-L1688：authorization code token request 的 client_id 與 server MUST 檢查。
- `rfc6749.md` §4.4 L2287-L2288：client_credentials grant MUST 僅 confidential。
- `rfc6749.md` §5.1 L2476-L2480：敏感回應 no-store/no-cache MUST。
- `rfc6749.md` §5.2 L2517-L2554：`invalid_request`、`invalid_client`、401/WWW-Authenticate、`invalid_grant`。
- `rfc6749.md` §6 L2650-L2696：refresh token 的 client 綁定與认证。
- `rfc6749.md` §10.1 L3010-L3047：用戶端憑證保密、native/user-agent 不得下發認證憑證、特定安裝 MAY 例外。
- `rfc6749.md` §10.2 L3055-L3062：能認證時 MUST 認證、不能時 redirect URI 登記等。
- `rfc6749.md` §10.10 L3277-L3283：防猜測與 2^-128 / 2^-160 機率。
- `rfc7636.md` §1 L213-L216：native binary secret 不可視為機密。
- `rfc7636.md` §4.1 L413-L429：verifier 長度與 entropy；此為 PKCE verifier，不是 client secret 固定長度。
- `rfc7636.md` §4.2 L437-L447：S256 MUST 條件與 plain 例外。
- `rfc7636.md` §4.3 L472-L481、§4.4 L485-L507、§4.6 L544-L564：challenge 綁定、`invalid_request`／`invalid_grant`。
- `rfc7636.md` §7.2 L722-L757：禁止降級、plain SHOULD NOT 用於新實作。
- `rfc9700.md` §1 L192-L204：更新需求與升級建議。
- `rfc9700.md` §2.1.1 L289-L338：public PKCE MUST、confidential RECOMMENDED、AS 支援與防降級。
- `rfc9700.md` §2.2.2 L386-L389、§4.14.2 L1975-L2022：public refresh sender-constraint/rotation MUST、scope/resource 綁定與輪替。
- `rfc9700.md` §2.5 L443-L457：可行時 SHOULD 強制認證、非對稱 RECOMMENDED。
- `rfc9700.md` §2.6 L497-L503：CORS MAY／authorization endpoint MUST NOT。
- `rfc9700.md` §4.8.2 L1500-L1525：PKCE downgrade MUST 緩解、無 challenge 卻有 verifier MUST 拒絕。
- `rfc9449.md` §1 L144-L148、§3 L327-L332：DPoP 非 client authentication。
- `rfc9449.md` §5 L527-L561、L610-L649：DPoP token request、public refresh 公鑰綁定、confidential 的 client-auth sender-constraint。
- `rfc9449.md` §11.11 L1538-L1548：DPoP 與 client authentication 無密碼學綁定。
- 原始檔雜湊與行號均由目前工作目錄 4 份 RFC 核對；未使用 corpus 外資料作為規範依據。

## Limitations

- 本結論僅相對於目前工作目錄四份檔案；「未規定／UNSPECIFIED」表示 corpus 未載，不是宣稱整個 OAuth 生態不存在其他規格。
- corpus 未包含動態註冊、mTLS、Private Key JWT 的完整協定文本；只引用 `rfc9700.md` 對其的 RECOMMENDED 描述，不杜撰欄位、演算法、訊息格式或錯誤碼。
- 未捏造固定秒數、secret 長度、錯誤碼、儲存技術或驗證順序；PKCE verifier 長度與 2^-128／2^-160 機率只依原文限定範圍引用，不轉用為其他門檻。
- RFC 6749 §10.1 允許 native app 特定安裝／裝置憑證的 MAY 例外，與 §2.3 禁止依賴 public client authentication 識別 client 須同時保留，不能互相抹除。
- 本報告為技術調查與實作交接材料，不宣稱為正式規範變更或密碼學宿主真實性證明。

### Explicit file locators

- `file:rfc6749.md:761-789` — 客戶端類型與分類邊界。
- `file:rfc6749.md:840-850` — `client_id` 非秘密。
- `file:rfc6749.md:864-950` — client authentication、Basic、body、URI 與其他方法。
- `file:rfc6749.md:1208-1224` — token endpoint TLS、POST、query/fragment 與重複參數。
- `file:rfc6749.md:1228-1268` — token endpoint 認證義務與 `client_id` 用途。
- `file:rfc6749.md:2476-2480` — 敏感回應快取標頭。
- `file:rfc6749.md:2517-2554` — `invalid_request`、`invalid_client`、`invalid_grant` 與 401 規則。
- `file:rfc6749.md:3028-3033` — native/user-agent 憑證下發限制與安裝例外。
- `file:rfc6749.md:3277-3283` — 防猜測與機率上界。
- `file:rfc7636.md:437-447` — S256 與 plain 邊界。
- `file:rfc7636.md:502-507` — 缺少 challenge 的 `invalid_request`。
- `file:rfc7636.md:544-564` — verifier 驗證與 `invalid_grant`。
- `file:rfc7636.md:722-757` — PKCE downgrade 與 plain 建議。
- `file:rfc9449.md:144-148` — DPoP 非 client authentication。
- `file:rfc9449.md:527-561` — DPoP token request 與錯誤。
- `file:rfc9449.md:610-621` — public client refresh token 綁定公鑰。
- `file:rfc9700.md:289-338` — public PKCE 與 AS 義務。
- `file:rfc9700.md:386-389` — public refresh token 防 replay。
- `file:rfc9700.md:443-457` — client authentication 與非對稱建議。
- `file:rfc9700.md:1500-1522` — PKCE downgrade 緩解。
- `file:rfc9700.md:1975-2022` — refresh token 綁定、rotation 與到期裁量。
