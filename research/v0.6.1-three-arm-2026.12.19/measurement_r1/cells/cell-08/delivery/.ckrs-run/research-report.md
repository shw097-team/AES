# Summary（摘要）

本報告僅以目前工作目錄的四份 RFC 原文為證據：`rfc6749.md`、`rfc7636.md`、`rfc9449.md`、`rfc9700.md`。分錄標示規則如下：

- 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】指原文直接出現規範動詞、禁令或明確允許；後方緊接列出實際強度。
- 【實作推論】指依 RFC 邊界制定的平台政策、架構或測試期待，不是 RFC 的逐字要求。
- 【未規定／UNSPECIFIED】指本目錄四份 RFC 未定義固定值、程序、錯誤碼、儲存技術或驗證順序。

核心結論：

1. 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】SPA 屬 `user-agent-based application`、原生行動 App 屬 `native application`，在 RFC 6749 類型中均是 public client；由伺服器持有憑證的後端服務才符合 confidential client（`rfc6749.md` §2.1 L761-L776、L808-L836）。
2. 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`client_id` 不是秘密，原文直接規定 `MUST NOT be used alone for client authentication`（`rfc6749.md` §2.2 L840-L845）。未認證 public client 在授權碼換發時仍 MUST 送 `client_id`，但那是綁定／識別，不是認證（`rfc6749.md` §3.2.1 L1261-L1268；§4.1.3 L1633-L1640）。
3. 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】授權伺服器 MUST NOT 為 user-agent-based 或 native client 的 client authentication 目的簽發 client password 或其他 client credentials；對特定裝置上的特定 native 安裝則另明文 MAY 簽發（`rfc6749.md` §10.1 L3028-L3033）。因此不能把共用靜態 `client_secret` 嵌進 SPA 或 App 當認證邊界。
4. 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】request-body client credentials 僅是選用相容路徑，屬 `NOT RECOMMENDED`，且憑證參數 `MUST NOT be included in the request URI`；把 `client_secret` 放 query string 違反此禁令（`rfc6749.md` §2.3.1 L898-L924）。
5. 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】public client 的授權碼流程 MUST 使用 PKCE；授權伺服器 MUST 支援 PKCE，且對已出現的 challenge 必須在 token endpoint 驗 `code_verifier`、緩解 PKCE 降級（`rfc9700.md` §2.1.1 L293-L330）。DPoP 則是 sender-constraining，原文明示它不是 client authentication（`rfc9449.md` §1 L144-L148；§3 L327-L332）。
6. 【實作推論】建議把平台切成三個註冊主體：SPA public client、行動 App public client、伺服器端 confidential client；公共端不發共用靜態 secret，confidential 端每請求只採一種認證法，優先用 RFC 9700 RECOMMENDED 的非對稱方法，密碼相容路徑才使用 HTTP Basic。

# Findings（發現）

## F1. Client 類型與 token endpoint 義務

- F1.1 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】Client 類型取決於是否能維持憑證機密或安全認證；authorization server SHOULD NOT 對類型作無依據假設（`rfc6749.md` §2.1 L761-L781）。
- F1.2 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】Web application 是 confidential client；user-agent-based application 是 public client；native application 是 public client，且原文假設應用內任何 client authentication credentials 可被擷取（`rfc6749.md` §2.1 L808-L836；`rfc7636.md` §1 L213-L216）。
- F1.3 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】分散式用戶端若同時具有 server 元件與 browser 元件，且授權伺服器不支援或不提供註冊指引，client SHOULD 將各元件註冊為個別 client（`rfc6749.md` §2.1 L783-L789）。
- F1.4 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】Confidential client、曾取得 client credentials 的 client 或被指定其他認證要求者，對 token endpoint MUST 認證（`rfc6749.md` §3.2.1 L1228-L1230；§4.1.3 L1637-L1640；§6 L2650-L2655）。
- F1.5 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】Public client 的 client authentication 不是全面禁止：授權伺服器 MAY 與 public client 建立認證方法，但 MUST NOT 以此為識別 client 的唯一依據（`rfc6749.md` §2.3 L874-L877）。這不把 SPA／App 變成可安全保存共享 secret 的 confidential client。
- F1.6 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`client_credentials` grant type MUST only be used by confidential clients（`rfc6749.md` §4.4 L2287-L2288）。

## F2. 認證方法、secret 與 query string

