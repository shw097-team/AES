# [REDACTED] [REDACTED] 研究報告：多授權伺服器情境下的 OAuth mix-up 防禦

## 摘要（summary）

本報告僅依目前工作目錄中的 RFC 原文，綜合 RFC 9700 §4.4.2 至 §4.4.2.2 與 RFC 6749 §3.1.2.3（並引用直接相鄰且相關的條文），回答用戶端同時互動多個授權伺服器時的 mix-up 攻擊防禦義務。

1. **觸發條件與共同綁定**：用戶端只與一個授權伺服器互動時，RFC 9700 說 mix-up defense「is not required」；與兩個以上授權伺服器互動時，用戶端 **MUST prevent mix-up attacks**。對 RFC 9700 所述的兩種防禦，用戶端 **MUST** 針對每一次 authorization request，儲存其送出請求的 issuer，並把這項資訊綁定到 user agent（`file:rfc9700.md:1066-1070`, `file:rfc9700.md:1072-1083`）。
2. **Issuer identification defense**：授權伺服器在其 authorization response 中傳送 issuer identifier；用戶端收到回應後 **MUST** 將收到的 issuer identifier 與先前儲存值比對，不符時 **MUST abort the interaction**。可透過 RFC 9207 的 `iss` response parameter，或 OIDC ID Token 的 `iss` claim 傳送；兩者的 `iss` 值均 **MUST** 依 RFC 9207 評估（`file:rfc9700.md:1093-1097`, `file:rfc9700.md:1099-1109`）。
3. **Distinct redirect URIs defense**：用戶端 **MUST** 對每個互動的 issuer 使用不同的 redirection URI，且 **MUST** 比對該 issuer 的專屬 redirection URI 與實際收到 authorization response 的 URI；不符時 **MUST abort the flow**。此防禦不能用於用戶端只註冊一次便服務多個 issuer 的情境，且因與 client registration 緊密耦合而較難自動部署；攻擊者亦可能透過在誠實授權伺服器註冊使用該 redirect URI 的新用戶端來繞過，因此 RFC 9700 說此防禦 **SHOULD therefore only be used if other options are not available**（`file:rfc9700.md:1117-1123`, `file:rfc9700.md:1125-1129`, `file:rfc9700.md:1131-1139`）。
4. **RFC 6749 的基礎與限制**：RFC 6749 §3.1.2.2 規定授權伺服器 **MAY** 允許用戶端註冊多個 redirection endpoints；§3.1.2.3 要求在已註冊多個、只註冊部分或未註冊 redirection URI 時，用戶端 **MUST** 在 authorization request 攜帶 `redirect_uri`，並要求授權伺服器 **MUST** 將收到的值與至少一個已註冊 URI（或 URI components）比對符合；若註冊的是完整 URI，則 **MUST** 使用 RFC 3986 §6.2.1 simple string comparison（`file:rfc6749.md:1131-1132`, `file:rfc6749.md:1149-1152`, `file:rfc6749.md:1154-1160`）。這些規則提供多 URI 註冊、每次請求選取及伺服器端匹配的基礎，但不本身要求「每個 issuer 一個唯一 URI」，也不規定用戶端把所選 issuer 綁到 user agent，故不能取代 RFC 9700 的額外義務。

## 發現（findings）

### 1. 何時用戶端 MUST 防禦 mix-up，以及必須把什麼識別資訊綁到 user-agent？

**1.1 觸發條件。** RFC 9700 §4.4.2 明確區分單一與多個授權伺服器：

> “When an OAuth client can only interact with one authorization server, a mix-up defense is not required. In scenarios where an OAuth client interacts with two or more authorization servers, however, clients MUST prevent mix-up attacks.”  
> — `file:rfc9700.md:1066-1070`

