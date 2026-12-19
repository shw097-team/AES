以下引用依工作目錄中的檔案原文；行號為 `rfc9700.md`、`rfc6749.md` 的 **1-based 實體行號**。

## (1) 何時用戶端 MUST 防禦 mix-up，以及必須綁定到 user-agent 的識別資訊

### 何時 MUST 防禦

`rfc9700.md` §4.4.2，行 1066–1070：

> “When an OAuth client can only interact with one authorization server, a mix-up defense is not required. In scenarios where an OAuth client interacts with two or more authorization servers, however, clients MUST prevent mix-up attacks.”

因此：

- 用戶端只能與**單一**授權伺服器互動時，不需 mix-up 防禦。
- 用戶端會與**兩個以上**授權伺服器互動時，**clients MUST prevent mix-up attacks**。

### 必須綁定的識別資訊

`rfc9700.md` §4.4.2，行 1072–1074：

> “For both defenses, clients MUST store, for each authorization request, the issuer they sent the authorization request to and bind this information to the user agent.”

也就是說，對**每一個授權請求**，用戶端 MUST 儲存「它把該請求送往哪一個 issuer」，並把這項資訊**綁定到 user-agent**。

`rfc9700.md` §4.4.2，行 1074–1083 進一步說明 issuer 的意義與替代方式：

> “The issuer serves, via the associated metadata, as an abstract identifier for the combination of the authorization endpoint and token endpoint that are to be used in the flow. If an issuer identifier is not available (for example, if neither OAuth Authorization Server Metadata [RFC8414] nor OpenID Connect Discovery [OpenID.Discovery] is used), a different unique identifier for this tuple or the tuple itself can be used instead. For brevity of presentation, such a deployment-specific identifier will be subsumed under the issuer (or issuer identifier) in the following.”

重點：

- 綁定的不是只有授權端點 URL，而是該流程所使用的 **authorization endpoint + token endpoint 組合**之抽象識別。
- 若沒有 issuer identifier，可用該 tuple 的另一個唯一識別碼，或 tuple 本身。

`rfc9700.md` §4.4.2，行 1085–1089 明確指出只存 authorization server URL 不夠：

> “It is important to note that just storing the authorization server URL is not sufficient to identify mix-up attacks. An attacker might declare an uncompromised authorization server's authorization endpoint URL as ‘their’ authorization server URL, but declare a token endpoint under their own control.”

---

## (2) Issuer identification defense 的傳送、比對與不符時義務

### 傳送義務

`rfc9700.md` §4.4.2.1，行 1093–1094：

> “This defense requires that the authorization server sends its issuer identifier in the authorization response to the client.”

授權伺服器必須在**授權回應**中把它的 issuer identifier 送給用戶端。

傳送方式見 `rfc9700.md` §4.4.2.1，行 1099–1109：

> “There are different ways this issuer identifier can be transported to the client:”
>
> - “The issuer information can be transported, for example, via a separate response parameter iss, defined in [RFC9207].”
> - “When OpenID Connect is used and an ID Token is returned in the authorization response, the client can evaluate the iss claim in the ID Token.”
>
> “In both cases, the iss value MUST be evaluated according to [RFC9207].”

### 比對義務與不符時義務

`rfc9700.md` §4.4.2.1，行 1094–1097：

> “When receiving the authorization response, the client MUST compare the received issuer identifier to the stored issuer identifier. If there is a mismatch, the client MUST abort the interaction.”

因此：

1. 收到授權回應時，用戶端 **MUST** 將回應中的 issuer identifier 與先前儲存的 issuer identifier 比對。
2. 兩者不符時，用戶端 **MUST abort the interaction**。

`rfc9700.md` §4.4.2.1，行 1111–1113 補充其部署特性：

> “While this defense may require deploying new OAuth features to transport the issuer information, it is a robust and relatively simple defense against mix-up.”

---

## (3) Distinct redirect URIs defense 的 MUST、部署限制與安全限制

### MUST

`rfc9700.md` §4.4.2.2，行 1117–1118：

> “For this defense, clients MUST use a distinct redirection URI for each issuer they interact with.”

用戶端對它所互動的**每一個 issuer**，MUST 使用不同的 redirection URI。

`rfc9700.md` §4.4.2.2，行 1120–1123：

> “Clients MUST check that the authorization response was received from the correct issuer by comparing the distinct redirection URI for the issuer to the URI where the authorization response was received on. If there is a mismatch, the client MUST abort the flow.”

因此用戶端：

1. **MUST** 比對「該 issuer 所對應的 distinct redirection URI」與「實際收到 authorization response 的 URI」。
2. 不符時，**MUST abort the flow**。

### 部署限制

`rfc9700.md` §4.4.2.2，行 1125–1129：

> “While this defense builds upon existing OAuth functionality, it cannot be used in scenarios where clients only register once for the use of many different issuers (as in some open banking schemes) and due to the tight integration with the client registration, it is harder to deploy automatically.”

限制包含：

- 無法用於用戶端只註冊一次、卻要供多個不同 issuer 使用的場景，例如某些 open banking schemes。
- 因為與 client registration 緊密耦合，較難自動化部署。

### 安全限制

`rfc9700.md` §4.4.2.2，行 1131–1136：

> “Furthermore, an attacker might be able to circumvent the protection offered by this defense by registering a new client with the ‘honest’ authorization server using the redirect URI that the client assigned to the attacker's authorization server. The attacker could then run the attack as described above, replacing the client ID with the client ID of their newly created client.”