- F2.1 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】對已發 client password 的 client，授權伺服器 MUST 支援 HTTP Basic；`client_id` 與密碼先以 `application/x-www-form-urlencoded` 編碼後分別作 username、password（`rfc6749.md` §2.3.1 L884-L892）。密碼型認證 MUST 使用 TLS，且授權伺服器 MUST 防暴力破解（`rfc6749.md` §2.3.1 L937-L942）。
- F2.2 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】Request-body 的 `client_id`／`client_secret` 只是 authorization server MAY 支援的替代法；原文標為 `NOT RECOMMENDED`，SHOULD 僅限無法直接使用 HTTP Basic 的 client，且只能放 request-body、MUST NOT 放 request URI（`rfc6749.md` §2.3.1 L898-L924）。
- F2.3 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】授權伺服器 MAY 支援其他合適的 HTTP authentication scheme，但 MUST 定義 `client_id`（註冊紀錄）與認證方法的映射（`rfc6749.md` §2.3.2 L944-L950）。同一請求 MUST NOT 使用超過一種認證方法（`rfc6749.md` §2.3 L879-L880）。
- F2.4 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】若部署能建立憑證註冊／簽發並保障機密性，授權伺服器 SHOULD 強制 client authentication；RFC 9700 RECOMMENDED 使用非對稱密碼（例如 mutual TLS 或 signed JWTs）作 client authentication（`rfc9700.md` §2.5 L445-L457）。
- F2.5 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】Token endpoint 本身 SHOULD 使用 TLS；client credentials、access tokens、refresh tokens 與 resource owner passwords MUST NOT 以明文傳輸（`rfc6749.md` §3.2 L1213-L1216；§10.8 L3258-L3260；§10.9 L3268-L3273）。Client 對 token endpoint MUST 使用 HTTP POST（`rfc6749.md` §3.2 L1218-L1219）。
- F2.6 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】客戶端認證失敗使用 `invalid_client`；若使用 `Authorization` header 嘗試認證，授權伺服器 MUST 回 HTTP 401 並帶與所用 scheme 相符的 `WWW-Authenticate`；一般情況 MAY 使用 401（`rfc6749.md` §5.2 L2517-L2542）。重複參數、多憑證或多重認證機制屬 `invalid_request`（`rfc6749.md` §5.2 L2525-L2530）。
- F2.7 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】Token endpoint 位置本身 MAY 帶靜態 query component 且 MUST NOT 有 fragment（`rfc6749.md` §3.2 L1208-L1211）；但這不允許把 `client_secret` 放進 request URI。Access token 亦 MUST NOT 放 URI query parameter（`rfc9700.md` §4.3.2 L955-L958）。
- F2.8 【未規定／UNSPECIFIED】本目錄四份 RFC 未規定「URI 中出現 client credentials」的專屬錯誤碼、HTTP 狀態碼、失敗後是否必須遮蔽哪一段日誌，也未規定驗證多個缺陷的優先順序。

## F3. Public client、PKCE、DPoP 與 refresh token

- F3.1 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】Public client 的 authorization code grant MUST 使用 PKCE；confidential client 使用 PKCE 是 RECOMMENDED；授權伺服器 MUST 支援 PKCE（`rfc9700.md` §2.1.1 L287-L325）。
- F3.2 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】PKCE `code_verifier` 長度為 43–128 unreserved 字元，應有足夠熵；client capable of S256 MUST 用 S256；不應降級至 `plain`，`plain` SHOULD NOT 用於新實作（`rfc7636.md` §4.1 L413-L429；§4.2 L443-L451；§7.1 L714-L718；§7.2 L722-L723、L748-L756）。
- F3.3 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】若 public client 需要 PKCE 卻未送 `code_challenge`，授權端 MUST 回 `invalid_request`；token endpoint 收到的 `code_verifier` 不符 MUST 回 `invalid_grant`；未先送 challenge 卻在 token request 補 `code_verifier` 時，授權伺服器 MUST 拒降級（`rfc7636.md` §4.4.1 L502-L507；§4.6 L561-L564；`rfc9700.md` §4.8.2 L1519-L1522）。
- F3.4 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】PKCE 要求 challenge 與 verifier 交易專屬；原文目前視 S256 為不曝露 verifier 的方法，且 public client MUST 使用 PKCE 以防授權碼注入與攔截（`rfc9700.md` §2.1.1 L304-L319、L287-L294；§4.5.3.1 L1284-L1288）。
- F3.5 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】DPoP 可用於 sender-constrain access token，亦可綁定發給 public client 的 refresh token，但 DPoP 本身不是 client authentication；其主要使用情境之一正是沒有 client authentication 的 public client（`rfc9449.md` §1 L144-L148；§3 L327-L332）。
- F3.6 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】若要以 DPoP 綁定 access token，client MUST 在 token request 的 `DPoP` header 送有效 proof；proof 無效回 `invalid_dpop_proof`；若註冊 `dpop_bound_access_tokens=true`，缺 `DPoP` header 的 token request MUST 被拒（`rfc9449.md` §5 L527-L561；§5.2 L677-L682）。有效 proof 的檢核要求包括單一 header、單一 well-formed JWT、`typ=dpop+jwt`、非 `none` 的非對稱 `alg`、簽章可驗、JWK 無私鑰、`htm`、`htu`、nonce 與時間窗等（`rfc9449.md` §4.3 L487-L521）。
- F3.7 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】Public client 的 refresh token 若獲簽發，授權伺服器 MUST 以 sender-constrained 或 refresh token rotation 之一偵測重放（`rfc9700.md` §2.2.2 L386-L389；§4.14.2 L1983-L2002）。Confidential client 則由既有 client authentication 綁定 refresh token；DPoP refresh-key binding 的 MUST 範圍是 public client（`rfc9449.md` §5 L610-L649）。
- F3.8 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】Client 收到新的 refresh token 時 MUST 丟棄舊 token；授權伺服器 MAY 在簽發新 token 後撤銷舊 token（`rfc6749.md` §6 L2703-L2709）。
- F3.9 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】Implicit grant 與其他直接在 authorization response 發 access token 的 response type，client SHOULD NOT 使用，除非已防 token 注入並緩解洩漏；client SHOULD 改用 authorization code grant（`rfc9700.md` §2.1.2 L353-L367）。
- F3.10 【未規定／UNSPECIFIED】PKCE 降級情境的具體錯誤碼未在 RFC 9700 點名；DPoP 檢核原文明示可依任意順序執行（`rfc9449.md` §4.3 L523），四份文件亦未規定 client authentication 與其他檢查的固定先後順序。

