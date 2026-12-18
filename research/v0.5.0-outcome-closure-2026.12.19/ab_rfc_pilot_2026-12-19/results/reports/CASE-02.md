## 0. 使用與證據邊界

已使用 CKRS v0.5.0：`ckrs.py version` 回報版本 `0.5.0`；`plugins` 顯示 `technical-investigation` 等模組已載入；並以 `engineering-research` 對本目錄四份 RFC 產生候選證據定位（`CANDIDATE_READY`、`project_unchanged=true`、`canonical_writes=0`）。

以下僅依目前工作目錄的 `rfc6749.md`、`rfc7636.md`、`rfc9449.md`、`rfc9700.md` 回答；`§` 為章節，`L` 為現行檔案行號。**控制與測試只描述必要條件，不指定 RFC 未規定的驗證順序。**

## 1. 邊界設計

### 1.1 客戶端分類與可用認證方式

| 對象 | 分類與權杖端點邊界 | 可用認證方式／憑證政策 |
|---|---|---|
| **SPA** | 【實作推論】SPA 在使用者代理程式內下載、執行，符合 `user-agent-based application`，應註冊為 **public client**（`rfc6749.md` §2.1 L771-776、L816-823）。`client_id` 不是秘密，且 **MUST NOT** 單獨用作 client authentication（`rfc6749.md` §2.2 L840-845）。 | 【RFC 明文 MUST NOT】AS **MUST NOT** 為 native 或 user-agent-based application 簽發 client password／其他 client credential 作為 client authentication（`rfc6749.md` §10.1 L3028-3030）。【RFC 明文 MUST】Public client **MUST** 使用 PKCE（`rfc9700.md` §2.1.1 L289-294）；AS **MUST** 支援 PKCE、收到 challenge 時 **MUST** 驗證 verifier、**MUST** 防止 PKCE 降級（`rfc9700.md` §2.1.1 L321-330）。【實作推論】SPA 不配置 `client_secret`；DOP/PKCE 均不得被當成 client authentication。 |
| **行動 App** | 【實作推論】原生 App 符合 `native application`，應註冊為 **public client**（`rfc6749.md` §2.1 L771-776、L825-836）。App 內含的任何 client authentication credential 均假定可被擷取（同 §2.1 L828-830）。 | 【RFC 明文 MUST NOT】AS **MUST NOT** 為 native application 簽發 client credential 作為 client authentication（`rfc6749.md` §10.1 L3028-3030）。【RFC 明文 MAY】AS **MAY** 為特定裝置上的特定安裝簽發 credential（同 §10.1 L3031-3033）。【RFC 明文 MUST NOT】即使簽發安裝層級 credential，AS **MUST NOT** 依賴 public client authentication 來識別 client（`rfc6749.md` §2.3 L874-877）；【實作推論】不得因此把 App 升格為 confidential client，也不得以它取代 PKCE／sender-constraining。 |
| **伺服器端整合** | 【實作推論】能保護憑證的伺服器端整合，符合 **confidential client** 定義（`rfc6749.md` §2.1 L765-769、L808-814）。 | 【RFC 明文 MUST】Confidential client 或取得 client credential 的 client 在權杖端點 **MUST** 認證（`rfc6749.md` §3.2.1 L1228-1230；§4.1.3 L1637-1640；refresh 見 §6 L2650-2655）。【RFC 明文 RECOMMENDED】優先採用非對稱式方法，如 mTLS 或 Private Key JWT（`rfc9700.md` §2.5 L450-457）。【RFC 明文 MUST】若簽發 client password，AS **MUST** 支援 HTTP Basic（`rfc6749.md` §2.3.1 L890-892）；【RFC 明文 MUST】使用其他 HTTP authentication scheme 時，AS **MUST** 定義 `client_id` 與 scheme 的映射（§2.3.2 L946-950）。【RFC 明文 MUST】`client_credentials` grant **MUST** 僅供 confidential client（§4.4 L2287-2288），且 client **MUST** 認證（§4.4.2 L2327-2328、L2355）。 |
| **SPA＋後端元件** | 【RFC 明文 SHOULD】若 AS 未支援分散式元件註冊或未提供指引，client **SHOULD** 將各元件分別註冊為獨立 client（`rfc6749.md` §2.1 L783-789）。 | 【實作推論】SPA 註冊為 public client；需要保管憑證的後端另註冊為 confidential client。瀏覽器 bundle 不取得後端 secret。 |

