**判定：偽（錯誤）。** 這位工程師把 client 類型、token endpoint 的認證義務，以及 public client 的憑證發放規則混為一談。

以下僅依目前工作目錄中的 `rfc6749.md`（RFC 6749, *The OAuth 2.0 Authorization Framework*, 2012-10）原文，行號均為該檔原始行號。

---

## 一、先區分 confidential client 與 public client

`rfc6749.md` §2.1「Client Types」，第 761–776 行：

> "OAuth defines two client types, based on their ability to authenticate securely with the authorization server (i.e., ability to maintain the confidentiality of their client credentials):
> **confidential**: Clients capable of maintaining the confidentiality of their credentials ..., or capable of secure client authentication using other means.
> **public**: Clients incapable of maintaining the confidentiality of their credentials (e.g., clients executing on the device used by the resource owner, such as an installed native application or a web browser-based application), and incapable of secure client authentication via any other means."

更具體地：

- **Web application**：第 808–814 行明定其為 "a confidential client running on a web server"，憑證儲存在 Web 伺服器，不對 resource owner 暴露。
- **User-agent-based application**：第 816–823 行明定其為 "a public client"，程式在使用者裝置的 browser 等 user-agent 中執行，「Protocol data and credentials are easily accessible」。
- **Native application**：第 825–830 行明定其為 "a public client installed and executed on the device used by the resource owner"，且：

> "It is assumed that any client authentication credentials included in the application can be extracted."（第 828–830 行）

因此，原生 App 與瀏覽器端應用預設是 **public client**；伺服器端 Web application 才是 confidential client。若是同時包含伺服器端與瀏覽器端元件的分散式 client，第 783–789 行說明各元件可有不同 client 類型，且 §2.1 規定若授權伺服器未支援此種組合或未提供註冊指引，client **SHOULD** 將各元件分別註冊為不同 client。

---

## 二、Token endpoint 的 MUST／MAY／MUST NOT

### 1. 不是「所有 client」都 MUST 認證

`rfc6749.md` §3.2.1「Client Authentication」，第 1228–1231 行：

> "Confidential clients or other clients issued client credentials MUST authenticate with the authorization server as described in Section 2.3 when making requests to the token endpoint."

所以 MUST 的範圍是：

1. **confidential client**；或
2. **其他已被發給 client credentials 的 client**。

不是所有 client 一概 MUST。§4.1.3「Access Token Request」第 1633–1640 行也一致：

> "client_id
> REQUIRED, if the client is not authenticating with the authorization server as described in Section 3.2.1.
>
> If the client type is confidential or the client was issued client credentials (or assigned other authentication requirements), the client MUST authenticate with the authorization server as described in Section 3.2.1."

第 1671–1681 行再要求授權伺服器 MUST：

> "require client authentication for confidential clients or for any client that was issued client credentials ...,
> authenticate the client if client authentication is included,
> ensure that the authorization code was issued to the authenticated confidential client, or if the client is public, ensure that the code was issued to 'client_id' in the request"

換言之，public client 可以在未認證的情況下送 authorization code request，但必須把 code 綁定到 request 中的 `client_id`，而不是要求它以密碼認證。

### 2. Public client 的認證只有 MAY，且不得作為身分識別依據

`rfc6749.md` §2.3「Client Authentication」，第 874–877 行：

> "The authorization server MAY establish a client authentication method with public clients. However, the authorization server MUST NOT rely on public client authentication for the purpose of identifying the client."

同時第 879–880 行：

> "The client MUST NOT use more than one authentication method in each request."

因此：

- 授權伺服器對 public client 建立認證方法：**MAY**；
- 依賴該 public-client 認證來識別 client：**MUST NOT**。

這正是因為 public client 無法保密憑證；RFC 不把 public-client authentication 當成與 confidential-client authentication 同等可靠的 client 身分證明。

### 3. `client_id` 不是認證秘密；未認證 client 仍 MUST 送 `client_id`

§2.2「Client Identifier」，第 840–845 行：

> "The authorization server issues the registered client a client identifier -- a unique string representing the registration information provided by the client. The client identifier is not a secret; it is exposed to the resource owner and MUST NOT be used alone for client authentication."

§3.2.1 第 1261–1268 行：

> "A client MAY use the 'client_id' request parameter to identify itself when sending requests to the token endpoint. In the 'authorization_code' 'grant_type' request to the token endpoint, an unauthenticated client MUST send its 'client_id' to prevent itself from inadvertently accepting a code intended for a client with a different 'client_id'. ... (It provides no additional security for the protected resource.)"

所以 public client 在 authorization code flow 中送 `client_id`，是防範 code 被錯配給不同 client，不是「以 `client_id` 完成 client 認證」，更不能取代 client password。

---

## 三、也不是「MUST 使用 client password 或內嵌 `client_secret`」

即使是 confidential client，RFC 要求的是「依 §2.3 完成認證」，並沒有限定只能用 client password。§2.3 第 864–872 行：

> "If the client type is confidential, the client and authorization server establish a client authentication method suitable for the security requirements of the authorization server. The authorization server MAY accept any form of client authentication meeting its security requirements.
>
> Confidential clients are typically issued (or establish) a set of client credentials used for authenticating with the authorization server (e.g., password, public/private key pair)."