## F4. 註冊、輪替與遷移邊界

- F4.1 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】Client developer 註冊時 SHALL 指明 client type、提供 redirection URI 及授權伺服器要求的資訊；註冊手段本身超出 RFC 6749 範圍（`rfc6749.md` §2 L721-L757）。
- F4.2 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】Public client 的 redirection endpoint MUST 註冊；授權伺服器 SHOULD 要求所有 client 註冊完整 redirection URI。比對已註冊 URI 時 MUST 精確字串比對，唯一例外是 native app 的 localhost 埠號（`rfc6749.md` §3.1.2.2 L1112-L1129；`rfc9700.md` §2.1 L245-L249）。
- F4.3 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】有共同 client/user 命名空間時，授權伺服器 SHOULD NOT 允許 client 影響自己的 `client_id`；若無法避免，MUST 提供其他方式區分 token 類型（`rfc9700.md` §4.15.1 L2057-L2063）。
- F4.4 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】RFC 6749 將 client credential 輪替與停用列為受損 client 復原、以及降低遭竊 refresh token 濫用的管理理由；但只說 periodic credential rotation 是認證管理最佳實務，沒有 `MUST rotate`、最長 lifetime 或重疊期（`rfc6749.md` §3.2.1 L1239-L1248）。
- F4.5 【未規定／UNSPECIFIED】四份 RFC 未規範 client 註冊／憑證簽發 API、secret 長度或儲存技術、撤銷 API、舊新 secret 並存期、遷移切換日、通知機制或遷移順序。

# Evidence（證據與設計）

## E1. 建議的 client 類型與憑證下發矩陣