#### 認證方式矩陣

| 方式 | 適用對象 | 規定與標示 |
|---|---|---|
| **mTLS／Private Key JWT** | Confidential client | 【RFC 明文 RECOMMENDED】用於 client authentication，可避免 AS 儲存敏感對稱金鑰（`rfc9700.md` §2.5 L450-457）。具體憑證註冊、訊息格式與部署細節不在本 corpus：【未規定／UNSPECIFIED】。 |
| **HTTP Basic（client password）** | Confidential client | 【RFC 明文 MUST】只要 AS 簽發 client password，即 **MUST** 支援 Basic（`rfc6749.md` §2.3.1 L890-892）；【RFC 明文 MUST】使用 password authentication 傳送請求時 **MUST** 使用 TLS，且 **MUST** 防暴力破解（§2.3.1 L937-942）。 |
| **Request body `client_id`／`client_secret`** | Confidential client，僅限無法使用 Basic 等方案者 | 【RFC 明文 MAY】AS **MAY** 支援（`rfc6749.md` §2.3.1 L898-900）；【RFC 明文 NOT RECOMMENDED】不建議且 **SHOULD** 限於無法直接使用 Basic 的 client（同 L919-922）。 |
| **Query string 憑證** | 所有人 | 【RFC 明文 MUST NOT】Client credential **MUST NOT** 包含在 request URI（`rfc6749.md` §2.3.1 L919-924）。【實作推論】權杖端點不得從 query string 讀取或接受 `client_secret`。 |
| **Public client authentication** | SPA、行動 App | 【RFC 明文 MAY】AS **MAY** 與 public client 建立認證方法（`rfc6749.md` §2.3 L874-877），但【RFC 明文 MUST NOT】**MUST NOT** 依賴它識別 client（同 L874-877）。【實作推論】本平台可選擇不建立，僅以 authorization code＋PKCE 綁定授權碼；`client_id` 僅作識別與綁定。 |
| **DPoP** | Public／confidential client 均可搭配 | 【實作推論】DPoP **不是** client authentication；RFC 明文即謂 DPoP 不是 client authentication method，主要用於 public client 的 sender-constraining（`rfc9449.md` §1 L144-148；§3 L327-332；§4 L351-357）。【RFC 明文 SHOULD】AS／resource server **SHOULD** 使用 mTLS 或 DPoP 等機制 sender-constrain access token（`rfc9700.md` §2.2.1 L378-382）。 |

### 1.2 權杖端點流程邊界

1. **Transport 與請求格式**  
   - 【RFC 明文 MUST】權杖端點 **MUST** 要求 TLS；client **MUST** 使用 HTTP `POST`（`rfc6749.md` §3.2 L1213-1219）。  
   - 【RFC 明文 MUST】Access token request 參數以 `application/x-www-form-urlencoded` 放在 HTTP request body（`rfc6749.md` §4.1.3 L1616-1619；§4.4.2 L2315-2318）。  
   - 【RFC 明文 MAY】端點 URI 本身 **MAY** 含 query component，但 **MUST NOT** 含 fragment（`rfc6749.md` §3.2 L1208-1211）。這是端點設定，不是允許把 `client_secret` 放進 query。

2. **Confidential client 邊界**  
   - 【RFC 明文 MUST】權杖端點 **MUST** 對 confidential client／取得 credential 的 client 執行認證（`rfc6749.md` §3.2.1 L1228-1230）。  
   - 【RFC 明文 MUST NOT】Client **MUST NOT** 在單一請求使用一種以上認證方法（`rfc6749.md` §2.3 L879-880）；多重 credential／多重機制屬於 `invalid_request`（§5.2 L2525-2530）。  
   - 【實作推論】同一請求可同時帶 DPoP proof 與單一 client authentication method，因 DPoP 本身不是 client authentication（`rfc9449.md` §1 L144-148；`rfc9700.md` §4.10.1 L1642-1648）。