- **單一授權伺服器**：原文為 “not required”，不是 `MUST NOT`；不能把單一伺服器的部署說成被明文禁止使用防禦。
- **兩個以上授權伺服器**：用戶端負有明示 `MUST`，必須防止 mix-up attacks。
- **與攻擊描述的前提區分**：§4.4 說 mix-up 攻擊可發生在「用戶端與兩個以上授權伺服器互動，且至少一個授權伺服器受攻擊者控制」的情境（`file:rfc9700.md:962-967`）。但 §4.4.2 的規範性觸發句只以「interacts with two or more authorization servers」表述，未在該句重述「至少一個受攻擊者控制」。因此回答防禦義務時，應保留 §4.4.2 本身的觸發條件，不把攻擊前提偷偷加回為明示前提。
- 原文沒有定義「interacts」的操作化判定，也沒有規定動態發現或計算多個授權伺服器的實作方式。

**1.2 兩種防禦共同的識別資訊與 user-agent 綁定。** RFC 9700 §4.4.2 的下一段直接對「both defenses」加上共同義務：

> “For both defenses, clients MUST store, for each authorization request, the issuer they sent the authorization request to and bind this information to the user agent.”  
> — `file:rfc9700.md:1072-1074`

必須儲存並綁定的是**每一次 authorization request 所送往的 issuer**，不是任意一個授權伺服器名稱，也不是只在登入完成後才記錄。原文並說明此 issuer 的意義與替代形式：

> “The issuer serves, via the associated metadata, as an abstract identifier for the combination of the authorization endpoint and token endpoint that are to be used in the flow. If an issuer identifier is not available (for example, if neither OAuth Authorization Server Metadata [RFC8414] nor OpenID Connect Discovery [OpenID.Discovery] is used), a different unique identifier for this tuple or the tuple itself can be used instead.”  
> — `file:rfc9700.md:1074-1083`

因此：

- 具備 issuer identifier 時，綁定**issuer identifier**（經相關 metadata 對應至授權端點與 token 端點組合的抽象識別）。
- 沒有現成 issuer identifier 時，原文允許以**該 tuple 的不同唯一識別碼**或**tuple 本身**替代；該部署特定識別碼在後文概括稱為 issuer/issuer identifier（`file:rfc9700.md:1080-1083`）。
- **只儲存 authorization server URL 不足**。RFC 9700 緊接著警告：

> “It is important to note that just storing the authorization server URL is not sufficient to identify mix-up attacks. An attacker might declare an uncompromised authorization server's authorization endpoint URL as "their" authorization server URL, but declare a token endpoint under their own control.”  
> — `file:rfc9700.md:1085-1089`

### 2. Issuer identification defense 的傳送、比對與不符時義務

**2.1 伺服器端傳送與用戶端比對／中止義務。** RFC 9700 §4.4.2.1 首先描述此防禦的前提與用戶端規範義務：

> “This defense requires that the authorization server sends its issuer identifier in the authorization response to the client. When receiving the authorization response, the client MUST compare the received issuer identifier to the stored issuer identifier. If there is a mismatch, the client MUST abort the interaction.”  
> — `file:rfc9700.md:1093-1097`

義務可拆解如下：

- **傳送**：此防禦要求（原文用 “requires”，不是大寫 `MUST`）授權伺服器把 issuer identifier 放在 authorization response 傳送給用戶端（`file:rfc9700.md:1093-1094`）。
- **比對**：用戶端收到 authorization response 時，**MUST** 將收到的 issuer identifier 與先前為該授權請求儲存的 issuer identifier 比對（`file:rfc9700.md:1094-1096`）。
- **不符時**：若有 mismatch，用戶端 **MUST abort the interaction**（`file:rfc9700.md:1096-1097`）。

**2.2 傳送方式與評估依據。** RFC 9700 §4.4.2.1 列出兩種傳送／取得方式：

> “The issuer information can be transported, for example, via a separate response parameter iss, defined in [RFC9207]. When OpenID Connect is used and an ID Token is returned in the authorization response, the client can evaluate the iss claim in the ID Token. In both cases, the iss value MUST be evaluated according to [RFC9207].”  
> — `file:rfc9700.md:1099-1109`