§2.3.2 第 946–950 行也允許：

> "The authorization server MAY support any suitable HTTP authentication scheme matching its security requirements."

若採用 client password，§2.3.1 第 884–892 行則規定：

> "Clients in possession of a client password MAY use the HTTP Basic authentication scheme as defined in [RFC2617] to authenticate with the authorization server. ...
> The authorization server MUST support the HTTP Basic authentication scheme for authenticating clients that were issued a client password."

至於把 `client_id`、`client_secret` 放在 request body，第 898–900、919–924 行明定：

> "Alternatively, the authorization server MAY support including the client credentials in the request-body using the following parameters: ..."
>
> "Including the client credentials in the request-body using the two parameters is NOT RECOMMENDED and SHOULD be limited to clients unable to directly utilize the HTTP Basic authentication scheme ... The parameters can only be transmitted in the request-body and MUST NOT be included in the request URI."

因此，request-body 的 `client_secret` 只是授權伺服器 **MAY** 支援的替代方式，且 **NOT RECOMMENDED**、**MUST NOT** 放在 URI；不是所有 client 在 token endpoint 都 MUST 使用的唯一方法。

---

## 四、Native application 與瀏覽器 public client 的憑證發放規則

這是原主張最直接違反 RFC 的地方。`rfc6749.md` §10.1「Client Authentication」，第 3028–3033 行：

> "The authorization server MUST NOT issue client passwords or other client credentials to native application or user-agent-based application clients for the purpose of client authentication. The authorization server MAY issue a client password or other credentials for a specific installation of a native application client on a specific device."

也就是說：

- 發給 native application 或 user-agent-based application 一組 client password/credentials，供其做 client authentication：**MUST NOT**。
- 唯一容許的有限例外是針對「特定裝置上的特定安裝」發放憑證：**MAY**。這是可選的、逐安裝的憑證，不是所有安裝共用的靜態內嵌密碼。

§9「Native Applications」第 2988–2990 行亦指出：

> "Native applications that use the authorization code grant type SHOULD do so without using client credentials, due to the native application's inability to keep client credentials confidential."

§10.1 第 3035–3038 行並指示：

> "When client authentication is not possible, the authorization server SHOULD employ other means to validate the client's identity -- for example, by requiring the registration of the client redirection URI or enlisting the resource owner to confirm identity."

而 §10.1 第 3010–3015 行另規定 Web application client 必須保密憑證：

> "The authorization server establishes client credentials with web application clients for the purpose of client authentication. ... Web application clients MUST ensure confidentiality of client passwords and other client credentials."

至於「防止 client 冒充」的理由，§10.2「Client Impersonation」第 3051–3060 行反而是：

> "A malicious client can impersonate another client and obtain access to protected resources if the impersonated client fails to, or is unable to, keep its client credentials confidential."
>
> "The authorization server MUST authenticate the client whenever possible. If the authorization server cannot authenticate the client due to the client's nature, the authorization server MUST require the registration of any redirection URI used for receiving authorization responses and SHOULD utilize other means to protect resource owners from such potentially malicious clients."

這裡的 `MUST authenticate ... whenever possible` 不能解釋成要求 public client 內嵌密碼，因為 RFC 同時明定：

- public client 的定義就是無法保密憑證；
- 對 native 與 user-agent-based public client 發放供 client authentication 使用的密碼：**MUST NOT**；
- 當因 client 本質而無法認證時，授權伺服器 **MUST** 要求註冊 redirection URI，並 **SHOULD** 採其他方式保護 resource owner。

---

## 五、更正後的正確表述

1. **Confidential client**（例如伺服器端 Web application）以及任何已獲發 client credentials 的 client，在 token endpoint 依 §3.2.1、§4.1.3 **MUST** 依 §2.3 認證。
2. 認證方法不限定 client password；授權伺服器 **MAY** 接受符合其安全需求的方法，例如 password 或 public/private key pair（§2.3）。若使用 client password，client **MAY** 使用 HTTP Basic，授權伺服器對獲發 client password 的 client **MUST** 支援 HTTP Basic（§2.3.1）。
3. **Public client**（包含 native application 與 browser-based user-agent application）沒有「一律 MUST 以 client password 或內嵌 secret 認證」的義務。授權伺服器 **MAY** 對其建立認證方法，但 **MUST NOT** 依賴該認證來識別 client（§2.3）。
4. 在 authorization code grant 中，未認證的 client **MUST** 送出 `client_id`，授權伺服器 **MUST** 確認 public client 的 code 是發給該 `client_id`（§3.2.1、§4.1.3）；但 `client_id` 本身不是 secret，也 **MUST NOT** 單獨用於 client authentication（§2.2）。
5. 授權伺服器 **MUST NOT** 為 client authentication 目的，對 native application 或 user-agent-based application client 發放 client password 或其他 client credentials；僅 **MAY** 對特定裝置上的特定 native application 安裝發放憑證（§10.1）。因此「發給 native application 一組靜態 client password 供其內嵌」不是 RFC 的要求，並且原則上違反 §10.1 的 `MUST NOT`。