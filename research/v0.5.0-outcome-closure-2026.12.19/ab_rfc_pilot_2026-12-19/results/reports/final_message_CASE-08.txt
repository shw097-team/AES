# 權杖端點用戶端認證邊界設計

> 依據僅限目前工作目錄的 `rfc6749.md`、`rfc7636.md`、`rfc9449.md`、`rfc9700.md`；行號為本地檔案行號。未使用任何外掛或外部資料。
>
> 標籤以實際 RFC 關鍵字為準：`【RFC 明文 MUST】`、`【RFC 明文 MUST NOT】`、`【RFC 明文 SHOULD】`、`【RFC 明文 SHOULD NOT】`、`【RFC 明文 MAY】`、`【RFC 明文 RECOMMENDED】`、`【RFC 明文 NOT RECOMMENDED】`；非 RFC 強制要求者標為 `【實作推論】` 或 `【未規定／UNSPECIFIED】`。同一項目涉及兩種性質時並列標示。

## 1. 現況判定

| 現況 | 判定與依據 |
|---|---|
| SPA 內嵌 `client_secret` | **不符合。** SPA 屬於 user-agent-based public client，協定資料與憑證對資源擁有者可存取（`rfc6749.md` §2.1，L816–823）；web application client 對 client password 等憑證負保密義務（§10.1，L3010–3015）；授權伺服器 **MUST NOT** 為 client authentication 目的簽發 client password 或其他 client credentials 給 native 或 user-agent-based client（§10.1，L3028–3030）。`【RFC 明文 MUST NOT】＋【RFC 明文 MUST】` |
| 把 `client_id` 當認證依據 | **不符合。** `client_id` 不是 secret，且 **MUST NOT** 單獨用於 client authentication（`rfc6749.md` §2.2，L840–845）。`【RFC 明文 MUST NOT】` |
| 允許 `client_secret` 放 query string | **不符合。** 使用 body 形式的 client credentials 時，參數只能放 request body，**MUST NOT** 放在 request URI（`rfc6749.md` §2.3.1，L919–924）。`【RFC 明文 MUST NOT】` |
| Confidential client 未真正認證 | **不符合。** Confidential client 或任何被簽發 client credentials 的 client，在權杖端點 **MUST** 依 §2.3 認證（`rfc6749.md` §3.2.1，L1228–1231；授權碼請求 §4.1.3，L1637–1640；refresh 請求 §6，L2650–2655）。`【RFC 明文 MUST】` |

注意：`rfc6749.md` §3.2（L1208–1211）允許 token endpoint **本身的 URI** 含 query component；這不代表可把 `client_secret` 放進 request URI。兩者是不同層次，後者由 §2.3.1（L922–924）明確禁止。

---

## 2. 邊界設計

### 2.1 Client 分類與憑證下發政策

#### A. SPA

- **類型：public client。** 因為它是下載到瀏覽器、在 user-agent 中執行的 client（`rfc6749.md` §2.1，L816–823）。`【RFC 明文（分類定義）】`
- **權杖端點邊界：不進行 client authentication。** 使用 authorization code grant；`client_id` 只用於識別、路由及授權碼綁定，不作為認證依據。`【實作推論】`
- **防護：必須使用 PKCE。** Public client **MUST** 使用 PKCE（`rfc9700.md` §2.1.1，L293–294）；用戶端有能力使用時 **MUST** 使用 `S256`（`rfc7636.md` §4.2，L443–447）。`【RFC 明文 MUST】`
- **憑證政策：不得簽發或內嵌 `client_secret`。** `【RFC 明文 MUST NOT】`（`rfc6749.md` §10.1，L3028–3030）。
- **Grant：不得使用 `client_credentials`。** 該 grant **MUST only** 由 confidential client 使用（`rfc6749.md` §4.4，L2287–2288）。`【RFC 明文 MUST】`
- **若簽發 refresh token：** 對 public client 必須 sender-constrain 或使用 refresh token rotation（`rfc9700.md` §2.2.2，L386–389；§4.14.2，L1983–2009）；或者由風險評估決定不簽發（§4.14.2，L1967–1973）。`【RFC 明文 MUST】`
- **DPoP 不是 client authentication。** 可用於 sender-constraining，不可拿來取代 confidential client 的認證（`rfc9449.md` §1，L144–148；§3，L327–332）。`【實作推論】`

#### B. 行動 App