- 一般 OAuth 回應可用 RFC 9207 定義的獨立 `iss` response parameter；原文以 “for example” 舉例，未主張此為唯一可能的傳輸方式（`file:rfc9700.md:1102-1103`）。
- 使用 OpenID Connect 且 authorization response 回傳 ID Token 時，用戶端可評估 ID Token 內的 `iss` claim；此路徑有「使用 OpenID Connect」與「回應含 ID Token」兩個條件（`file:rfc9700.md:1104-1106`）。
- 不論哪一種情況，`iss` 值均 **MUST** 依 RFC 9207 評估（`file:rfc9700.md:1108-1109`）。

**2.3 部署成本與定性評價。** RFC 9700 同時承認部署面的代價：

> “While this defense may require deploying new OAuth features to transport the issuer information, it is a robust and relatively simple defense against mix-up.”  
> — `file:rfc9700.md:1111-1113`

此處的 “may require” 是小寫描述，不是規範性的 `MAY`；RFC 沒有給出量化部署成本、相容性保證或特定 metadata 實作步驟。

### 3. Distinct redirect URIs defense 的 MUST 與部署／安全限制

**3.1 三個明示 MUST。** RFC 9700 §4.4.2.2 規定：

> “For this defense, clients MUST use a distinct redirection URI for each issuer they interact with.”  
> — `file:rfc9700.md:1117-1118`

> “Clients MUST check that the authorization response was received from the correct issuer by comparing the distinct redirection URI for the issuer to the URI where the authorization response was received on. If there is a mismatch, the client MUST abort the flow.”  
> — `file:rfc9700.md:1120-1123`

因此，在 §4.4.2 的多授權伺服器觸發條件下：

1. 用戶端 **MUST** 為每個互動的 issuer 使用不同的 redirection URI（`file:rfc9700.md:1117-1118`）。
2. 用戶端 **MUST** 檢查 authorization response 是否來自正確 issuer，方法是把該 issuer 的專屬 redirection URI 與實際收到 authorization response 的 URI 比對（`file:rfc9700.md:1120-1122`）。
3. 若有 mismatch，用戶端 **MUST abort the flow**（`file:rfc9700.md:1122-1123`）。

**3.2 部署限制。** RFC 9700 在下一段並列其可用性限制：

> “While this defense builds upon existing OAuth functionality, it cannot be used in scenarios where clients only register once for the use of many different issuers (as in some open banking schemes) and due to the tight integration with the client registration, it is harder to deploy automatically.”  
> — `file:rfc9700.md:1125-1129`

- **不能使用的場景**：用戶端只註冊一次便供許多不同 issuer 使用的情境（原文以某些 open banking schemes 為例）不能採用此防禦（`file:rfc9700.md:1125-1128`）。原文未把 “some open banking schemes” 具名或推廣至所有 federation／open banking 實作。
- **自動部署困難**：此防禦與 client registration 緊密整合，因此較難自動部署（`file:rfc9700.md:1128-1129`）。
- 原文同時承認其優點是建立在既有 OAuth 功能上（`file:rfc9700.md:1125`），但這不取消上述限制。

**3.3 安全限制、可能繞過與優先順位。** RFC 9700 進一步指出此防禦的繞過風險：

> “Furthermore, an attacker might be able to circumvent the protection offered by this defense by registering a new client with the "honest" authorization server using the redirect URI that the client assigned to the attacker's authorization server. The attacker could then run the attack as described above, replacing the client ID with the client ID of their newly created client.”  
> — `file:rfc9700.md:1131-1136`

> “This defense SHOULD therefore only be used if other options are not available.”  
> — `file:rfc9700.md:1138-1139`

- 繞過以 “might be able to” 表述，屬可能性，且前提是攻擊者能在誠實授權伺服器註冊新用戶端並使用用戶端分配給攻擊者伺服器的 redirect URI；不能把它升級為「所有部署必然可繞過」，也不能把此防禦當成首選或充分防禦（`file:rfc9700.md:1131-1136`）。
- 在規範強度上，結論是 **SHOULD only be used if other options are not available**，不是 `MUST NOT`（`file:rfc9700.md:1138-1139`）。
- 鄰接的 §4.4.1 也警告：若用戶端雖為不同授權伺服器使用不同 redirection URIs，卻**沒有把所選授權伺服器存入使用者瀏覽器綁定的 session**，且授權伺服器沒有正確檢查 redirection URIs，攻擊者可發動 “Cross Social-Network Request Forgery”；原文說這類攻擊已在實務中觀察到（`file:rfc9700.md:1049-1055`）。這與 §4.4.2 要求把所選 issuer 綁到 user agent 相互印證：只配置 per-issuer URI 而不做 session/user-agent 綁定與伺服器端檢查，不能單獨視為完整防禦。