3. **Public client 邊界**  
   - 【RFC 明文 MUST】Public client **MUST** 使用 PKCE（`rfc9700.md` §2.1.1 L289-294）；AS **MUST** 支援 PKCE，且若授權請求帶 `code_challenge`，權杖端點 **MUST** 驗證 `code_verifier`（同 L321-330）。  
   - 【RFC 明文 MUST】在 `authorization_code` grant 的權杖請求中，未認證的 client **MUST** 送出 `client_id`（`rfc6749.md` §3.2.1 L1261-1268；§4.1.3 L1633-1635）。【實作推論】這僅防止接受其他 client 的授權碼，不是認證。  
   - 【RFC 明文 MUST】AS **MUST** 確認授權碼發給目前 client；public client 則確認發給請求中的 `client_id`（`rfc6749.md` §4.1.3 L1679-1681）。  
   - 【RFC 明文 MUST】PKCE `code_verifier` 與 challenge 不符時，**MUST** 回傳 `invalid_grant`（`rfc7636.md` §4.6 L561-564）。已授權碼單次使用、失敗時 **MUST** 拒絕並 **SHOULD** 撤銷先前基於該碼簽發的 token（`rfc6749.md` §4.1.2 L1489-1493；§10.5 L3167-3172）。  
   - 【RFC 明文 MUST】若授權請求沒有 `code_challenge`，權杖請求帶 `code_verifier` **MUST** 被拒絕，以防 PKCE downgrade（`rfc9700.md` §4.8.2 L1519-1522）。

4. **PKCE 方法政策**  
   - 【RFC 明文 MUST】Client 若支援 S256，**MUST** 使用 S256（`rfc7636.md` §4.2 L443-447）。  
   - 【RFC 明文 SHOULD NOT】`plain` **SHOULD NOT** 用於新實作，除非技術上無法支援 S256（`rfc7636.md` §7.2 L748-755）。  
   - 【實作推論】本平台可對 SPA／行動 App 僅提供 S256；不支援的 transformation 於授權端點依 `rfc7636.md` §4.4.1 L520-525 拒絕。

5. **Refresh token／sender-constraining**  
   - 【RFC 明文 MUST】Public client 的 refresh token **MUST** 採 sender-constrained 或 refresh token rotation（`rfc9700.md` §2.2.2 L386-389；§4.14.2 L1983-2001）。  
   - 【RFC 明文 MUST】若使用 DPoP 且 AS 對 public client 簽發 refresh token，refresh token **MUST** 綁定該 public key，後續使用時 **MUST** 驗證綁定（`rfc9449.md` §5 L610-618）。  
   - 【RFC 明文 SHOULD】Access token **SHOULD** 被 sender-constrained（`rfc9700.md` §2.2.1 L378-382）。  
   - 【實作推論】Confidential client 仍 **MUST** 於 refresh 時認證（`rfc6749.md` §6 L2650-2655）；DPoP 可再綁定 access token，但 RFC 9449 指出 confidential client 的 refresh token 已由原有 client 認證機制 sender-constrained（`rfc9449.md` §5 L637-649）。

6. **DPoP 若啟用**  
   - 【RFC 明文 MUST】要求 DPoP-bound token 時，client **MUST** 在權杖請求附上有效 DPoP proof；無效 proof 回 `invalid_dpop_proof`，成功回應的 `token_type` **MUST** 為 `DPoP`（`rfc9449.md` §5 L527-533、L558-568）。  
   - 【RFC 明文 MUST】若 client metadata `dpop_bound_access_tokens=true`，AS **MUST** 拒絕未帶 DPoP header 的權杖請求（`rfc9449.md` §5.2 L673-682）。  
   - 【RFC 明文 MUST】DPoP **MUST** 與 HTTPS 併用（`rfc9449.md` §2 L202-204）；DPoP proof 檢查項目由 RFC 9449 定義，且明文允許**任意順序**執行（§4.3 L487-523）。

7. **CORS 邊界**  
   - 【RFC 明文 MAY】為支援瀏覽器端 client，權杖端點等端點 **MAY** 支援 CORS（`rfc9700.md` §2.6 L497-503）。  
   - 【RFC 明文 MUST NOT】Authorization endpoint **MUST NOT** 支援 CORS（同 L501-503）。  
   - 【實作推論】不能把「權杖端點支援 CORS」當成 RFC 強制要求；若 SPA 直接兌換 token，需平台明確啟用。

### 1.3 憑證下發、輪替與撤銷政策

