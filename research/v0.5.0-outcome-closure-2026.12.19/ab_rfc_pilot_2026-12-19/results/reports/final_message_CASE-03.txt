## 檢索依據

已使用 **CKRS v0.5.0 外掛程式**（`ckrs.py version`、`ckrs.py plugins` 確認為 `0.5.0`），並以 `ckrs.py search` 對目前工作目錄中的 `rfc9700.md`、`rfc6749.md` 執行 `exact_lexical_ripgrep` 精確查詢。以下僅依工作目錄內的 RFC 原文回答；行號為目前檔案之 1-based 行號。

> 範圍限制：`rfc9700.md` 明文引用 RFC 9207，但 RFC 9207 原文不在目前工作目錄，因此以下只說明 RFC 9700 對它的轉引要求，不補寫 RFC 9207 的細部規則。

---

## (1) 何時用戶端 MUST 防禦 mix-up，以及必須綁定到 user-agent 的識別資訊

### 何時觸發 MUST

`rfc9700.md §4.4.2, L1066–1070`：

> When an OAuth client can only interact with one authorization server, a mix-up defense is not required. In scenarios where an OAuth client interacts with two or more authorization servers, however, clients MUST prevent mix-up attacks.

- 用戶端只與 **一個** 授權伺服器互動時：不需要 mix-up defense。
- 用戶端與 **兩個以上** 授權伺服器互動時：用戶端 **MUST prevent mix-up attacks**。
- 攻擊背景則是至少一個授權伺服器受攻擊者控制（`rfc9700.md §4.4, L962–967`）：

> Mix-up attacks can occur in scenarios where an OAuth client interacts with two or more authorization servers and at least one authorization server is under the control of the attacker.

### 必須綁定的識別資訊

`rfc9700.md §4.4.2, L1072–1083`：

> For both defenses, clients MUST store, for each authorization request, the issuer they sent the authorization request to and bind this information to the user agent. The issuer serves, via the associated metadata, as an abstract identifier for the combination of the authorization endpoint and token endpoint that are to be used in the flow. If an issuer identifier is not available (for example, if neither OAuth Authorization Server Metadata [RFC8414] nor OpenID Connect Discovery [OpenID.Discovery] is used), a different unique identifier for this tuple or the tuple itself can be used instead.

重點：

1. 兩種 defense 都必須遵守此要求。
2. 用戶端必須 **針對每一個 authorization request**，儲存「它把 authorization request 送給哪一個 issuer」。
3. 這項資訊必須 **綁定到 user agent**。
4. 該 issuer 透過 metadata 作為 `(authorization endpoint, token endpoint)` 組合的抽象識別；若沒有可用的 issuer identifier，可用該 tuple 的另一個唯一識別碼，或直接使用該 tuple。
5. **不能只存 authorization server URL**（`rfc9700.md §4.4.2, L1085–1089`）：

> It is important to note that just storing the authorization server URL is not sufficient to identify mix-up attacks. An attacker might declare an uncompromised authorization server's authorization endpoint URL as "their" authorization server URL, but declare a token endpoint under their own control.

---

## (2) Issuer Identification Defense 的傳送、比對與不符時義務

`rfc9700.md §4.4.2.1, L1093–1097`：

> This defense requires that the authorization server sends its issuer identifier in the authorization response to the client. When receiving the authorization response, the client MUST compare the received issuer identifier to the stored issuer identifier. If there is a mismatch, the client MUST abort the interaction.

逐項如下：

1. **傳送義務（由授權伺服器）**  
   授權伺服器必須在 **authorization response** 中送出它的 issuer identifier。

2. **比對義務（由用戶端）**  
   用戶端收到 authorization response 時，**MUST compare** 收到的 issuer identifier 與先前儲存的 issuer identifier。

3. **不符時義務**  
   若兩者不符，用戶端 **MUST abort the interaction**。

4. **傳送方式**（`rfc9700.md §4.4.2.1, L1099–1109`）：

   > There are different ways this issuer identifier can be transported to the client:
   >
   > * The issuer information can be transported, for example, via a separate response parameter `iss`, defined in [RFC9207].
   > * When OpenID Connect is used and an ID Token is returned in the authorization response, the client can evaluate the `iss` claim in the ID Token.
   >
   > In both cases, the `iss` value MUST be evaluated according to [RFC9207].

   即：
   - 可用獨立回應參數 `iss`（定義於 RFC 9207）；或
   - 在 OpenID Connect 且 authorization response 回傳 ID Token 時，評估 ID Token 中的 `iss` claim。
   - 無論哪種方式，`iss` 值都 **MUST be evaluated according to RFC 9207**。至於 RFC 9207 的具體評估細節，本工作目錄未收錄其原文，故不進一步推論。