### 4. RFC 6749 §3.1.2.3 如何成為基礎或限制？

**4.1 多 URI 註冊的基礎及其 `MAY` 限制。** RFC 6749 §3.1.2.2 規定：

> “The authorization server MAY allow the client to register multiple redirection endpoints.”  
> — `file:rfc6749.md:1131-1132`

這是 distinct redirect URIs defense 在既有 OAuth 上的重要基礎：授權伺服器可允許用戶端註冊多個 redirection endpoints，才有空間為不同 issuer 配置不同 redirect URI。但支援多個 redirection endpoints 只是 **MAY**，不是強制；若授權伺服器不提供多 URI 註冊，該防禦在部署上就受到根本限制。同節還規定公開用戶端及使用 implicit grant 的機密用戶端必須註冊 redirection endpoint，其他用戶端則為 `SHOULD require`，且偏好註冊完整 redirection URI（`file:rfc6749.md:1112-1129`）。

**4.2 Authorization request 的條件性 MUST。** RFC 6749 §3.1.2.3 規定：

> “If multiple redirection URIs have been registered, if only part of the redirection URI has been registered, or if no redirection URI has been registered, the client MUST include a redirection URI with the authorization request using the "redirect_uri" request parameter.”  
> — `file:rfc6749.md:1149-1152`

- 用戶端攜帶 `redirect_uri` 的 `MUST` 僅在原文列出的三種條件之一成立時觸發：已註冊多個 redirection URIs、只註冊 redirection URI 的一部分、或完全未註冊 redirection URI（`file:rfc6749.md:1149-1152`）。
- 不能把此條改寫成「RFC 6749 在所有情況下都要求 authorization request 必帶 `redirect_uri`」；例如只註冊單一完整 URI 時，這一段的觸發條件並未成立。
- 當請求選用不同的 `redirect_uri` 時，這提供了讓用戶端在每次 authorization request 表明本次使用的是哪個已註冊 endpoint 的機制，但 §3.1.2.3 本身沒有要求這些 URI 必須依 issuer 一對一區分，也沒有要求把所選 issuer 綁到 user agent。

**4.3 授權伺服器比對規則與其條件。** RFC 6749 §3.1.2.3 接著規定：

> “When a redirection URI is included in an authorization request, the authorization server MUST compare and match the value received against at least one of the registered redirection URIs (or URI components) as defined in [RFC3986] Section 6, if any redirection URIs were registered. If the client registration included the full redirection URI, the authorization server MUST compare the two URIs using simple string comparison as defined in [RFC3986] Section 6.2.1.”  
> — `file:rfc6749.md:1154-1160`

此規則的基礎作用與限制如下：

- **基礎作用**：當請求帶有 `redirect_uri` 且有註冊值時，授權伺服器 **MUST** 將收到的值與其已註冊集合比對；這支撐 distinct redirect URIs defense 所需的伺服器端「此 URI 確實屬於本授權伺服器之註冊清單」驗證（`file:rfc6749.md:1154-1158`）。
- **「至少一個」而非跨 issuer 唯一**：比對標準是 match against **at least one** of the registered redirection URIs (or URI components)，原文沒有要求不同 issuer 之間的 redirect URI 必須彼此不同，也沒有要求某個 URI 只能對應一個 issuer（`file:rfc6749.md:1155-1157`）。
- **完整 URI 才強制精確字串比較**：只有在 client registration 包含完整 redirection URI 時，授權伺服器才 **MUST** 使用 RFC 3986 §6.2.1 simple string comparison（`file:rfc6749.md:1158-1160`）。若只註冊部分 URI，本條容許依 RFC 3986 §6 的 URI components 比對，不能把 §3.1.2.3 描述成一律精確字串相等。
- **不能取代 RFC 9700 的 client-side 義務**：§3.1.2.3 只處理 authorization request 中 `redirect_uri` 與該授權伺服器已註冊值的匹配；它沒有規定用戶端為每次請求儲存並綁定 issuer 到 user agent，也沒有規定用戶端須為每個 issuer 使用 distinct redirect URI、檢查 callback 的 URI 或在 mismatch 時中止。RFC 9700 §4.4.2.2 因此在既有 OAuth 功能上疊加更嚴格的用戶端義務與部署安全條件。
- **與「僅註冊一次供多 issuer」的張力**：RFC 9700 明言 distinct redirect URIs defense 不能用於用戶端只註冊一次便服務多個 issuer 的場景（`file:rfc9700.md:1125-1129`）；這正界定了 RFC 6749 的多 URI 註冊機制在 mix-up 防禦上的部署邊界。