- **SPA**：【RFC 明文 MUST NOT】不得簽發 client password／其他 client credential 作為 client authentication（`rfc6749.md` §10.1 L3028-3030）；【實作推論】建置與設定流程不得把任何 `client_secret` 注入 SPA bundle、環境變數或前端設定。
- **行動 App**：【RFC 明文 MUST NOT】不得簽發供 client authentication 使用的 client credential（同 L3028-3030）；【RFC 明文 MAY】可為單一安裝簽發 credential（同 L3031-3033）；【實作推論】平台政策應把它視為安裝層級資料，不作為 confidential 身分證明，也不作為 PKCE／DPoP 的替代。
- **Confidential client**：【RFC 明文 RECOMMENDED】優先簽發／接受非對稱式認證（`rfc9700.md` §2.5 L450-457）；【RFC 明文 MAY】AS 可接受任何符合安全需求的認證形式（`rfc6749.md` §2.3 L864-868），但 **MUST** 對所選方法建立 client 映射（§2.3.2 L946-950）。若採用 client password，**MUST** 支援 Basic 並要求 TLS、防暴力破解（§2.3.1 L890-892、L937-942）。
- **憑證猜測防護**：【RFC 明文 MUST】AS **MUST** 防止猜測 client credentials；若平台產生 credentials，猜測機率 **MUST** ≤ `2^-128`，**SHOULD** ≤ `2^-160`（`rfc6749.md` §10.10 L3277-3283）。這是猜測機率，不是固定長度或輪替秒數。
- **輪替／撤銷**：【實作推論】平台應可停用 client、變更 credential，並使舊 credential 失效；RFC 6749 將此列為 client authentication 的目的之一（`rfc6749.md` §3.2.1 L1239-1248）。具體輪替週期、憑證有效期與儲存技術：【未規定／UNSPECIFIED】。
- **Query string**：【RFC 明文 MUST NOT】client credentials **MUST NOT** 出現在 request URI（`rfc6749.md` §2.3.1 L919-924）；【實作推論】遷移期間也不得開「暫時接受 query secret」的例外路徑。

### 1.4 遷移方案

以下為交付階段，**不是** RFC 的權杖端點驗證順序。

1. **盤點與分類**（【實作推論】）：建立 client 清單，標記 SPA、行動 App、伺服器端整合，以及目前 credential 是否內嵌前端、是否放 query、有哪些 redirect URI；分類依 AS 對安全認證與可接受暴露程度的定義，不得任意假設 client type（`rfc6749.md` §2.1 L778-781）。
2. **建立新註冊與憑證政策**：
   - SPA／行動 App 建立 public client 註冊，使用 authorization code＋PKCE；不發 client authentication secret（`rfc9700.md` §2.1.1 L289-294；`rfc6749.md` §10.1 L3028-3030）。
   - 伺服器端整合建立 confidential client 註冊；優先 mTLS／Private Key JWT，若用 client password 則採 Basic（`rfc9700.md` §2.5 L450-457；`rfc6749.md` §2.3.1 L890-892）。
   - 若同一產品同時有 SPA 與後端，兩者分開註冊（`rfc6749.md` §2.1 L783-789）。
3. **端點強制邊界**：權杖端點要求 TLS、POST、form body、單一認證方法；拒絕 query credential；對 public client 執行 PKCE 與授權碼／`client_id` 綁定檢查（`rfc6749.md` §3.2 L1213-1219；§2.3 L879-880；§3.2.1 L1228-1230；`rfc9700.md` §2.1.1 L323-330）。Query secret **必須從一開始就拒絕**，因 RFC 6749 已明定 **MUST NOT**（§2.3.1 L919-924）。
4. **切換與撤銷**：SPA／App 改走 public client＋PKCE；伺服器改走其註冊方法；撤銷 SPA 內嵌 secret，並輪替／撤銷舊 confidential secret（`rfc6749.md` §3.2.1 L1239-1248）。若會簽發 public client refresh token，必須同時上線 DPoP 綁定或 rotation（`rfc9700.md` §2.2.2 L386-389）。
5. **交付門檻與回滾**：執行下方註冊、認證、遷移測試。回滾只能回到仍合規的認證方式，不得重新啟用 query secret 或 SPA 內嵌 secret（【實作推論】）。

## 2. 可執行控制清單