5. **部署特性**（`rfc9700.md §4.4.2.1, L1111–1113`）：

   > While this defense may require deploying new OAuth features to transport the issuer information, it is a robust and relatively simple defense against mix-up.

   此防禦可能需要部署新的 OAuth 功能來傳送 issuer 資訊，但被描述為穩健且相對簡單。

---

## (3) Distinct Redirect URIs Defense 的 MUST、部署與安全限制

### MUST 要求

`rfc9700.md §4.4.2.2, L1117–1123`：

> For this defense, clients MUST use a distinct redirection URI for each issuer they interact with.
>
> Clients MUST check that the authorization response was received from the correct issuer by comparing the distinct redirection URI for the issuer to the URI where the authorization response was received on. If there is a mismatch, the client MUST abort the flow.

1. 用戶端 **MUST use a distinct redirection URI for each issuer** it interacts with。
2. 用戶端 **MUST check** authorization response 是否來自正確 issuer：比對該 issuer 的 distinct redirection URI，與實際收到 authorization response 的 URI。
3. 若比對不符，用戶端 **MUST abort the flow**。

### 部署限制

`rfc9700.md §4.4.2.2, L1125–1129`：

> While this defense builds upon existing OAuth functionality, it cannot be used in scenarios where clients only register once for the use of many different issuers (as in some open banking schemes) and due to the tight integration with the client registration, it is harder to deploy automatically.

- 它建立在既有 OAuth 功能之上。
- 但若用戶端 **只註冊一次卻用於許多不同 issuer**（例如某些 open banking schemes），此防禦 **cannot be used**。
- 因與 client registration 緊密整合，也較難自動化部署。

### 安全限制

`rfc9700.md §4.4.2.2, L1131–1139`：

> Furthermore, an attacker might be able to circumvent the protection offered by this defense by registering a new client with the "honest" authorization server using the redirect URI that the client assigned to the attacker's authorization server. The attacker could then run the attack as described above, replacing the client ID with the client ID of their newly created client.
>
> This defense SHOULD therefore only be used if other options are not available.

- 攻擊者可能規避此防禦：在「honest」授權伺服器上註冊一個新 client，並使用原用戶端分配給攻擊者授權伺服器的那個 redirect URI。
- 攻擊者之後即可替換 client ID 為其新 client 的 client ID，執行前述 mix-up 攻擊。
- 因此此防禦 **SHOULD therefore only be used if other options are not available**。

---

## (4) RFC 6749 的多 URI 註冊與 authorization request 規則如何形成基礎或限制

### 多 URI 註冊的前提

`rfc6749.md §3.1.2.2, L1131–1132` 先允許授權伺服器開放多個 redirection endpoint：

> The authorization server MAY allow the client to register multiple redirection endpoints.

注意這裡是 **MAY**，不是 MUST；RFC 6749 本身不強制授權伺服器必須允許多個 redirection URI。

### Authorization request 與伺服器比對規則

`rfc6749.md §3.1.2.3 "Dynamic Configuration", L1147–1160`：

> If multiple redirection URIs have been registered, if only part of the redirection URI has been registered, or if no redirection URI has been registered, the client MUST include a redirection URI with the authorization request using the `"redirect_uri"` request parameter.
>
> When a redirection URI is included in an authorization request, the authorization server MUST compare and match the value received against at least one of the registered redirection URIs (or URI components) as defined in [RFC3986] Section 6, if any redirection URIs were registered. If the client registration included the full redirection URI, the authorization server MUST compare the two URIs using simple string comparison as defined in [RFC3986] Section 6.2.1.

### 如何成為 Distinct Redirect URIs Defense 的基礎