也就是攻擊者可能利用「用戶端分配給攻擊者授權伺服器的 redirect URI」向誠實授權伺服器註冊一個新 client，再替換 client ID 來繞過此防禦。

因此 `rfc9700.md` §4.4.2.2，行 1138–1139 結論：

> “This defense SHOULD therefore only be used if other options are not available.”

---

## (4) RFC 6749 的多 URI 註冊與 authorization request 規則：如何成為基礎或限制

`rfc6749.md` §3.1.2.3，行 1149–1152：

> “If multiple redirection URIs have been registered, if only part of the redirection URI has been registered, or if no redirection URI has been registered, the client MUST include a redirection URI with the authorization request using the ‘redirect_uri’ request parameter.”

`rfc6749.md` §3.1.2.3，行 1154–1160：

> “When a redirection URI is included in an authorization request, the authorization server MUST compare and match the value received against at least one of the registered redirection URIs (or URI components) as defined in [RFC3986] Section 6, if any redirection URIs were registered. If the client registration included the full redirection URI, the authorization server MUST compare the two URIs using simple string comparison as defined in [RFC3986] Section 6.2.1.”

### 作為基礎的部分

1. **允許同一 client 註冊多個 redirection URIs，並在授權請求中用 `redirect_uri` 選定其一。**  
   當已註冊多個 redirection URIs、只註冊部分 URI，或未註冊 redirection URI 時，用戶端 MUST 在 authorization request 中帶入 `redirect_uri`（行 1149–1152）。這使 user-end 能針對不同 issuer 在請求中選用對應的 redirection URI，成為 RFC 9700 §4.4.2.2 distinct redirect URIs defense 的協定層基礎。

2. **授權伺服器 MUST 驗證請求中的 redirection URI 與其註冊資料相符。**  
   授權伺服器收到 authorization request 中的 redirection URI 時，MUST 將它與至少一個已註冊的 redirection URI（或 URI components）比對；若註冊的是完整 redirection URI，MUST 使用 simple string comparison（行 1154–1160）。這提供 redirect URI 的伺服器端完整性檢查，可支撐「每個 issuer 使用不同 redirect URI」的部署。

3. **提供明確的請求參數以供動態選用。**  
   `redirect_uri` 是 authorization request 的明確參數，因此用戶端可以依所選 issuer 放入不同的 redirection URI，而不是只能依賴單一固定回呼位置。

### 作為限制的部分

1. **RFC 6749 §3.1.2.3 本身沒有要求「每個 issuer 必須使用不同 redirection URI」。**  
   它只規定多個／部分／未註冊 URI 時，用戶端 MUST 在 authorization request 帶 `redirect_uri`，以及授權伺服器端的比對義務。真正要求「distinct redirection URI for each issuer」的是 `rfc9700.md` §4.4.2.2，行 1117–1118；用戶端端「比對實際收到回應的 URI」也是 RFC 9700 行 1120–1123 另外規定的義務。

2. **它是 per-client 的註冊與請求驗證機制，不建立跨 issuer 的全域唯一性或 issuer-to-URI 綁定。**  
   RFC 6749 §3.1.2.3 只要求授權伺服器把請求值與「至少一個已註冊 URI」比對，並不阻止另一個 client（例如攻擊者）向誠實授權伺服器註冊與用戶端分配給攻擊者 issuer 相同的 redirect URI。這正好對應 RFC 9700 §4.4.2.2，行 1131–1136 所述的新 client 註冊繞過風險。

3. **在「單一註冊供多 issuer 使用」的部署中，無法靠此規則單獨落實 per-issuer distinct redirect URI。**  
   RFC 6749 §3.1.2.3 的設計是針對一個 client registration 的 redirection URI 集合與授權請求驗證；它並不要求多 issuer 場景下必須分開註冊或必須為每個 issuer 配置不同 URI。因此 RFC 9700 §4.4.2.2，行 1125–1129 才指出，對於「only register once for the use of many different issuers」的場景，此防禦無法使用，且因與 client registration 緊密耦合而較難自動部署。

4. **它不能取代 issuer identification defense。**  
   RFC 6749 §3.1.2.3 處理的是 authorization request 中的 `redirect_uri` 與 authorization server 的比對；它沒有要求在 authorization response 中傳送 issuer identifier，也沒有要求用戶端比對收到的 issuer 與儲存的 issuer。該等義務見 `rfc9700.md` §4.4.2.1，行 1093–1097 及行 1099–1109。

### 綜合對應

| 防禦 | RFC 9700 MUST | RFC 6749 §3.1.2.3 的關係 |
|---|---|---|
| Issuer identification | 授權回應傳送 issuer identifier；用戶端 MUST 比對收到的 issuer 與儲存的 issuer，不符 MUST abort（`rfc9700.md` 行 1093–1097） | §3.1.2.3 只處理 `redirect_uri` 請求參數與註冊 URI 的比對，不提供 issuer response 或 issuer 比對機制 |
| Distinct redirect URIs | 每個 issuer MUST 使用 distinct redirection URI；用戶端 MUST 比對回應實際到達 URI，不符 MUST abort（`rfc9700.md` 行 1117–1123） | §3.1.2.3 允許多 URI 註冊、要求請求帶 `redirect_uri`，並要求授權伺服器比對註冊值，構成 deploy 基礎；但不強制 per-issuer distinctness，也不阻止攻擊者以相同 URI 另行註冊 client，且受單一註冊多 issuer 的部署限制 |