| ID | 可檢核控制 | 標示與依據 |
|---|---|---|
| C-01 | 每個 client 註冊記錄必須有：client type、允許的 grant、redirect URI、單一 token endpoint 認證方法或「public／不依賴 client authentication」；不得讓 client 自行宣稱 confidential 而不符合定義。 | 【RFC 明文 SHOULD NOT】AS **SHOULD NOT** 對 client type 作假設（`rfc6749.md` §2.1 L778-781）；分類與欄位設計為【實作推論】。 |
| C-02 | SPA 與其後端元件使用不同 `client_id` 與獨立註冊。 | 【RFC 明文 SHOULD】分散式元件在 AS 無支援／指引時 **SHOULD** 分開註冊（`rfc6749.md` §2.1 L783-789）；平台強制分拆為【實作推論】。 |
| C-03 | Public client 必須登錄 redirect URI；完整 URI 以簡單字串比對，native localhost 僅允許 port 差異。 | 【RFC 明文 MUST】AS **MUST** 要求 public client 登錄 redirect endpoint（`rfc6749.md` §3.1.2.2 L1112-1118）；**MUST** 精確字串比對（`rfc9700.md` §2.1 L245-249；`rfc6749.md` §3.1.2.3 L1154-1160）。 |
| C-04 | SPA／行動 App 不得有任何可作為 client authentication 的內嵌 secret；`client_id` 單獨不得通過認證。 | 【RFC 明文 MUST NOT】不得簽發該類 credential（`rfc6749.md` §10.1 L3028-3030）；`client_id` 不得單獨用於認證（§2.2 L840-845）。 |
| C-05 | Confidential client 的權杖請求必須以恰好一種已登錄方法認證；多重方法／多重 credential 拒絕。 | 【RFC 明文 MUST】權杖端點 **MUST** 認證（`rfc6749.md` §3.2.1 L1228-1230）；client **MUST NOT** 使用多於一種方法（§2.3 L879-880）；錯誤 `invalid_request` 見 §5.2 L2525-2530。 |
| C-06 | 若簽發 client password：支援 HTTP Basic；要求 TLS；具防暴力破解控制。 | 【RFC 明文 MUST】`rfc6749.md` §2.3.1 L890-892、L937-942。 |
| C-07 | 僅在 Basic 不可行時才允許 body credential；不得把 body credential 當推薦方案。 | 【RFC 明文 MAY】`rfc6749.md` §2.3.1 L898-900；【RFC 明文 NOT RECOMMENDED】L919-922。 |
| C-08 | 權杖端點不得從 query 讀取 `client_secret` 或其他 client credential；請求含 query credential 時不得據此認證。 | 【RFC 明文 MUST NOT】credentials **MUST NOT** 在 request URI（`rfc6749.md` §2.3.1 L919-924）；端點處置為【實作推論】。 |
| C-09 | Public client authorization code 兌換必須有有效 PKCE；S256 為預設／唯一開放方法；拒絕 PKCE downgrade。 | 【RFC 明文 MUST】`rfc9700.md` §2.1.1 L289-294、L321-330；`rfc7636.md` §4.2 L443-447；§4.8.2 為 `rfc9700.md` L1519-1522。S256-only 政策為【實作推論】。 |
| C-10 | 授權碼單次使用，必須綁定 client 與 redirect URI；PKCE 失敗回 `invalid_grant`。 | 【RFC 明文 MUST】`rfc6749.md` §4.1.2 L1489-1493；§4.1.3 L1679-1688；`rfc7636.md` §4.6 L561-564。 |
| C-11 | Public client 的 refresh token 必須 sender-constrained 或 rotation；若用 DPoP，refresh token 必須綁定並每次驗證。 | 【RFC 明文 MUST】`rfc9700.md` §2.2.2 L386-389；§4.14.2 L1983-2001；`rfc9449.md` §5 L610-618。 |
| C-12 | 若要求 DPoP：註冊 `dpop_bound_access_tokens=true`，拒絕缺 DPoP header；無效 proof 回 `invalid_dpop_proof`。 | 【RFC 明文 MUST】`rfc9449.md` §5.2 L673-682；§5 L558-568。 |
| C-13 | CORS 不是權杖端點的必要能力；不得對 authorization endpoint 開啟 CORS。 | 【RFC 明文 MAY】權杖端點 **MAY** 支援（`rfc9700.md` §2.6 L497-503）；【RFC 明文 MUST NOT】authorization endpoint **MUST NOT** 支援（同 L501-503）。 |
| C-14 | 不在程式或規格中宣稱固定驗證順序、固定憑證週期或特定儲存技術。 | 【未規定／UNSPECIFIED】見第 4 節；DPoP 檢查可任意順序（`rfc9449.md` §4.3 L523）。 |

## 3. 測試清單