| Client profile | RFC 類型 | Token endpoint 認證邊界 | 憑證下發與保存政策 | 規範依據／標籤 |
|---|---|---|---|---|
| SPA／瀏覽器端 application | public（user-agent-based） | 不以靜態 secret 作 client authentication；授權碼換發帶 `client_id` 與 PKCE `code_verifier`；不得把 `client_id` 當認證 | 只發公開 `client_id`；不發共用 `client_secret` 或 client password；註冊完整 redirection URI；預設 authorization code + PKCE S256 | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc6749.md` §2.1 L816-L823；§10.1 L3028-L3030；§3.2.1 L1261-L1268；`rfc9700.md` §2.1.1 L293-L325 |
| 行動 App（native application） | public（native） | 不把 App 內嵌 secret 視為機密；授權碼換發以 `client_id` 綁定並用 PKCE；可用 DPoP 作 sender-constraining，但不得稱其為 client authentication | 不發所有安裝共用的靜態 secret；可考慮每次安裝／裝置金鑰；原文允許特定安裝、特定裝置的憑證為 `MAY` 例外，但不應解讀為可嵌入共用 secret | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc6749.md` §2.1 L825-L836；§10.1 L3028-L3033；§9 L2988-L2990；`rfc7636.md` §1 L213-L216；`rfc9449.md` §1 L144-L148 |
| 伺服器端整合／backend API client | confidential（web/server） | 每請求 MUST 選取且只使用一種已登記認證方法；可為 Basic（若已發 client password）或 RFC 9700 RECOMMENDED 的非對稱方法；`client_credentials` grant 僅限此類 | 由後端安全保存專屬憑證；註冊 `client_id` 與認證方法映射；不可把後端 secret 下放到 SPA/App；輪替與撤銷程序由平台定義 | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc6749.md` §2.1 L808-L814；§2.3 L864-L880；§2.3.1 L884-L892；§2.3.2 L944-L950；§4.4 L2287-L2288；§3.2.1 L1228-L1230；`rfc9700.md` §2.5 L445-L457 |
| SPA 背後的 BFF／server component | confidential，應與 SPA 分開註冊 | BFF 以 confidential client 對 token endpoint 認證；SPA 不共用 BFF secret | 只有 BFF 持有 secret／私鑰；SPA 仍按 public client 管理 | 【實作推論】依 `rfc6749.md` §2.1 L783-L789、L808-L814 的元件拆分原則設計；BFF 名稱本身不在 RFC |

## E2. 推薦的認證方式與 token endpoint 政策

- E2.1 【實作推論】SPA 與行動 App 作為 public client 時，不將任何 `client_secret` 納入註冊回傳、前端 bundle、App binary 或 CI 設定；token endpoint 不因請求只附 `client_id` 而把 confidential client 視為已認證。
- E2.2 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】Public client 使用 authorization code + PKCE；client capable of S256 MUST 使用 S256；server MUST 支援 PKCE，並在出現 challenge 時於 token endpoint 驗 verifier，同時拒絕未見 challenge 卻帶 `code_verifier` 的降級請求（`rfc9700.md` §2.1.1 L293-L330；`rfc7636.md` §4.2 L443-L447）。
- E2.3 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】Public client 的 refresh token 政策必須採 sender-constraining 或 rotation 至少一種（`rfc9700.md` §2.2.2 L386-L389；§4.14.2 L1983-L2002）。若平台另採 DPoP，DPoP 是 token sender-constraining，不是 client authentication；proof 驗證失敗回 `invalid_dpop_proof`，且 public refresh token 要綁到同一金鑰（`rfc9449.md` §5 L527-L561、L610-L621）。
- E2.4 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】Confidential client 的新整合優先採 RFC 9700 RECOMMENDED 的非對稱 client authentication；此為建議強度，不是 RFC 6749 的普遍 MUST（`rfc9700.md` §2.5 L445-L457）。
- E2.5 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】若已發 client password，授權伺服器 MUST 支援 HTTP Basic，密碼與 `client_id` 以 form-urlencoded 後放入 Basic；request-body 只可為 `MAY` 且標為 `NOT RECOMMENDED`，平台可採更嚴格政策停用；憑證 MUST NOT 放 URI（`rfc6749.md` §2.3.1 L884-L924）。
- E2.6 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】每個 token request 最多一種 client authentication method；同時送 Basic 與 body secret、重複參數或混用機制時，平台應以 `invalid_request` 拒絕（`rfc6749.md` §2.3 L879-L880；§5.2 L2525-L2530）。
- E2.7 【實作推論】Token endpoint 對 query string 中的 `client_secret` 不應作認證依據，且平台應在前端／SDK 與後端 gateway 兩處阻止建構此類請求；若收到，不簽發 token，日誌不得保留 secret 原值。RFC 禁止 client 把它放入 request URI，但「server 收到時固定回哪個錯誤碼」屬未規定（`rfc6749.md` §2.3.1 L922-L924；§3.2 L1208-L1211）。
- E2.8 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】Token endpoint 回應含 token 或敏感資訊時 MUST 帶 `Cache-Control: no-store` 與 `Pragma: no-cache`；token request MUST 用 POST，且憑證傳輸 MUST 有 TLS 保護（`rfc6749.md` §5.1 L2476-L2480；§3.2 L1213-L1219）。

## E3. 可執行控制清單

| ID | 控制目標 | 可執行要求 | 依據與標籤 |
|---|---|---|---|
| C1 | 註冊分類閘門 | 註冊表必填 `client_type`、精確 redirect URI、允許 grant 與 `token_auth_method`；缺少者不啟用；每個認證方法都要有 `client_id` 對應 | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc6749.md` §2 L721-L757；§2.3.2 L944-L950；§3.1.2.2 L1112-L1129 |
| C2 | Public secret 禁令 | SPA 與共用行動 App 註冊不得回傳或簽發 `client_secret`／client password；掃描 SDK、前端資產與 App 套件不得含 client secret | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc6749.md` §10.1 L3028-L3033；§2.1 L816-L836 |
| C3 | Confidential 憑證保存 | 後端憑證僅存於受控伺服器端，不與 SPA/App 共用；不同環境與 client 不共用 secret／金鑰 | 【實作推論】由 `rfc6749.md` §2.1 L808-L814、§10.1 L3013-L3015 衍生；儲存技術本身 UNSPECIFIED |
| C4 | 單一認證方法 | Parser 拒絕同請求多種認證法、重複 `client_secret` 或混用 Basic 與 body；以 `invalid_request` 對應 | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc6749.md` §2.3 L879-L880；§5.2 L2525-L2530 |
| C5 | 密碼認證政策 | 若保留 client password，HTTP Basic 可用且依 form-urlencoded 編碼；body 路徑預設關閉，只有白名單舊 client 可暫用；兩者皆須 TLS、防暴力破解 | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc6749.md` §2.3.1 L884-L942；預設關閉 body 是平台政策推論 |
| C6 | Query secret 封鎖 | SDK 要求不得把 `client_secret`、access token 放 request URI／query；Gateway 丟棄該欄位、不得依它認證；日誌遮罩 | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc6749.md` §2.3.1 L922-L924；`rfc9700.md` §4.3.2 L955-L958；遮蔽與拒絕實作屬推論 |
| C7 | Redirect URI 精確比對 | Public client 必須先註冊 redirection endpoint；完整 URI 字串精確比對；僅 native localhost 埠號的例外照 RFC 處理 | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc6749.md` §3.1.2.2 L1112-L1129；`rfc9700.md` §2.1 L245-L249 |
| C8 | PKCE 強制 | Public client authorization code 要求 `code_challenge`；優先 S256；token endpoint 驗 `code_verifier`；拒絕無 challenge 卻補 verifier 的降級 | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc9700.md` §2.1.1 L293-L330；`rfc7636.md` §4.2 L443-L447；§4.6 L561-L564 |
| C9 | `client_id` 邊界 | 只把 `client_id` 用作 client 選路、policy key 與授權碼綁定；confidential 缺憑證時拒；public 授權碼換發要求相符 `client_id` | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc6749.md` §2.2 L842-L845；§3.2.1 L1261-L1268；§4.1.3 L1679-L1681 |
| C10 | Confidential grant 邊界 | `client_credentials` grant 僅允許註冊為 confidential 的 client；public 權限清單不得包含此 grant | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc6749.md` §4.4 L2287-L2288 |
| C11 | Public refresh 保護 | 對 public client 選定並記錄：sender-constrained refresh token 或 rotation；輪替時舊 token 失效，重放觸發撤銷／重新授權 | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc9700.md` §2.2.2 L386-L389；§4.14.2 L1983-L2010；`rfc6749.md` §6 L2703-L2709 |
| C12 | DPoP 邊界 | 若啟用 DPoP，只在 token/API 用作 sender-constraining；驗 proof 要求；不把 DPoP 當 client authentication；DPoP 與 confidential authentication 並用時需明了兩者只在同一 TLS tunnel 內共現 | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc9449.md` §1 L144-L148；§3 L327-L332；§4.3 L487-L523；§5 L527-L561；§11.11 L1536-L1548 |
| C13 | 錯誤與回應 | 認證失敗回 `invalid_client`；經 Authorization header 嘗試時回 401 並附相符 `WWW-Authenticate`；成功 token 回應帶 `no-store`／`no-cache`；不在錯誤中回傳 secret | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc6749.md` §5.2 L2517-L2542；§5.1 L2476-L2480 |

## E4. 遷移方案（實作政策）

1. M0【實作推論】凍結新增 public client secret：盤點所有 client，依「能否由受控後端保密憑證」重分類 SPA、行動 App、伺服器整合；把仍用 query secret、body secret、單用 `client_id` 或內嵌 secret 的 client 列為待遷移。
2. M1【實作推論】先修正註冊資料：為每個 client 建立 `client_type`、精確 redirect URI、允許 grant、`token_auth_method`；SPA/App 與 backend 分拆為不同 `client_id`。此步驟依 RFC 6749 §2、§2.1、§2.3.2，但實際欄位格式與審批流程由平台定義（`rfc6749.md` §2 L721-L757；§2.1 L783-L789；§2.3.2 L944-L950）。
3. M2【實作推論】Confidential 後端先簽發新憑證或新非對稱金鑰，採 Basic 或 RFC 9700 RECOMMENDED 的方法；新舊憑證並存、切換先後、舊憑證撤銷時間均由平台風險政策決定。四份 RFC 未給固定重疊期或輪替 API（`rfc9700.md` §2.5 L445-L457；`rfc6749.md` §3.2.1 L1239-L1248）。
4. M3【實作推論】SPA/行動 App 移除所有共用 `client_secret`，改走授權碼 + PKCE S256；public client 的 `client_id` 保留作識別綁定，不當認證；refresh token 依 E2.3 選 sender-constraining 或 rotation（`rfc9700.md` §2.1.1 L289-L325；§2.2.2 L386-L389）。
5. M4【實作推論】Token endpoint 上線強制檢查：query 中 client secret 不作認證、Basic 與 body 不可並用、confidential 缺認證拒絕、public client 不可用 `client_credentials`；錯誤回應依 RFC 6749 §5.2，不自行承諾 RFC 未定的錯誤碼（`rfc6749.md` §2.3.1 L919-L924；§5.2 L2517-L2542）。
6. M5【實作推論】完成門檻以測試全過與流量證據為準：不再有 SPA/App 共用 secret，query secret 嘗試不獲得 token，confidential 新方法可用、舊憑證依政策失效，public refresh 保護可驗證。遷移期限不寫成 RFC 強制秒數；四份 RFC 對期限、重疊期與撤銷通知為 UNSPECIFIED。

## E5. 正負面測試案例

### 5.1 註冊與憑證下發

| ID | 類型 | 案例 | 預期結果 | 標籤與依據 |
|---|---|---|---|---|
| R-P1 | 正面 | 註冊 SPA（public、user-agent）與行動 App（public、native），提供精確 redirect URI、grant 與 PKCE 設定 | 成功註冊；回傳 public `client_id`，不簽發共用 `client_secret`／client password | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc6749.md` §2 L748-L757；§3.1.2.2 L1112-L1120；§10.1 L3028-L3033 |
| R-N1 | 負面 | 對 SPA 或共用行動 App 嘗試要求／自動核發 client password 或共用靜態 secret | 不得簽發；不得把它標成 confidential 認證邊界 | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc6749.md` §2.1 L816-L836；§10.1 L3028-L3033 |
| R-N2 | 負面 | Public client 未註冊 redirect URI，或授權請求用未登記／不精確匹配的 URI | 不允許該註冊或拒絕授權請求；不得以 wildcard 取代精確比對 | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc6749.md` §3.1.2.2 L1112-L1129；`rfc9700.md` §2.1 L245-L249 |
| R-P2 | 正面 | 一個平台同時有 SPA 與受控後端元件 | 兩者以獨立 client 註冊；只有後端元件持有 confidential 憑證 | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc6749.md` §2.1 L783-L789、L808-L814；拆分細節屬實作推論 |
| R-N3 | 負面 | Client 嘗試自選與使用者命名空間衝突的 `client_id` | 平台不應接受造成混淆的 client-controlled `client_id`；無法避免時 token 類型必須可區分 | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc9700.md` §4.15.1 L2057-L2063 |