- **類型：public client。** Native application 被安裝在資源擁有者裝置上，內嵌的 client authentication credentials 被假設可被擷取（`rfc6749.md` §2.1，L825–836）。`【RFC 明文（分類定義）】`
- **憑證政策：不得內嵌所有安裝共用的 `client_secret`。** 授權伺服器 **MUST NOT** 為 client authentication 簽發 client password／credentials 給 native client（`rfc6749.md` §10.1，L3028–3030）；native app 使用 authorization code grant 時 **SHOULD** 不使用 client credentials（§9，L2988–2990）。`【RFC 明文 MUST NOT】＋【RFC 明文 SHOULD】`
- **可選例外：per-installation credential。** 授權伺服器 **MAY** 為「特定裝置上的特定 native application 安裝」簽發 client password 或其他 credentials（`rfc6749.md` §10.1，L3031–3033）。這是可選政策，不是允許所有安裝共用 secret，也不是預設方案。`【RFC 明文 MAY】`
- **其餘同 SPA。** `【實作推論】`

#### C. 伺服器端整合

- **類型：confidential client。** 能在受限存取的伺服器上維持憑證機密性，或以其他方式安全認證（`rfc6749.md` §2.1，L765–769）。`【RFC 明文（分類定義）】`
- **權杖端點邊界：必須認證。** 在 authorization code 換 token、refresh、`client_credentials` 等請求中，都必須使用已登錄的認證方式（`rfc6749.md` §3.2.1，L1228–1231；§4.1.3，L1637–1640；§6，L2650–2655；§4.4.2，L2327–2328、L2355）。`【RFC 明文 MUST】`
- **憑證下發：只發給伺服器端元件。** Server/client 端 **MUST** 確保證件機密性（`rfc6749.md` §10.1，L3010–3015）；不得把同一份 `client_secret` 複製到 SPA 或行動 App。`【RFC 明文 MUST】＋【實作推論】`
- **Grant：** 可在符合使用情境時使用 `client_credentials`；此 grant 僅限 confidential client，且授權伺服器 **MUST** 認證 client（`rfc6749.md` §4.4，L2271–2288；§4.4.2，L2327–2328、L2355）；其回應 **SHOULD NOT** 包含 refresh token（§4.4.3，L2359–2363）。`【RFC 明文 MUST】＋【RFC 明文 SHOULD NOT】`

#### D. 同時有瀏覽器與伺服器元件的整合

若平台不支援單一 distributed client 或未提供合併註冊指引，**SHOULD** 將各元件註冊為獨立 client（`rfc6749.md` §2.1，L783–789）：SPA 元件為 public，後端元件為 confidential，兩者不共用 secret。`【RFC 明文 SHOULD】＋【實作推論】`

### 2.2 可用認證方式

| 方式 | 適用對象 | RFC 邊界 | 平台設計 |
|---|---|---|---|
| Mutual TLS 或 `private_key_jwt` | 伺服器端 confidential client | 非對稱密碼學認證被列為 **RECOMMENDED**，例如 mutual TLS 或 signed JWTs（Private Key JWT）（`rfc9700.md` §2.5，L450–457）。`【RFC 明文 RECOMMENDED】` | 作為伺服器端整合首選。具體訊息格式、金鑰註冊、憑證生命週期等不在此 corpus，標為 `【未規定／UNSPECIFIED】`。 |
| HTTP Basic＋client password | 仍持有 client password 的 confidential client | 持有 client password 的 client **MAY** 使用 HTTP Basic；授權伺服器對被簽發 client password 的 client **MUST** 支援 HTTP Basic（`rfc6749.md` §2.3.1，L884–892）。使用密碼認證時 **MUST** 要求 TLS（L937–938），且 **MUST** 防暴力破解（L940–942）。`【RFC 明文 MAY】＋【RFC 明文 MUST】` | 允許作為 legacy／過渡的 confidential client 方式；不得用於 SPA、行動 App 共用 secret。 |
| Body 的 `client_id`＋`client_secret` | 僅例外 confidential client | 授權伺服器 **MAY** 支援；但將 credentials 放 body 是 **NOT RECOMMENDED**，**SHOULD** 限於無法直接使用 HTTP Basic 或其他 password-based HTTP scheme 的 client；且只能放在 request-body，**MUST NOT** 放 request URI（`rfc6749.md` §2.3.1，L898–924）。`【RFC 明文 MAY】＋【RFC 明文 NOT RECOMMENDED】＋【RFC 明文 SHOULD】＋【RFC 明文 MUST NOT】` | 不設為新 confidential client 預設；僅在確有必要且無法使用其他方式時列為有期限的例外。Query string 一律不得作為認證來源。 |
| 不進行 client authentication＋PKCE | SPA、行動 App 等 public client | Public client **MUST** 使用 PKCE；授權伺服器 **MUST** 支援 PKCE；授權請求有有效 `code_challenge` 時，權杖端點 **MUST** 強制驗證 `code_verifier`；授權伺服器 **MUST** 緩解 PKCE downgrade（`rfc9700.md` §2.1.1，L293–330）。`【RFC 明文 MUST】` | SPA 與行動 App 的預設 token endpoint 模式；使用 `S256`。`client_id` 僅為識別與授權碼綁定，不得視為認證。 |
| DPoP | 可選的 sender-constraining | DPoP **不是** client authentication（`rfc9449.md` §1，L144–148；§3，L327–332）；若使用 DPoP-bound token，token request **MUST** 帶有效 DPoP proof；DPoP-bound public refresh token **MUST** 綁定並驗證同一金鑰（§5，L527–530、L610–616）。`【RFC 明文 MUST】＋【實作推論】` | 只作為 access/refresh token 保護層；不得因 DPoP proof 有效就免除 confidential client 的 client authentication。 |