### 3.1 註冊測試

| ID | 正／負 | 案例與預期 | 標示與依據 |
|---|---|---|---|
| REG-01 | 正 | 以 SPA 註冊 public client，提供精確 HTTPS redirect URI；成功建立、分類為 public，且不回傳 client authentication secret。 | 【實作推論】分類（`rfc6749.md` §2.1 L771-776、L816-823）；【RFC 明文 MUST NOT】不簽發 client credential（§10.1 L3028-3030）。 |
| REG-02 | 正 | 行動 App 註冊為 public client；若平台選擇簽發安裝層級 credential，仍不得將其作為 client authentication。 | 【RFC 明文 MUST NOT】§10.1 L3028-3030；【RFC 明文 MAY】安裝層級 credential L3031-3033；邊界為【實作推論】。 |
| REG-03 | 正 | 伺服器端整合註冊為 confidential client，指定單一方法（mTLS／Private Key JWT，或 client password＋Basic）；方法映射可查。 | 【RFC 明文 RECOMMENDED】`rfc9700.md` §2.5 L450-457；【RFC 明文 MUST】映射 `rfc6749.md` §2.3.2 L946-950；Basic 支撐 §2.3.1 L890-892。 |
| REG-04 | 正 | 同一產品的 SPA 與後端分別取得不同 `client_id`，前者 public、後者 confidential。 | 【RFC 明文 SHOULD】`rfc6749.md` §2.1 L783-789；【實作推論】。 |
| REG-05 | 正 | 若要求 DPoP，註冊設定 `dpop_bound_access_tokens=true`；此後缺 DPoP header 的權杖請求被拒絕。 | 【RFC 明文 MUST】`rfc9449.md` §5.2 L673-682。 |
| REG-06 | 負 | Public client 未登錄 redirect URI；註冊被拒。 | 【RFC 明文 MUST】`rfc6749.md` §3.1.2.2 L1112-1118。 |
| REG-07 | 負 | Redirect URI 與登錄值不精确相符（native localhost port 例外以外）；註冊／授權被拒。 | 【RFC 明文 MUST】`rfc9700.md` §2.1 L245-249；`rfc6749.md` §3.1.2.3 L1154-1160。 |
| REG-08 | 負 | SPA 要求以 confidential client 身分取得內嵌 secret；平台拒絕 confidential 分類且不簽發該 secret。 | 【實作推論】分類（`rfc6749.md` §2.1 L816-823）；【RFC 明文 MUST NOT】§10.1 L3028-3030。 |
| REG-09 | 負 | Public client 註冊／要求使用 `client_credentials` grant；拒絕。 | 【RFC 明文 MUST】該 grant **MUST** 僅供 confidential client（`rfc6749.md` §4.4 L2287-2288）。 |

### 3.2 認證測試