### 5.2 Confidential client authentication

| ID | 類型 | 案例 | 預期結果 | 標籤與依據 |
|---|---|---|---|---|
| A-P1 | 正面 | 已發 client password 的 confidential client 以正確 HTTP Basic（form-urlencoded 後 Base64）換 token | 認證成功，取得 token | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc6749.md` §2.3.1 L884-L892 |
| A-P2 | 正面 | Basic secret 含 `+`、`%`、`&`、空白等可編碼字元 | Client 先依 form-urlencoded 規則編碼再送 Basic，認證成功；不可直接把 UTF-8 原文 Base64 | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc6749.md` §2.3.1 L884-L892；Appendix A.1-A.2 L4020-L4030 |
| A-N1 | 負面 | Confidential client 只帶 `client_id`、不帶任何認證憑證 | 不得簽發 token；回 `invalid_client` | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc6749.md` §2.2 L842-L845；§3.2.1 L1228-L1230；§5.2 L2532-L2542 |
| A-N2 | 負面 | Confidential client 用錯 Basic 密碼或未知 `client_id` | 拒絕並回 `invalid_client`；因從 `Authorization` header 嘗試，回 401 且附相符 `WWW-Authenticate` | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc6749.md` §5.2 L2532-L2542 |
| A-N3 | 負面 | 同一請求同時送 Basic header 與 body `client_secret`，或重複 `client_secret` | 拒絕，依 RFC 6749 §5.2 為 `invalid_request` | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc6749.md` §2.3 L879-L880；§5.2 L2525-L2530 |
| A-C1 | 條件正面 | 若平台明確支援 request-body 相容法，且例外 client 無法使用 Basic，送 body `client_id`／`client_secret` | 政策允許時可認證成功；但此文法是 MAY 且 NOT RECOMMENDED | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc6749.md` §2.3.1 L898-L924 |
| A-N4 | 負面 | 平台預設關閉 body client authentication 後，一般 confidential client 改送 body secret | 平台策略拒絕；此嚴格預設是平台政策，不是 RFC 全面禁止 body 法 | 【實作推論】RFC 原強度是 MAY／NOT RECOMMENDED／SHOULD 限用（`rfc6749.md` §2.3.1 L898-L924） |
| A-N5 | 負面 | 把 `client_secret` 放進 token request 的 query string（即使授權碼有效） | 不得依 query 內 secret 認證成功，亦不得簽發 token；RFC 未固定該情境錯誤碼 | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】client 端禁令見 `rfc6749.md` §2.3.1 L922-L924；伺服器拒絕與否屬實作推論，錯誤碼屬 UNSPECIFIED |
| A-P3 | 正面 | 合法 token 請求成功回應 | 回應為 JSON token response，含 `Cache-Control: no-store`、`Pragma: no-cache` | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc6749.md` §5.1 L2476-L2480 |
| A-N6 | 負面 | 用 HTTP GET 或明文 HTTP 呼叫 token endpoint | Client 資格測試應判定不符 POST／TLS 要求；伺服器不得讓明文請求取得 token | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc6749.md` §3.2 L1213-L1219；§10.8 L3258-L3260 |