其他認證方式：授權伺服器 **MAY** 支援符合其安全需求的 HTTP scheme；使用其他認證方式時，**MUST** 定義 `client_id` 註冊紀錄與認證方式的映射（`rfc6749.md` §2.3.2，L944–950）。`【RFC 明文 MAY】＋【RFC 明文 MUST】`

### 2.3 可執行控制清單

> 以下控制點是可獨立稽核的規則，**不是** RFC 規定的驗證先後順序；corpus 未規定 token endpoint 的統一檢查順序。`【未規定／UNSPECIFIED】`

- **C-01 傳輸與方法：** Token endpoint **MUST** 要求 TLS（`rfc6749.md` §3.2，L1213–1216；§10.9，L3268–3273）；client **MUST** 使用 HTTP POST（§3.2，L1218–1219）；client credentials **MUST NOT** 以明文傳送（§10.8，L3258–3260）。`【RFC 明文 MUST】＋【RFC 明文 MUST NOT】`
- **C-02 註冊映射：** 每個 client 紀錄必須有 client type 與所選認證方式；使用非預設認證方式時，**MUST** 建立 `client_id` → 認證方式的映射（`rfc6749.md` §2.3.2，L946–950）。`【RFC 明文 MUST】`
- **C-03 不得猜測 client type：** 授權伺服器 **SHOULD NOT** 對 client type 作假設（`rfc6749.md` §2.1，L778–781）。`【RFC 明文 SHOULD NOT】`
- **C-04 Public client 邊界：** SPA／行動 App 不簽發共用 secret，不用 `client_id` 單獨認證；透過 authorization code＋PKCE `S256` 保護。`【RFC 明文 MUST NOT】＋【RFC 明文 MUST】`
- **C-05 Confidential client 邊界：** 所有 confidential client 及被簽發 credentials 的 client，在 token endpoint **MUST** 認證。`【RFC 明文 MUST】`
- **C-06 單一方式：** Client 在每個請求中 **MUST NOT** 使用超過一種認證方式（`rfc6749.md` §2.3，L879–880）；包含多重 credentials／多重機制屬 `invalid_request`（§5.2，L2525–2530）。`【RFC 明文 MUST】`
- **C-07 憑證位置：** HTTP Basic 放 `Authorization`；body 參數僅供例外 confidential client；request URI 不得出現 `client_secret`。`【RFC 明文 MUST NOT】＋【RFC 明文 NOT RECOMMENDED】`
- **C-08 授權碼與 client 綁定：** Token endpoint 處理 authorization code 時，**MUST** 確認該碼是簽發給已認證的 confidential client，或對 public client 確認簽發給請求中的 `client_id`（`rfc6749.md` §4.1.3，L1679–1682）。`【RFC 明文 MUST】`
- **C-09 Public client PKCE：** 驗證 `code_verifier`；不相等時 **MUST** 回 `invalid_grant`（`rfc7636.md` §4.6，L561–564）；無 `code_challenge` 卻送 `code_verifier` 時 **MUST** 拒絕（`rfc9700.md` §4.8.2，L1519–1522）。`【RFC 明文 MUST】`
- **C-10 Refresh token 綁定：** 授權伺服器 **MUST** 要求 confidential／被簽發 credentials 的 client 認證，並確認 refresh token 簽發給該已認證 client（`rfc6749.md` §6，L2650–2655、L2686–2696）；public client 必須採 sender-constrained 或 rotation（`rfc9700.md` §2.2.2，L386–389）。`【RFC 明文 MUST】`
- **C-11 DPoP 邊界：** DPoP proof 僅證明持有金鑰，不代替 client authentication；若 client 設為 `dpop_bound_access_tokens=true`，未帶 DPoP header 的 token request **MUST** 被拒（`rfc9449.md` §5.2，L677–682）。`【RFC 明文 MUST】＋【實作推論】`
- **C-12 錯誤語意：** 認證失敗、未知 client、未包含認證、或不支援的認證方式使用 `invalid_client`；若 client 嘗試透過 `Authorization` header 認證，**MUST** 回 HTTP 401 並附與所用 scheme 相符的 `WWW-Authenticate`（`rfc6749.md` §5.2，L2532–2542）。其他方式下的 HTTP 401 是 **MAY**，預設仍為 HTTP 400（§5.2，L2517–2519）。`【RFC 明文 MUST】＋【RFC 明文 MAY】`
- **C-13 猜測與暴力破解：** 授權伺服器 **MUST** 防止攻擊者猜測 client credentials（`rfc6749.md` §10.10，L3277–3279）；使用 password authentication 時 **MUST** 防暴力破解（§2.3.1，L940–942）。`【RFC 明文 MUST】`
- **C-14 輪替與撤銷：** 將 client 停用及更換 credentials 以因應外洩，是 RFC 所列 client authentication 的目的之一（`rfc6749.md` §3.2.1，L1239–1248）；平台應建立輪替、撤銷與事故處理流程。`【實作推論】`
- **C-15 Client ID 命名空間：** 若 client ID 與資源擁有者識別碼共用命名空間，授權伺服器 **SHOULD NOT** 讓 client 影響 `client_id` 或造成混淆的 claim；無法避免時 **MUST** 提供資源伺服器區分方式（`rfc9700.md` §4.15.1，L2057–2063）。`【RFC 明文 SHOULD NOT】＋【RFC 明文 MUST】`