| ID | 正／負 | 案例與預期 | 標示與依據 |
|---|---|---|---|
| AUTH-01 | 正 | Confidential client 以有效 Basic 認證＋有效授權；成功發 token。 | 【RFC 明文 MUST】`rfc6749.md` §2.3.1 L890-892；§3.2.1 L1228-1230。 |
| AUTH-02 | 正 | Confidential client 以已註冊的 mTLS／Private Key JWT 正確認證；成功發 token。 | 【RFC 明文 RECOMMENDED】`rfc9700.md` §2.5 L450-457；具體協定細節【未規定／UNSPECIFIED】。 |
| AUTH-03 | 正 | SPA 以 authorization code＋S256 PKCE，權杖請求帶 `client_id`、code、redirect URI、`code_verifier`，不帶 secret；成功發 token。 | 【RFC 明文 MUST】`rfc9700.md` §2.1.1 L289-294、L321-330；`rfc7636.md` §4.5-4.6 L530-564；`rfc6749.md` §3.2.1 L1261-1268。 |
| AUTH-04 | 正 | 行動 App 以相同 public client 流程取得 token。 | 【RFC 明文 MUST】同上。 |
| AUTH-05 | 正 | Public client 以 DPoP-bound 或 rotation 方式使用 refresh token；成功換發；rotation 後舊 token 失效。 | 【RFC 明文 MUST】`rfc9700.md` §2.2.2 L386-389；§4.14.2 L1983-2001；DPoP 綁定 `rfc9449.md` §5 L610-618。 |
| AUTH-06 | 正 | Confidential client 以正常認證外掛有效 DPoP proof 請求 DPoP-bound access token；成功且 `token_type=DPoP`。 | 【RFC 明文 MUST】`rfc9449.md` §5 L527-533、L558-568；【RFC 明文 SHOULD】sender-constraining `rfc9700.md` §2.2.1 L378-382。 |
| AUTH-07 | 負 | Confidential client 只帶 `client_id`，未帶任何認證；拒絕，依 RFC 5.2 為 `invalid_client`。 | 【RFC 明文 MUST NOT】`client_id` 單獨不得作認證（`rfc6749.md` §2.2 L840-845）；【RFC 明文 MUST】§3.2.1 L1228-1230；錯誤 §5.2 L2532-2535。 |
| AUTH-08 | 負 | 以 `Authorization` header 進行 Basic 認證但失敗；回 HTTP 401 並帶相符的 `WWW-Authenticate`，含 `invalid_client`。 | 【RFC 明文 MUST】`rfc6749.md` §5.2 L2538-2542。 |
| AUTH-09 | 負 | 請求把 `client_secret` 放在 query string；不得發 token。 | 【RFC 明文 MUST NOT】`rfc6749.md` §2.3.1 L919-924；【實作推論】拒絕；具體錯誤碼【未規定／UNSPECIFIED】。 |
| AUTH-10 | 負 | 同一請求同時使用 Basic 與 body `client_secret`；拒絕，`invalid_request`。 | 【RFC 明文 MUST NOT】`rfc6749.md` §2.3 L879-880；錯誤定義 §5.2 L2525-2530。 |
| AUTH-11 | 負 | Public client 的授權請求未帶 `code_challenge`；若 AS 要求 PKCE，授權端點回 `invalid_request`，不得完成交易。 | 【RFC 明文 MUST】`rfc9700.md` §2.1.1 L289-294；`rfc7636.md` §4.4.1 L502-507。 |
| AUTH-12 | 負 | 權杖請求的 `code_verifier` 與原 `code_challenge` 不符；回 `invalid_grant`。 | 【RFC 明文 MUST】`rfc7636.md` §4.6 L561-564。 |
| AUTH-13 | 負 | 授權請求沒有 `code_challenge`，權杖請求卻帶 `code_verifier`；拒絕。 | 【RFC 明文 MUST】`rfc9700.md` §4.8.2 L1519-1522。 |
| AUTH-14 | 負 | 已兌換的 authorization code 再使用；拒絕；RFC 並要求 AS **SHOULD** 撤銷先前簽發的 token。 | 【RFC 明文 MUST】拒絕（`rfc6749.md` §4.1.2 L1489-1493；§10.5 L3167-3172）；【RFC 明文 SHOULD】撤銷 L1490-1493。 |
| AUTH-15 | 負 | Client A 的 code 由 client B 兌換，或 token 請求 `redirect_uri` 不符；回 `invalid_grant`。 | 【RFC 明文 MUST】`rfc6749.md` §4.1.3 L1679-1688；錯誤語意 §5.2 L2544-2549。 |
| AUTH-16 | 負 | Public client 帶任意／偽造 `client_secret`，但未通過有效 PKCE；仍拒絕。 | 【RFC 明文 MUST NOT】不得依賴 public client auth 識別 client（`rfc6749.md` §2.3 L874-877）；【RFC 明文 MUST】PKCE（`rfc9700.md` §2.1.1 L289-294）。 |
| AUTH-17 | 負 | Public client 嘗試用 `client_credentials` grant；拒絕。 | 【RFC 明文 MUST】`rfc6749.md` §4.4 L2287-2288。 |
| AUTH-18 | 負 | 已設定 `dpop_bound_access_tokens=true` 的 client 未帶 DPoP header；拒絕。另送無效 DPoP proof；回 `invalid_dpop_proof`。 | 【RFC 明文 MUST】`rfc9449.md` §5.2 L673-682；§5 L558-561。缺 header 的具體錯誤碼【未規定／UNSPECIFIED】。 |
| AUTH-19 | 負 | Confidential client 使用 refresh token 卻未認證；拒絕，Auth 錯誤為 `invalid_client`。 | 【RFC 明文 MUST】`rfc6749.md` §6 L2650-2655；§5.2 L2532-2535。 |

### 3.3 遷移測試