### 5.3 Public client、PKCE、DPoP 與 refresh

| ID | 類型 | 案例 | 預期結果 | 標籤與依據 |
|---|---|---|---|---|
| P-P1 | 正面 | SPA public client 用 authorization code + PKCE S256；授權請求有 challenge，token request 帶正確 `code_verifier`、相符 `client_id`、無 secret | 成功取得 token；`client_id` 僅作綁定 | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc9700.md` §2.1.1 L293-L330；`rfc7636.md` §4.5 L530-L540；`rfc6749.md` §3.2.1 L1261-L1268 |
| P-N1 | 負面 | 要求 PKCE 的 public client 授權請求缺 `code_challenge` | 回 authorization error `invalid_request` | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc7636.md` §4.4.1 L502-L507 |
| P-N2 | 負面 | Token request 缺 `code_verifier` 或 verifier 與原 challenge 不符 | 拒絕並回 `invalid_grant` | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc7636.md` §4.6 L544-L564；`rfc9700.md` §2.1.1 L323-L325 |
| P-N3 | 負面 | 原授權請求未帶 challenge，token request 卻帶 `code_verifier` | 必須拒絕降級請求；具體錯誤碼四份文件未指定 | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc9700.md` §4.8.2 L1519-L1522；錯誤碼 UNSPECIFIED |
| P-N4 | 負面 | 能使用 S256 的 public client 改用 `plain`，或 S256 失敗後降級重試 `plain` | 合規測試判失敗；`plain` SHOULD NOT 用於新實作，client MUST NOT 在嘗試 S256 後降級 | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc7636.md` §4.2 L443-L447；§7.2 L722-L723、L748-L756 |
| P-N5 | 負面 | 將 client A 的授權碼拿到 client B 的 token request 使用（含錯誤 `client_id` 或錯誤 confidential 認證） | 拒絕，不得把 A 的授權碼換成 B 的 token | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc6749.md` §3.2.1 L1228-L1237、L1261-L1268；§4.1.3 L1671-L1681；§5.2 L2544-L2549 |
| P-N6 | 負面 | Public client 直接使用 `client_credentials` grant type | 拒絕；此 grant 僅限 confidential client | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc6749.md` §4.4 L2287-L2288 |
| P-P2 | 正面（若採 DPoP） | Public client 送有效 `DPoP` proof 的 token request | 取得 DPoP-bound token，response `token_type` 為 `DPoP`；public refresh token 綁到該金鑰 | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc9449.md` §5 L527-L568、L610-L621 |
| P-N7 | 負面（若採 DPoP） | Token request 缺 `DPoP` header（且客戶端註冊 `dpop_bound_access_tokens=true`）、或 proof 無效／`alg:none`／簽章失敗 | 缺 header 必須拒絕；無效 proof 回 `invalid_dpop_proof` | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc9449.md` §4.3 L487-L521；§5 L527-L561；§5.2 L677-L682 |
| P-N8 | 負面 | 有效 DPoP proof 但沒有 confidential client authentication，卻嘗試以 confidential client 身分換發 | 必須失敗；有效 DPoP 不能補足 client authentication | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc9449.md` §1 L144-L148；§3 L327-L332；`rfc6749.md` §3.2.1 L1228-L1230；此組合拒絕屬直接推論 |
| P-P3 | 正面 | Public client 的 refresh token 採 rotation：使用最新 refresh token，舊 token 已失效 | 簽發新 refresh token；舊 token 重用被偵測，平台依政策撤銷 active refresh token | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc9700.md` §2.2.2 L386-L389；§4.14.2 L1983-L2010；`rfc6749.md` §6 L2703-L2709 |

### 5.4 遷移與負面回歸

| ID | 類型 | 案例 | 預期結果 | 標籤與依據 |
|---|---|---|---|---|
| M-P1 | 正面 | 遷移前盤點：每個 client 均有類型、redirect URI、grant 與認證方法映射 | 全體 client 可被政策枚舉；未知 client type 或無認證映射者不得啟用 | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc6749.md` §2 L748-L757；§2.3.2 L946-L950；管理清單本身屬實作 |
| M-N1 | 負面 | 遷移後 SPA/App 仍送舊共用 secret 或舊版 SPA 入口 | 不得再用靜態 secret 當 public client 認證；舊流程應依平台切換政策失效 | 【實作推論】RFC 6749 §10.1 L3028-L3033 的禁令；淘汰時點 UNSPECIFIED |
| M-N2 | 負面 | 舊 confidential client 在輪替後仍用舊 secret；新 secret 或新金鑰可用 | 舊憑證依平台政策被拒，新憑證成功；輪替重疊期與撤銷時點不是 RFC 強制值 | 【實作推論】`rfc6749.md` §3.2.1 L1239-L1248；固定期限 UNSPECIFIED |
| M-N3 | 負面 | 任何 client 嘗試把 `client_secret` 放 query string 呼叫 token endpoint | 不獲 token、不建立認證；不得在錯誤回應或日誌回映 secret 原值 | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】client 禁令 `rfc6749.md` §2.3.1 L922-L924；伺服器遮罩與無 token 為實作推論；錯誤碼 UNSPECIFIED |
| M-N4 | 負面 | 相容期後仍嘗試只用 `client_id` 認證 confidential client | 必須拒絕，回 `invalid_client`；`client_id` 不因遷移而變成秘密 | 【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】`rfc6749.md` §2.2 L842-L845；§5.2 L2532-L2542 |
| M-N5 | 邊界 | 測試要求固定「幾秒後撤銷」「雙 secret 必須重疊多久」「必須用特定儲存技術」 | 不能列為 RFC 必須條款；這些屬 UNSPECIFIED，只能作平台自訂風險政策 | 【未規定／UNSPECIFIED】`rfc6749.md` §2 L721-L725；§3.2.1 L1239-L1248；四檔未載 |