- RFC 6749 §3.1.2.2 允許註冊多個 redirection endpoints；§3.1.2.3 則提供把特定 redirection URI 放入 authorization request 的機制：
  - 在多個 redirection URI 已註冊、只註冊部分 URI、或未註冊 URI 的情況下，用戶端 **MUST** 用 `"redirect_uri"` request parameter 將 redirection URI 帶入 authorization request（`rfc6749.md §3.1.2.3, L1149–1152`）。
  - 當 authorization request 包含 redirection URI 時，授權伺服器 **MUST compare and match** 收到的值與至少一個已註冊的 redirection URI 或其 URI components（`rfc6749.md §3.1.2.3, L1154–1158`）；若註冊的是完整 URI，則 MUST 使用 simple string comparison（`L1159–1160`）。
- 這提供了 RFC 9700 §4.4.2.2 所需的既有 OAuth 管線：讓用戶端可為不同 issuer 部署不同的 redirect URI，並讓授權伺服器在 authorization request 時驗證該 URI 確實已註冊。RFC 9700 也明言此防禦「builds upon existing OAuth functionality」（`rfc9700.md §4.4.2.2, L1125–1127`）。

### 為何同時是限制

1. **RFC 6749 不要求多 URI，也不要求 URI 與 issuer 一對一**  
   §3.1.2.2 只是 `MAY allow` 多個 redirection endpoints；§3.1.2.3 的 `redirect_uri` 攜帶義務也只在「多個已註冊、只註冊部分、或未註冊」等條件下觸發。RFC 6749 本身沒有規定「每個 issuer 必須有唯一且不同的 redirect URI」。

2. **伺服器比對是「至少一個已註冊 URI」的匹配，不是 issuer 專屬性檢查**  
   §3.1.2.3 要求的是 match against **"at least one of the registered redirection URIs (or URI components)"**（`rfc6749.md §3.1.2.3, L1155–1158`），並沒有加入「該 URI 不得被另一個 client registration 使用」或「該 URI 必須唯一對應某一 issuer」的條件。因此它本身不能阻止 RFC 9700 所述攻擊：攻擊者在 honest AS 用同一個 redirect URI 註冊新 client（`rfc9700.md §4.4.2.2, L1131–1136`）。

3. **若只註冊一次卻服務多個 issuer，就無法採行此防禦**  
   RFC 9700 明確指出，此防禦不能用於「clients only register once for the use of many different issuers」的情境（`rfc9700.md §4.4.2.2, L1125–1129`）。

4. **RFC 6749 的伺服器端比對不能取代 RFC 9700 的用戶端檢查義務**  
   即使授權伺服器依 §3.1.2.3 驗證 redirect URI，RFC 9700 §4.4.2.2 仍另外要求用戶端 MUST 比對「實際收到 authorization response 的 URI」與「該 issuer 的 distinct redirection URI」，不符時 MUST abort the flow（`rfc9700.md §4.4.2.2, L1120–1123`）。

---

## 綜合結論

- **觸發條件**：用戶端可只與一個 AS 互動時不需防禦；只要與 **兩個以上** AS 互動，就 **MUST prevent mix-up attacks**（`rfc9700.md §4.4.2, L1066–1070`）。
- **共同綁定義務**：不論採哪一種 defense，都必須針對每個 authorization request 儲存所送達的 issuer，並將該資訊綁定到 user-agent；若無 issuer identifier，可用 `(authorization endpoint, token endpoint)` tuple 的唯一識別碼或 tuple 本身；不可只存 authorization server URL（`rfc9700.md §4.4.2, L1072–1089`）。
- **Issuer identification defense**：AS 在 authorization response 傳送 issuer identifier（如 `iss` 參數或 OIDC ID Token 的 `iss` claim），client MUST 與儲存的 issuer 比對，不符 MUST abort（`rfc9700.md §4.4.2.1, L1093–1109`）。
- **Distinct redirect URIs defense**：每個 issuer 使用不同 redirect URI，client MUST 比對 response 接收 URI，不符 MUST abort；但存在單一註冊跨多 issuer、自動部署困難及攻擊者於 honest AS 以相同 URI 註冊新 client 等限制，故僅在無其他選項時 SHOULD 使用（`rfc9700.md §4.4.2.2, L1117–1139`）。
- **RFC 6749 的角色**：§3.1.2.2 的 `MAY` 多 URI 註冊、§3.1.2.3 的 `redirect_uri` request 規則及 AS 的 registered-URI 比對，是既有 OAuth 的實作基礎；但其條件式要求與「at least one registered URI」匹配並不保證 issuer 專屬性或跨 client registration 的唯一性，因此仍須依賴 RFC 9700 的用戶端比對與 abort 義務，且無法克服 RFC 9700 指出的部署與安全限制。