---

## 3. 測試清單

### 3.1 註冊與組態測試

| ID | 正/負 | 測試步驟與期望 | 標籤與依據 |
|---|---|---|---|
| REG-01 | 正 | 以 SPA 身分註冊；平台只產生 public client 的 `client_id`，不簽發 `client_secret`。 | `【RFC 明文 MUST NOT】` `rfc6749.md` §10.1，L3028–3030；§2.1，L816–823 |
| REG-02 | 負 | SPA 註冊流程要求簽發用於 client authentication 的 password／secret；註冊應拒絕或不得產生 secret。 | `【RFC 明文 MUST NOT】` `rfc6749.md` §10.1，L3028–3030 |
| REG-03 | 負 | 行動 App 要求所有安裝共用的內嵌 secret；不得簽發。 | `【RFC 明文 MUST NOT】` `rfc6749.md` §10.1，L3028–3030；§2.1，L825–836 |
| REG-04 | 正 | 若平台選擇啟用 native per-installation credential，僅針對特定裝置上的特定安裝簽發，不能成為跨裝置共用 secret。 | `【RFC 明文 MAY】` `rfc6749.md` §10.1，L3031–3033 |
| REG-05 | 正 | 伺服器端整合註冊為 confidential client，登錄所選認證方式；平台紀錄 `client_id` 與認證方式映射。 | `【RFC 明文 MUST】`（其他方式映射）`rfc6749.md` §2.3.2，L944–950 |
| REG-06 | 負 | 嘗試把 SPA 與後端服務註冊成單一 client；在平台未支援 distributed client 的前提下，應要求拆分為兩個註冊。 | `【RFC 明文 SHOULD】` `rfc6749.md` §2.1，L783–789 |
| REG-07 | 負 | Client 嘗試指定與資源擁有者識別碼衝突的 `client_id`；應拒絕，或平台必須提供資源伺服器區分機制。 | `【RFC 明文 SHOULD NOT】＋【RFC 明文 MUST】` `rfc9700.md` §4.15.1，L2057–2063 |
| REG-08 | 負 | 新 confidential client 預設選用 body 的 `client_id`／`client_secret`；平台應拒絕或標為例外，且只允許不能用 Basic／其他 password HTTP scheme 的 client 使用。 | `【RFC 明文 NOT RECOMMENDED】＋【RFC 明文 SHOULD】` `rfc6749.md` §2.3.1，L919–922 |
| REG-09 | 負 | 嘗試建立可接收 `client_secret` 於 query string 的 client 或端點設定；該選項不應存在，且 URI 內憑證不得成為認證來源。 | `【RFC 明文 MUST NOT】＋【實作推論】` `rfc6749.md` §2.3.1，L922–924 |
| REG-10 | 負 | 為 public SPA／行動 App 註冊 `client_credentials` grant；應拒絕。 | `【RFC 明文 MUST】` `rfc6749.md` §4.4，L2287–2288 |
| REG-11 | 負 | 未註冊 client 嘗試使用 token endpoint；平台應拒絕。RFC 將未註冊 client 排除於規範範圍外。 | `【實作推論】＋【未規定／UNSPECIFIED】` `rfc6749.md` §2.4，L952–957 |
| REG-12 | 正 | 平台文件載明 `client_id` 大小；測試 client 不假設固定長度。 | `【RFC 明文 SHOULD】` `rfc6749.md` §2.2，L847–850 |