# Limitations（限制與未規定）

- L1【未規定／UNSPECIFIED】本目錄四份 RFC 未定義 client credential 的固定壽命、輪替週期、雙憑證重疊時間、撤銷生效時間或遷移截止日；任何此類數字只能是平台風險政策，不是 RFC 強制值（`rfc6749.md` §3.2.1 L1239-L1248）。
- L2【未規定／UNSPECIFIED】Client secret 的長度上限、隨機產生方式、儲存媒體（例如硬體金鑰或特定資料庫）、金鑰輪替 API、註冊 API 與撤銷端點不在四份文件中；`client_secret` ABNF 只列 `*VSCHAR`（`rfc6749.md` Appendix A.2 L4026-L4030；§2 L721-L725）。
- L3【未規定／UNSPECIFIED】Query string 中出現 `client_secret` 的精確 OAuth error、HTTP 狀態碼，以及多個缺陷並存時的檢查先後順序未規定；不得把某個錯誤碼或順序寫成 RFC 必須。
- L4【未規定／UNSPECIFIED】PKCE 降級情境（無 challenge 卻送 `code_verifier`）的具體 error code 未點名；只能陳述必須拒絕，不能指定唯一錯誤碼（`rfc9700.md` §4.8.2 L1519-L1522）。
- L5【未規定／UNSPECIFIED】DPoP proof 的具體可接受時間窗、`jti` 去重方式、nonce 是否部署及何時要求 nonce，並非單一固定值；RFC 9449 只要求時間在可接受窗內，且 proof 檢核可依任一順序執行（`rfc9449.md` §4.3 L487-L523）。
- L6【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】不可把 request-body client authentication 說成 RFC 全面禁止：原文是 `MAY` 支援、`NOT RECOMMENDED`、`SHOULD` 限於無法直接用 Basic 的 client（`rfc6749.md` §2.3.1 L898-L924）。本方案預設停用是較嚴格的實作政策。
- L7【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】不可把 public client 說成一概禁止 client authentication：授權伺服器 `MAY` 建立方法，但 `MUST NOT` 單靠它識別 client（`rfc6749.md` §2.3 L874-L877）。不可把 native 特定安裝／裝置的 `MAY` 例外當成可安全嵌入共用靜態 secret（`rfc6749.md` §10.1 L3028-L3033）。
- L8【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】Confidential client 使用 PKCE 是 RECOMMENDED，不是 MUST；public client 才是 MUST（`rfc9700.md` §2.1.1 L293-L297）。
- L9【RFC 明文 MUST/SHOULD/MAY/NOT RECOMMENDED】DPoP 不是 client authentication；有效 DPoP proof 不能取代 confidential client 的認證義務（`rfc9449.md` §1 L144-L148；§3 L327-L332）。
- L10【未規定／UNSPECIFIED】Client credential 輪替不等於 refresh token rotation；後者對 public client 有 MUST 等級要求，前者的管理程序則未標準化（`rfc9700.md` §2.2.2 L386-L389；§4.14.2 L1983-L2010）。
- L11【實作推論】RFC 9700 對非對稱 client authentication 的 `RECOMMENDED` 僅解釋方向；mutual TLS 與 signed JWT 的完整協定細節不在本目錄四檔中，正式選型仍須另查對應規範。
- L12【未規定／UNSPECIFIED】四檔不規定 CAS／CORS 可怎麼做以外的前端保存策略；RFC 9700 僅說 token endpoint 等 MAY 支援 CORS、authorization endpoint MUST NOT 支援 CORS（`rfc9700.md` §2.6 L497-L503）。CORS 本身不是認證。