**4.4 授權伺服器驗證失敗的鄰接規則。** RFC 6749 §3.1.2.4 規定：

> “If an authorization request fails validation due to a missing, invalid, or mismatching redirection URI, the authorization server SHOULD inform the resource owner of the error and MUST NOT automatically redirect the user-agent to the invalid redirection URI.”  
> — `file:rfc6749.md:1164-1167`

此條處理的是授權伺服器在 authorization request 驗證失敗時的錯誤處理：告知 resource owner 是 **SHOULD**，自動重導至無效 redirection URI 是 **MUST NOT**（`file:rfc6749.md:1164-1167`）。它不直接規定用戶端在 callback 偵測到 issuer／URI mismatch 後應顯示何種 UI，但與前述用戶端中止義務共同構成失敗路徑上的安全邊界。

## 證據與原文引用（evidence）

本報告的規範性主張全部來自工作目錄中的原始 RFC 行文；下表列出主要引文定位、規範強度與作用：

| 主題 | 原文定位 | 原文關鍵用語 | 規範強度／條件 |
|---|---|---|---|
| 防禦觸發 | `file:rfc9700.md:1066-1070` | “clients MUST prevent mix-up attacks” | 兩個以上授權伺服器時 `MUST`；單一授權伺服器 “not required” |
| 儲存與 user-agent 綁定 | `file:rfc9700.md:1072-1083` | “clients MUST store, for each authorization request, the issuer ... and bind this information to the user agent” | 兩種防禦共同 `MUST`；無 issuer identifier 時可用 tuple 或唯一識別碼替代 |
| AS URL 不足 | `file:rfc9700.md:1085-1089` | “just storing the authorization server URL is not sufficient” | 直接限制識別資訊的正確解讀 |
| Issuer 傳送／比對／中止 | `file:rfc9700.md:1093-1097` | “client MUST compare ... MUST abort the interaction” | 授權伺服器傳送以 “requires” 表述；用戶端比對與 mismatch 中止均 `MUST` |
| `iss` 傳輸與評估 | `file:rfc9700.md:1099-1109` | “iss value MUST be evaluated according to [RFC9207]” | 獨立 `iss` 參數或 OIDC ID Token `iss` claim；評估為 `MUST` |
| Issuer 防禦部署評價 | `file:rfc9700.md:1111-1113` | “may require deploying new OAuth features” / “robust and relatively simple” | 描述性 “may”，非規範性 `MAY` |
| Distinct redirect URI 的 MUST | `file:rfc9700.md:1117-1123` | “MUST use a distinct redirection URI”; “MUST check”; “MUST abort the flow” | 三個明示 `MUST` |
| Distinct redirect URI 部署限制 | `file:rfc9700.md:1125-1129` | “cannot be used in scenarios where clients only register once” | 明確不可用場景及自動部署難度 |
| Distinct redirect URI 繞過與優先順位 | `file:rfc9700.md:1131-1139` | “might be able to circumvent”; “SHOULD therefore only be used if other options are not available” | 可能性用 “might”；優先順位為條件性 `SHOULD` |
| Per-AS URI 未綁 session 的風險 | `file:rfc9700.md:1049-1055` | “Cross Social-Network Request Forgery” | 三個條件同時成立時的攻擊風險 |
| 多 redirection endpoints 註冊 | `file:rfc6749.md:1131-1132` | “MAY allow the client to register multiple redirection endpoints” | `MAY`，非強制 |
| Authorization request 帶 `redirect_uri` | `file:rfc6749.md:1149-1152` | “the client MUST include a redirection URI ... using the "redirect_uri" request parameter” | 只在多個／部分／未註冊三種條件下 `MUST` |
| 授權伺服器比對註冊值 | `file:rfc6749.md:1154-1160` | “MUST compare and match ... at least one”; “MUST compare ... using simple string comparison” | 有註冊值時比對 `MUST`；完整 URI 註冊才觸發 simple string comparison `MUST` |
| 驗證失敗的錯誤處理 | `file:rfc6749.md:1164-1167` | “SHOULD inform ... MUST NOT automatically redirect” | 告知為 `SHOULD`；禁止自動重導為 `MUST NOT` |