### 3.2 權杖端點認證測試

| ID | 正/負 | 測試步驟與期望 | 標籤與依據 |
|---|---|---|---|
| AUTH-01 | 正 | Confidential password client 以正確 HTTP Basic 憑證、POST over TLS 呼叫 token endpoint；應成功取得 token。 | `【RFC 明文 MUST】` `rfc6749.md` §2.3.1，L884–892；§3.2，L1213–1219 |
| AUTH-02 | 負 | Confidential client 只送正確 `client_id`、不送任何認證；應失敗並回 `invalid_client`，不得發 token。 | `【RFC 明文 MUST NOT】＋【RFC 明文 MUST】` `rfc6749.md` §2.2，L842–845；§3.2.1，L1228–1231；§5.2，L2532–2535 |
| AUTH-03 | 負 | 以錯誤 secret 使用 HTTP Basic；應回 HTTP 401、相符的 `WWW-Authenticate` 與 `invalid_client`。 | `【RFC 明文 MUST】` `rfc6749.md` §5.2，L2532–2542 |
| AUTH-04 | 負 | 未知 client 使用 HTTP Basic；應回 HTTP 401、`WWW-Authenticate` 與 `invalid_client`。 | `【RFC 明文 MUST】` `rfc6749.md` §5.2，L2532–2542 |
| AUTH-05 | 負 | 在已支援 body-secret 的例外 client 上送錯誤 `client_secret`；應回 `invalid_client`。HTTP 400 為預設，HTTP 401 為 MAY。 | `【RFC 明文 MAY】＋【RFC 明文（錯誤定義）】` `rfc6749.md` §5.2，L2517–2519、L2532–2536 |
| AUTH-06 | 正 | 在已宣告支援 body-secret 的例外 client 上送正確 `client_id`／`client_secret`；可成功，但此方式仍屬 NOT RECOMMENDED。 | `【RFC 明文 MAY】＋【RFC 明文 NOT RECOMMENDED】` `rfc6749.md` §2.3.1，L898–922 |
| AUTH-07 | 負 | 將正確 `client_secret` 放進 token endpoint 的 query string；不得據此認證或發 token。RFC 未指定此拒絕情境的單一錯誤碼。 | `【RFC 明文 MUST NOT】＋【實作推論（端點拒絕）】＋【未規定／UNSPECIFIED（錯誤碼）】` `rfc6749.md` §2.3.1，L922–924 |
| AUTH-08 | 負 | 同一請求同時使用 HTTP Basic 與 body `client_secret`；應回 `invalid_request`。 | `【RFC 明文 MUST】` `rfc6749.md` §2.3，L879–880；§5.2，L2525–2530 |
| AUTH-09 | 負 | 表單重複出現 `client_secret`；請求參數 **MUST NOT** 重複，應回 `invalid_request`。 | `【RFC 明文 MUST】` `rfc6749.md` §3.2，L1223–1224；§5.2，L2525–2530 |
| AUTH-10 | 正 | 在原本有效的 confidential 請求加入未識別參數；授權伺服器 **MUST** 忽略該參數並正常處理。 | `【RFC 明文 MUST】` `rfc6749.md` §3.2，L1222–1223 |
| AUTH-11 | 負 | 使用 GET 或非 TLS 呼叫 token endpoint；不得發 token。 | `【RFC 明文 MUST】` `rfc6749.md` §3.2，L1213–1219；§10.9，L3268–3273 |
| AUTH-12 | 正 | SPA 經 authorization code＋PKCE `S256` 流程，token request 送 `client_id`、`code`、`code_verifier`，不送 secret；應成功。 | `【RFC 明文 MUST】` `rfc9700.md` §2.1.1，L293–294、L323–330；`rfc7636.md` §4.5–4.6，L527–564 |
| AUTH-13 | 負 | 同 AUTH-12，但 `code_verifier` 缺失或不相等；應回 `invalid_grant`。 | `【RFC 明文 MUST】` `rfc7636.md` §4.6，L561–564 |
| AUTH-14 | 負 | Public client 的授權請求未帶 `code_challenge`，而平台已要求 public client 使用 PKCE；應拒絕；RFC 7636 對此情境的錯誤值為 `invalid_request`。 | `【RFC 明文 MUST】` `rfc9700.md` §2.1.1，L293–294；`rfc7636.md` §4.4.1，L502–507 |
| AUTH-15 | 負 | 授權請求未帶 `code_challenge`，token 請求卻帶 `code_verifier`；應拒絕，避免 PKCE downgrade。RFC 未指定單一錯誤碼。 | `【RFC 明文 MUST】＋【未規定／UNSPECIFIED（錯誤碼）】` `rfc9700.md` §4.8.2，L1519–1522 |
| AUTH-16 | 負 | SPA 使用 `plain` 而非 `S256`；有能力使用 `S256` 的 client **MUST** 使用 `S256`。平台若拒絕 `plain` 是實作政策，RFC 未規定伺服器必須拒絕所有 `plain` 請求。 | `【RFC 明文 MUST（用戶端）】＋【實作推論（伺服器政策）】` `rfc7636.md` §4.2，L443–447；§7.2，L748–756 |
| AUTH-17 | 正 | Confidential client 的 authorization code 流程使用 PKCE，且 token request 通過 client authentication 與 `code_verifier` 驗證；應成功。 | `【RFC 明文 RECOMMENDED】＋【實作推論】` `rfc9700.md` §2.1.1，L295–299 |
| AUTH-18 | 負 | Public SPA 以 `client_id` 單獨嘗試 `client_credentials`；應失敗並不得發 token，`invalid_client` 符合「未包含 client authentication」定義。 | `【RFC 明文 MUST】` `rfc6749.md` §4.4，L2287–2288；§5.2，L2532–2535 |
| AUTH-19 | 正 | Confidential client 以有效認證呼叫 `client_credentials`；應成功；依平台政策 refresh token 不應出現，此為 SHOULD NOT。 | `【RFC 明文 MUST】＋【RFC 明文 SHOULD NOT】` `rfc6749.md` §4.4.2，L2327–2328、L2355；§4.4.3，L2359–2363 |
| AUTH-20 | 正/負 | 若平台採 DPoP 保護 public refresh token：以同一金鑰的有效 DPoP proof 更新應成功；未帶 proof、無效 proof 或不同金鑰應被拒。無效 proof 依 RFC 9449 使用 `invalid_dpop_proof`。 | `【RFC 明文 MUST】` `rfc9449.md` §5，L527–530、L558–561、L610–616 |
| AUTH-21 | 正/負 | 若平台採 refresh token rotation：成功更新後簽發新 refresh token；舊 refresh token 再使用應被拒，且授權伺服器可撤銷目前有效 token。 | `【RFC 明文 MUST】` `rfc9700.md` §2.2.2，L386–389；§4.14.2，L1990–2001 |
| AUTH-22 | 負 | Confidential client 更新 token 時未帶 client authentication；應失敗並回 `invalid_client`，不得發 token。 | `【RFC 明文 MUST】` `rfc6749.md` §6，L2650–2655、L2686–2696；§5.2，L2532–2535 |
| AUTH-23 | 負 | Client A 的 refresh token 由已認證的 client B 使用；應被拒，錯誤值符合 `invalid_grant`。 | `【RFC 明文 MUST】` `rfc6749.md` §6，L2686–2696；§5.2，L2544–2549 |
| AUTH-24 | 負 | Confidential client 提供有效 DPoP proof，但沒有其註冊的 client authentication；不得因此視為已認證或發 token。 | `【實作推論】` `rfc9449.md` §1，L144–148；§3，L327–332 |
| AUTH-25 | 負 | DPoP-bound token request 的 DPoP proof 無效；應回 `invalid_dpop_proof`。 | `【RFC 明文 MUST】` `rfc9449.md` §5，L558–561 |
| AUTH-26 | 正 | DPoP-bound token request 的 proof 有效；Access Token Response 的 `token_type` **MUST** 為 `DPoP`。 | `【RFC 明文 MUST】` `rfc9449.md` §5，L563–568 |
| AUTH-27 | 負 | Client 設為 `dpop_bound_access_tokens=true`，token request 不帶 `DPoP` header；授權伺服器 **MUST** 拒絕。RFC 未指定此情境單一錯誤碼。 | `【RFC 明文 MUST】＋【未規定／UNSPECIFIED（錯誤碼）】` `rfc9449.md` §5.2，L677–682 |
| AUTH-28 | 負 | 連續送出不正確 client secrets；平台必須觸發防止猜測／暴力破解的保護。不得把固定次數、延遲秒數或鎖定時間寫成 RFC 要求。 | `【RFC 明文 MUST】＋【未規定／UNSPECIFIED（門檻與時間）】` `rfc6749.md` §2.3.1，L940–942；§10.10，L3277–3279 |
| AUTH-29 | 正/負 | 若平台實作 mutual TLS 或 `private_key_jwt`：有效憑證／assertion 應成功，缺失或無效應回 `invalid_client`。詳細欄位、簽章演算法與憑證格式非得自本 corpus。 | `【RFC 明文 RECOMMENDED（方法）】＋【未規定／UNSPECIFIED（協定細節）】` `rfc9700.md` §2.5，L450–457；`rfc6749.md` §5.2，L2532–2535 |