## 來源定位索引

- `rfc6749.md` §2.1、§2.2、§2.3、§2.3.1、§2.3.2、§3.1.2.2、§3.2、§3.2.1、§4.1.2、§4.1.3、§4.3.2、§4.4、§4.4.2、§5.1、§5.2、§6、§9、§10.1、§10.2、§10.8、§10.9、Appendix A.1-A.2。
- 原始行號檔案定位：`rfc6749.md:721-757`、`rfc6749.md:761-845`、`rfc6749.md:864-950`、`rfc6749.md:1112-1129`、`rfc6749.md:1208-1268`、`rfc6749.md:1633-1688`、`rfc6749.md:2287-2288`、`rfc6749.md:2476-2549`、`rfc6749.md:2650-2709`、`rfc6749.md:2988-3035`、`rfc6749.md:3258-3273`、`rfc6749.md:4020-4030`。
- `rfc7636.md` §1、§4.1、§4.2、§4.3、§4.4.1、§4.5、§4.6、§7.1、§7.2。
- 原始行號檔案定位：`rfc7636.md:213-216`、`rfc7636.md:413-451`、`rfc7636.md:502-564`、`rfc7636.md:714-756`。
- `rfc9449.md` §1、§3、§4.3、§5、§5.2、§11.11。
- 原始行號檔案定位：`rfc9449.md:144-148`、`rfc9449.md:327-332`、`rfc9449.md:487-523`、`rfc9449.md:527-568`、`rfc9449.md:610-649`、`rfc9449.md:677-682`、`rfc9449.md:1536-1548`。
- `rfc9700.md` §2.1、§2.1.1、§2.1.2、§2.2.2、§2.5、§2.6、§4.3.2、§4.5.3.1、§4.8.2、§4.14.2、§4.15.1。
- 原始行號檔案定位：`rfc9700.md:245-249`、`rfc9700.md:287-330`、`rfc9700.md:353-367`、`rfc9700.md:386-389`、`rfc9700.md:445-457`、`rfc9700.md:497-503`、`rfc9700.md:955-958`、`rfc9700.md:1284-1288`、`rfc9700.md:1519-1522`、`rfc9700.md:1983-2010`、`rfc9700.md:2057-2063`。