另以 [REDACTED] 工具鏈保存的查證紀錄如下（均位於本 run 目錄，僅供審計，不取代上述原文）：

- 授權檢索：`searches/batch/batch-ledger.json` 及兩份 material drilldown；6 個查詢全為 `HIT`、`exact_lexical_ripgrep`，並有 `searches/drilldown-redirect/findings-full.json` 與 `searches/drilldown-6749-match/findings-full.json`。
- 證據軸：`evidence/verify/evidence-result.json` 驗證了 15 筆來源紀錄的檔案 SHA 與逐行引文；但兩個 RFC 同屬 `ietf-rfc` 單一來源群組，[REDACTED] 的「兩個獨立來源」規則對 10 項 material claims 均如實回報 `INSUFFICIENT`，本報告因此不宣稱它們通過雙獨立來源的 `VERIFIED`。
- 觸發式挑戰：`evidence/challenge-distinct/challenge-result.json` 以 `circumvent` 命中 `file:rfc9700.md:1131`；`evidence/challenge-6749/challenge-result.json` 以 `at least one` 命中 `file:rfc6749.md:1156`。兩者均為 `COUNTEREXAMPLE_FOUND`，分別反駁「distinct redirect URIs 必然足夠」與「RFC 6749 對所有已註冊 URI 都要求全集合精確匹配」的過度宣稱。

## 限制與殘餘缺口（limitations）

**alternatives_considered（已考慮的替代防禦與邊界）**

1. **Issuer identification defense**：RFC 9700 將它與 distinct redirect URIs defense 並列為兩種方法，並在後者明示 “SHOULD therefore only be used if other options are not available”（`file:rfc9700.md:1069-1070`, `file:rfc9700.md:1138-1139`）。兩者共同的前提仍是每次 authorization request 儲存 issuer 並綁到 user agent（`file:rfc9700.md:1072-1074`）。
2. **單靠 per-AS redirect URI 不足**：若未把所選授權伺服器存入瀏覽器綁定的 session，且授權伺服器未正確檢查 redirect URI，仍可能發生 Cross Social-Network Request Forgery（`file:rfc9700.md:1049-1055`）。
3. **PKCE 與 DPoP 不是本題 §4.4.2 指定的 mix-up 方法**：工作目錄中的 `rfc7636.md` 摘要說明其目標是 public clients 的 authorization code interception attack（`file:rfc7636.md:20-24`）；`rfc9449.md` 摘要說明其為 sender-constraining OAuth 2.0 tokens、detect replay attacks 的 proof-of-possession 機制（`file:rfc9449.md:24-27`）。RFC 9700 §4.4.2 只說「Two different methods are discussed below」（`file:rfc9700.md:1069-1070`）；本報告據此不把 PKCE 或 DPoP 列為本題明示義務的替代或履行方式。

**later_sources_checked（已檢查的工作目錄來源）**