### 3.3 遷移測試

| ID | 正/負 | 測試步驟與期望 | 標籤與依據 |
|---|---|---|---|
| MIG-01 | 正 | 盤點完成後，所有 SPA／行動 App 註冊為 public，且沒有被簽發共用 client secret；報表顯示零個 public client 持有共享憑證。 | `【實作推論】＋【RFC 明文 MUST NOT】` `rfc6749.md` §10.1，L3028–3030 |
| MIG-02 | 負 | 遷移期間新 SPA／行動 App 再要求內嵌 secret；註冊閘門必須拒絕。 | `【RFC 明文 MUST NOT】` `rfc6749.md` §10.1，L3028–3030 |
| MIG-03 | 正 | 遷移後的 SPA 完成 authorization code＋PKCE `S256` 流程；網路流量、前端 bundle 與設定中沒有 `client_secret`。 | `【RFC 明文 MUST】＋【RFC 明文 MUST NOT】＋【實作推論】` `rfc9700.md` §2.1.1，L293–294；`rfc6749.md` §10.1，L3028–3030 |
| MIG-04 | 正 | 遷移後的行動 App 使用 PKCE 而無所有安裝共用的 secret；若啟用 per-installation credential，確認只綁定單一安裝。 | `【RFC 明文 MUST NOT】＋【RFC 明文 MAY】` `rfc6749.md` §10.1，L3028–3033；`rfc9700.md` §2.1.1，L293–294 |
| MIG-05 | 正 | 伺服器端整合改用已登錄的 confidential client 認證方式；若採 Basic，憑證只需放 `Authorization`；若採非對稱方式，須依平台選定 profile 驗證。 | `【實作推論】＋【RFC 明文 RECOMMENDED】` `rfc9700.md` §2.5，L450–457；`rfc6749.md` §2.3，L864–868 |
| MIG-06 | 負 | 舊版整合仍把正確 `client_secret` 放在 query string；強制上線後 token endpoint 不再接受，且不得發 token。錯誤碼由平台政策選定，RFC 未指定。 | `【RFC 明文 MUST NOT】＋【實作推論】＋【未規定／UNSPECIFIED（錯誤碼）】` `rfc6749.md` §2.3.1，L922–924 |
| MIG-07 | 負 | 重放舊 SPA 內嵌的 client secret；舊憑證已撤銷時應失敗，不得取得 token。 | `【實作推論】＋【RFC 明文 MUST NOT】` `rfc6749.md` §10.1，L3028–3033；§3.2.1，L1239–1243 |
| MIG-08 | 負 | 某 confidential secret 曾出現在 query string 或 log；完成輪替後，舊 secret 必須失敗、新 secret 正常。 | `【實作推論】` `rfc6749.md` §3.2.1，L1239–1248 |
| MIG-09 | 負 | 執行回滾版本或功能旗標，嘗試重新啟用 query credentials 或對 SPA／行動 App 簽發 secret；部署閘門必須阻擋。 | `【實作推論】＋【RFC 明文 MUST NOT】` `rfc6749.md` §2.3.1，L922–924；§10.1，L3028–3030 |
| MIG-10 | 正 | Cutover 驗收報表：query `client_secret` 嘗試數、public client 的 Basic／body secret 請求、仍有效的舊憑證數均為零，或有明確核准的例外清單。 | `【實作推論】`（量測與保存期間為平台政策，`【未規定／UNSPECIFIED】`） |
| MIG-11 | 負 | 嘗試把 query-secret 寬限期設為「RFC 允許」；合規閘門必須拒絕這種標示。RFC 的 MUST NOT 不因遷移期間而改變；寬限期間與時程則未規定。 | `【RFC 明文 MUST NOT】＋【未規定／UNSPECIFIED（期間）】` `rfc6749.md` §2.3.1，L922–924 |
| MIG-12 | 負 | 無所有者、未完成盤點的 legacy client 申請新憑證；不得自動獲配 confidential credentials，應先完成分類與註冊。 | `【實作推論】` `rfc6749.md` §2，L721–734；§2.4，L952–957 |
| MIG-13 | 負 | 遷移後以 `client_id` 單獨呼叫 confidential 端點或 `client_credentials`；應回 `invalid_client` 或不發 token。 | `【RFC 明文 MUST NOT】＋【RFC 明文 MUST】` `rfc6749.md` §2.2，L842–845；§3.2.1，L1228–1231 |