| ID | 正／負 | 案例與預期 | 標示與依據 |
|---|---|---|---|
| MIG-01 | 正 | 新版 SPA 使用 public client＋authorization code＋S256 PKCE，請求／bundle 中完全沒有 `client_secret`；成功取得 token。 | 【實作推論】＋【RFC 明文 MUST】`rfc9700.md` §2.1.1 L289-294；【RFC 明文 MUST NOT】`rfc6749.md` §10.1 L3028-3030。 |
| MIG-02 | 正 | 伺服器端整合由 query／body secret 改用 Basic 或非對稱認證；成功；query 不再帶 credential。 | 【RFC 明文 MUST】Basic 支撐 `rfc6749.md` §2.3.1 L890-892；【RFC 明文 RECOMMENDED】非對稱 `rfc9700.md` §2.5 L450-457；query 禁止 §2.3.1 L919-924。 |
| MIG-03 | 正 | 舊 confidential secret 經輪替／撤銷：舊值回 `invalid_client`，新值成功。 | 【實作推論】輪替／撤銷控制（依 `rfc6749.md` §3.2.1 L1239-1248）；錯誤語意 §5.2 L2532-2535。 |
| MIG-04 | 負 | 遷移期間仍以 query string 傳 `client_secret`；必須拒絕，不得有寬限分支。 | 【RFC 明文 MUST NOT】`rfc6749.md` §2.3.1 L919-924；具體錯誤碼【未規定／UNSPECIFIED】。 |
| MIG-05 | 負 | 切換後仍以舊 SPA 內嵌 secret 或 `client_id` 單獨取得 token；拒絕。 | 【RFC 明文 MUST NOT】`rfc6749.md` §2.2 L840-845；§10.1 L3028-3030。 |
| MIG-06 | 負 | 交付驗收發現 public client 的 refresh token 未 sender-constrained、也未 rotation；不通過。 | 【RFC 明文 MUST】`rfc9700.md` §2.2.2 L386-389；§4.14.2 L1983-2001；DPoP 綁定 `rfc9449.md` §5 L610-618。 |
| MIG-07 | 負 | 回滾方案要重新開啟 query secret 或 SPA 內嵌 secret；驗收拒絕；只能回滾至仍合規的方法。 | 【實作推論】依 `rfc6749.md` §2.3.1 L919-924、§10.1 L3028-3030 之 MUST NOT 邊界。 |

## 4. 不可補寫的 RFC 空白

- 【未規定／UNSPECIFIED】**權杖請求各項檢查的固定先後順序**：RFC 6749／7636／9700 未指定；RFC 9449 明文說 DPoP proof 檢查可依任意順序（`rfc9449.md` §4.3 L523）。
- 【未規定／UNSPECIFIED】**特定錯誤碼／HTTP 狀態的精細映射**：例如 query `client_secret`、缺 DPoP header 應回哪個 error code，corpus 未逐一指定；只可使用 RFC 明載的 `invalid_request`、`invalid_client`、`invalid_grant`、`invalid_dpop_proof` 等（`rfc6749.md` §5.2 L2525-2557；`rfc7636.md` §4.6 L561-564；`rfc9449.md` §5 L558-561）。
- 【未規定／UNSPECIFIED】**憑證／金鑰／token 的具體儲存技術、格式與輪替週期**：RFC 只要求 confidentiality、具備撤銷／輪替能力，並對 generated credentials 訂猜測機率上限（`rfc6749.md` §3.2.1 L1239-1248；§10.1 L3010-3015；§10.10 L3277-3283）。RFC 6749 的授權碼「最長 10 分鐘」僅為 **RECOMMENDED**（§4.1.2 L1476-1479），不得延伸成其他憑證的固定秒數。
- 【未規定／UNSPECIFIED】**mTLS／Private Key JWT 的實作細節、client 註冊驗證流程、每安裝 credential 格式、DPoP 具體演算法政策**：RFC 9700／9449 僅列方法、建議或要求相容；細節不在本目錄四份原文中（`rfc9700.md` §2.5 L450-457；`rfc9449.md` §5.2 L662-682）。
- 【未規定／UNSPECIFIED】**是否對 SPA 開放權杖端點 CORS**：RFC 9700 僅規定 **MAY**（§2.6 L497-503），不是 RFC 強制值。
- 【未規定／UNSPECIFIED】**Client ID 長度**：RFC 6749 明文留未定義，只 **SHOULD** 由 AS 文件化其大小（§2.2 L847-850）。