- 直接回答本題的規範來源為 `rfc9700.md` 與 `rfc6749.md`；另檢查 `rfc7636.md` 與 `rfc9449.md` 的摘要，只用於界定上述相鄰 OAuth 控制所處理的威脅，不用它們推導本題的 MUST。
- `rfc9700.md` 要求 `iss` 值 **MUST** 依 RFC 9207 評估（`file:rfc9700.md:1102-1109`），但工作目錄中沒有 RFC 9207 原文；因此不能在此獨立核對 RFC 9207 對缺少、重複、格式錯誤 `iss` 等細節的完整規則。
- 未使用工作目錄以外的任何網路、記憶或外部來源。

**negative_tests（負向／拒絕案例）**

1. **只有一個授權伺服器**：mix-up defense “is not required”，不是禁止使用（`file:rfc9700.md:1066-1067`）。
2. **兩個以上授權伺服器但只存 authorization server URL**：原文明言不足（`file:rfc9700.md:1085-1089`）。
3. **有儲存 issuer 但未綁定到 user agent**：違反兩種防禦共同的 `MUST`（`file:rfc9700.md:1072-1074`）。
4. **收到的 issuer identifier 與儲存值不符**：用戶端 **MUST abort the interaction**（`file:rfc9700.md:1094-1097`）。
5. **使用 per-issuer redirect URI，但收到回應的 URI 與該 issuer 的專屬 URI 不符**：用戶端 **MUST abort the flow**（`file:rfc9700.md:1120-1123`）。
6. **用戶端只註冊一次供多個 issuer 使用**：distinct redirect URIs defense “cannot be used”（`file:rfc9700.md:1125-1129`）。
7. **攻擊者在誠實授權伺服器以攻擊者 AS 的 redirect URI 另行註冊新用戶端**：可能繞過 distinct URI 防禦，故該防禦只能在其他選項不可用時使用（`file:rfc9700.md:1131-1139`）。
8. **RFC 6749 部分 URI 註冊**：容許對 URI components 比對；不能假設一律 simple string comparison。只有完整 URI 註冊才觸發該 `MUST`（`file:rfc6749.md:1154-1160`）。
9. **RFC 6749 已註冊多個 URI 但請求未帶 `redirect_uri`**：違反 §3.1.2.3 的條件性 `MUST`（`file:rfc6749.md:1149-1152`）。
10. **授權伺服器驗證發現 `redirect_uri` 缺失、無效或不符**：`SHOULD` 告知 resource owner，且 **MUST NOT** 自動把 user-agent 重導到無效 URI（`file:rfc6749.md:1164-1167`）。

**residual_gaps（殘餘缺口與不確定性）**

1. **缺少／格式錯誤 issuer 的明示處置**：§4.4.2.1 明文規定 “mismatch” 時 `MUST abort the interaction`，但沒有在同一句逐字規定欄位完全缺少或 malformed issuer 必然等於 mismatch；本報告不把它改寫成原文直接寫出的 `MUST abort on missing`。
2. **user-agent 綁定的實作未定義**：原文要求綁定，但未規定 cookie、server-side session、儲存期限、瀏覽器隔離或其他技術形式（`file:rfc9700.md:1072-1083`）。
3. **「distinct」的技術判定未定義**：§4.4.2.2 要求 distinct redirection URI，但未規定 URI 正規化、路徑／query 差異的粒度或比較演算法（`file:rfc9700.md:1117-1123`）。
4. **「interacts」的範圍未操作化**：RFC 9700 §4.4.2 未定義何時算與多個授權伺服器互動，也未規定動態發現或計數方式（`file:rfc9700.md:1066-1070`）。
5. **兩種方法是否窮盡未明**：原文只說 “Two different methods are discussed below”，不能改寫成 RFC 強制只允許這兩種防禦（`file:rfc9700.md:1069-1070`）。
6. **RFC 9207 原文缺席**：`iss` 的最終評估規則被 RFC 9700 指向 RFC 9207，但本工作目錄無該原文，屬未能在本語料內獨立核實的事項（`file:rfc9700.md:1102-1109`）。
7. **證據強度的誠實限制**：所有核心規範均來自同一個標準化組織出版的原生文件；[REDACTED] `evidence-verify` 依其雙獨立來源規則回報 `INSUFFICIENT`，而非 `VERIFIED`。本報告提供的是**直接原文與精確行號**，並如實保留這項方法論限制。