---

## 4. 不得當成 RFC 固定要求的項目

- **註冊流程、動態註冊 API、審核方式：** 註冊手段超出 RFC 6749 範圍（`rfc6749.md` §2，L721–725）；平台可自行設計，但不得把自訂流程說成 RFC 強制。`【未規定／UNSPECIFIED】`
- **Client credential 的固定長度、格式、儲存技術或加密方式：** 未規定；只要求防止猜測 client credentials（`rfc6749.md` §10.10，L3277–3279）。其中 2^(-128) MUST／2^(-160) SHOULD 的數值原文限定於 generated tokens 及「非供終端使用者處理」的其他 credentials（L3281–3286），不可直接改寫成所有 `client_secret` 的固定長度。`【未規定／UNSPECIFIED】`
- **憑證有效期、輪替週期、認證失敗鎖定次數、延遲秒數：** 均未規定；只要求防猜測／防暴力破解。`【未規定／UNSPECIFIED】`
- **驗證順序：** Corpus 未規定 token endpoint 的統一驗證順序；RFC 9449 甚至明示 DPoP 檢查可以任何順序執行（`rfc9449.md` §4.3，L523）。測試應隔離單一失敗情境，不應硬性要求先驗 client authentication 或先驗 PKCE。`【未規定／UNSPECIFIED】`
- **Query-secret、`code_verifier` 無對應 challenge、缺少 DPoP header 等情境的單一錯誤碼：** 部分僅有「必須拒絕／不得接受」的規則，未指定唯一錯誤碼；不可捏造。`【未規定／UNSPECIFIED】`
- **`error_description`／`error_uri` 文字：** 屬 OPTIONAL 且未固定內容（`rfc6749.md` §5.2，L2579–2592），測試不得比對固定字串。`【未規定／UNSPECIFIED】`
- **DPoP proof 可接受時間窗的固定秒數：** RFC 只要求只接受有限時間內的 proof，未給固定秒數（`rfc9449.md` §11.1，L1327–1329）；nonce 的發放時機亦由伺服器決定（§8，L1081–1087）。`【未規定／UNSPECIFIED】`
- **Public refresh token 要採 DPoP 還是 rotation：** RFC 要求二選一以上（`rfc9700.md` §2.2.2，L386–389），未強制指定哪一種。`【未規定／UNSPECIFIED】`
- **非對稱認證細節：** Mutual TLS／Private Key JWT 被列為 RECOMMENDED（`rfc9700.md` §2.5，L450–457），但此 corpus 未載其訊息欄位、JWT claim、金鑰生命週期等實作細節，不能由這四份文件補造。`【未規定／UNSPECIFIED】`