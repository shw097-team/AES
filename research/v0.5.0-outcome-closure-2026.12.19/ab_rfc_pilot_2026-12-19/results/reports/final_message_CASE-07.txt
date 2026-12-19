**判定：偽（False）。** OAuth 2.0 並沒有規定所有 client 在 token endpoint 都 `MUST` 以 client password 或內嵌 `client_secret` 認證；相反地，RFC 6749 明確區分 **confidential client** 與 **public client**，且對 native application / user-agent-based application 發放「用於 client authentication 的 client password 或其他 client credentials」是 **`MUST NOT`**。以下均僅引自目前工作目錄中的 RFC 檔案。

---

## 1. 先區分 confidential 與 public client

**`rfc6749.md` §2.1 Client Types，行 761–776：**

> OAuth defines two client types, based on their ability to authenticate securely with the authorization server (i.e., ability to maintain the confidentiality of their client credentials):
>
> **confidential**
> Clients capable of maintaining the confidentiality of their credentials (e.g., client implemented on a secure server with restricted access to the client credentials), or capable of secure client authentication using other means.
>
> **public**
> Clients incapable of maintaining the confidentiality of their credentials (e.g., clients executing on the device used by the resource owner, such as an installed native application or a web browser-based application), and incapable of secure client authentication via any other means.

**`rfc6749.md` §2.1，行 816–836：**

> **user-agent-based application**
> A user-agent-based application is a public client in which the client code is downloaded from a web server and executes within a user-agent (e.g., web browser) on the device used by the resource owner. Protocol data and credentials are easily accessible (and often visible) to the resource owner.
>
> **native application**
> A native application is a public client installed and executed on the device used by the resource owner. Protocol data and credentials are accessible to the resource owner. It is assumed that any client authentication credentials included in the application can be extracted.

因此，**原生 App 與瀏覽器端應用都被 RFC 6749 歸類為 public client**；且 native application 內含的 client authentication credentials 被假定為可被抽取。

---

## 2. Token endpoint 的 `MUST` 只有對 confidential client 或已獲發 credentials 的 client

**`rfc6749.md` §3.2.1 Client Authentication，行 1228–1231：**

> **Confidential clients or other clients issued client credentials MUST authenticate with the authorization server as described in Section 2.3 when making requests to the token endpoint.**

也就是說，`MUST` 的對象是「confidential clients」或「其他被發給 client credentials 的 clients」，**不是所有 client**。

**`rfc6749.md` §4.1.3 Access Token Request，行 1633–1640：**

> client_id
> REQUIRED, if the client is not authenticating with the authorization server as described in Section 3.2.1.
>
> **If the client type is confidential or the client was issued client credentials (or assigned other authentication requirements), the client MUST authenticate with the authorization server as described in Section 3.2.1.**

**`rfc6749.md` §4.1.3，行 1671–1681：**

> The authorization server MUST:
>
> o require client authentication for confidential clients or for any client that was issued client credentials (or with other authentication requirements),
>
> o authenticate the client if client authentication is included,
>
> o ensure that the authorization code was issued to the authenticated confidential client, or **if the client is public, ensure that the code was issued to "client_id" in the request**, ...

---

## 3. 對 public client 的 client authentication：`MAY`，但 `MUST NOT` 依賴其識別 client

**`rfc6749.md` §2.3 Client Authentication，行 874–877：**

> **The authorization server MAY establish a client authentication method with public clients. However, the authorization server MUST NOT rely on public client authentication for the purpose of identifying the client.**

**`rfc6749.md` §3.2.1，行 1261–1268：**

> **A client MAY use the "client_id" request parameter to identify itself when sending requests to the token endpoint. In the "authorization_code" "grant_type" request to the token endpoint, an unauthenticated client MUST send its "client_id" to prevent itself from inadvertently accepting a code intended for a client with a different "client_id".**

這也與 §2.2 一致：`rfc6749.md` §2.2 Client Identifier，行 842–845：

> **The client identifier is not a secret; it is exposed to the resource owner and MUST NOT be used alone for client authentication.**

所以，public client 在 token endpoint 使用 `client_id` 是「識別」而非 client authentication；未經認證的 public client 在 authorization code grant 中甚至 `MUST` 送出 `client_id`，但 RFC 6749 並未要求它送出 client password / `client_secret`。

---

## 4. 即便對 confidential client，也不是 `MUST` 使用 client password 或 `client_secret`

**`rfc6749.md` §2.3，行 864–872：**

> If the client type is confidential, the client and authorization server establish a client authentication method suitable for the security requirements of the authorization server. **The authorization server MAY accept any form of client authentication meeting its security requirements.**
>
> Confidential clients are typically issued (or establish) a set of client credentials used for authenticating with the authorization server (e.g., password, public/private key pair).

**`rfc6749.md` §2.3.1 Client Password，行 884–892：**

> **Clients in possession of a client password MAY use the HTTP Basic authentication scheme** as defined in [RFC2617] to authenticate with the authorization server. ...
>
> **The authorization server MUST support the HTTP Basic authentication scheme for authenticating clients that were issued a client password.**

這裡的 `MUST` 是綁在「授權伺服器」與「已獲發 client password 的 clients」上，不是要求所有 client 都使用 client password。

**`rfc6749.md` §2.3.1，行 898–924：**

> Alternatively, **the authorization server MAY support including the client credentials in the request-body** using the following parameters:
>
> client_id
> REQUIRED. ...
>
> client_secret
> REQUIRED. The client secret. ...
>
> **Including the client credentials in the request-body using the two parameters is NOT RECOMMENDED** and SHOULD be limited to clients unable to directly utilize the HTTP Basic authentication scheme ... The parameters can only be transmitted in the request-body and **MUST NOT be included in the request URI**.

**`rfc6749.md` §2.3.2 Other Authentication Methods，行 946–950：**

> **The authorization server MAY support any suitable HTTP authentication scheme matching its security requirements.** When using other authentication methods, the authorization server MUST define a mapping between the client identifier (registration record) and authentication scheme.

因此，「所有 client 都 `MUST` 以 client password 或內嵌 `client_secret` 認證」不僅不適用於 public client，**對 confidential client 而言也不是 RFC 6749 的規定**：RFC 只要求 confidential client 或已獲發 credentials 的 client 必須「authenticate」，但認證方法可以是任何符合安全需求的形式，`MAY` 由授權伺服器接受；client password / HTTP Basic 只是其中一種。

---

## 5. Native application 不可發給靜態內嵌的 client password / credentials

**`rfc6749.md` §10.1 Client Authentication，行 3028–3033：**

> **The authorization server MUST NOT issue client passwords or other client credentials to native application or user-agent-based application clients for the purpose of client authentication.** The authorization server **MAY** issue a client password or other credentials for a specific installation of a native application client on a specific device.

這直接否定了「授權伺服器應該發給 native application 一組靜態 client password 供其內嵌」的主張：

- 對 native application 或 user-agent-based application，為 client authentication 目的發放 client password 或其他 client credentials：**`MUST NOT`**。
- 對「某一部特定裝置上的某一次特定 native application 安裝」發放 client password 或其他 credentials：**`MAY`**，但不是 `MUST`，也不是 `SHOULD`；而且此情形必須是 **per-installation**，不是所有安裝共用、內嵌於 App 的靜態 secret。

**`rfc6749.md` §9 Native Applications，行 2988–2990：**

> Native applications that use the authorization code grant type **SHOULD do so without using client credentials**, due to the native application's inability to keep client credentials confidential.

**`rfc6749.md` §10.1，行 3035–3042：**

> **When client authentication is not possible, the authorization server SHOULD employ other means to validate the client's identity** -- for example, by requiring the registration of the client redirection URI or enlisting the resource owner to confirm identity. A valid redirection URI is not sufficient to verify the client's identity when asking for resource owner authorization but can be used to prevent delivering credentials to a counterfeit client after obtaining resource owner authorization.

**`rfc6749.md` §10.2 Client Impersonation，行 3055–3062：**

> **The authorization server MUST authenticate the client whenever possible. If the authorization server cannot authenticate the client due to the client's nature, the authorization server MUST require the registration of any redirection URI used for receiving authorization responses and SHOULD utilize other means to protect resource owners from such potentially malicious clients.**

因此，RFC 6749 對 client impersonation 的處理不是「所有 client 都發靜態 secret」，而是：能認證時 `MUST` 認證；因 client 性質不能認證時，`MUST` 要求註冊 redirection URI，並 `SHOULD` 採取其他保護措施。

---

## 6. 後續 RFC 對 public client 的補充

### RFC 7636（PKCE）

**`rfc7636.md` §1 Introduction，行 213–216：**

> The attacker has access to the OAuth 2.0 [RFC6749] "client_id" and "client_secret" (if provisioned). All OAuth 2.0 native app client-instances use the same "client_id". **Secrets provisioned in client binary applications cannot be considered confidential.**

**`rfc7636.md` §4.5，行 530–540：**

> Upon receipt of the Authorization Code, the client sends the Access Token Request to the token endpoint. In addition to the parameters defined in the OAuth 2.0 Access Token Request (Section 4.1.3 of [RFC6749]), it sends the following parameter:
>
> **code_verifier**
> REQUIRED. Code verifier

### RFC 9700（OAuth 2.0 Security Best Current Practice）

**`rfc9700.md` §2.1.1 Authorization Code Grant，行 289–294：**

> Clients MUST prevent authorization code injection attacks (see Section 4.5) and misuse of authorization codes using one of the following options:
>
> * **Public clients MUST use PKCE [RFC7636] to this end**, as motivated in Section 4.5.3.1.
>
> * For confidential clients, the use of PKCE [RFC7636] is RECOMMENDED, ...

**`rfc9700.md` §2.1.1，行 321–325：**

> **Authorization servers MUST support PKCE [RFC7636].**
>
> **If a client sends a valid PKCE code_challenge parameter in the authorization request, the authorization server MUST enforce the correct usage of code_verifier at the token endpoint.**

**`rfc9700.md` §4.14.2，行 1983–1990：**

> **Authorization servers MUST utilize one of these methods to detect refresh token replay by malicious actors for public clients:**
>
> * **Sender-constrained refresh tokens:** the authorization server cryptographically binds the refresh token to a certain client instance, e.g., by utilizing [RFC8705] or [RFC9449].
>
> * **Refresh token rotation:** ...

### RFC 9449（DPoP）

**`rfc9449.md` §3 Concept，行 327–332：**

> **The DPoP mechanism presented herein is not a client authentication method. In fact, a primary use case of DPoP is for public clients (e.g., single-page applications and applications on a user's device) that do not use client authentication.** Nonetheless, DPoP is designed to be compatible with private_key_jwt and all other client authentication methods.

**`rfc9449.md` §1 Introduction，行 144–148：**

> DPoP can be used to sender-constrain access tokens regardless of the client authentication method employed, but **DPoP itself is not used for client authentication**. DPoP can also be used to sender-constrain refresh tokens issued to public clients (those without authentication credentials associated with the client_id).

---

## 7. 更正後的正確敘述

1. **Confidential client**：
   - 與授權伺服器建立 client authentication method；授權伺服器 **`MAY`** 接受任何符合其安全需求的 client authentication 形式（`rfc6749.md` §2.3，行 864–868）。
   - 若 client type 為 confidential，或該 client 已被發給 client credentials，則在 token endpoint **`MUST`** authenticate（`rfc6749.md` §3.2.1，行 1228–1231；§4.1.3，行 1637–1640）。
   - 若被發給 client password，授權伺服器 **`MUST`** 支援 HTTP Basic 認證（§2.3.1，行 890–892）；但使用 HTTP Basic 是 client 的 **`MAY`**（行 884–885）。把 credentials 放在 request-body 是 **`NOT RECOMMENDED`**，且 **`MUST NOT`** 放在 request URI（§2.3.1，行 919–924）。授權伺服器亦 **`MAY`** 支援其他合適的 HTTP authentication scheme（§2.3.2，行 946–950）。

2. **Public client（包括 native application 與 user-agent-based / browser-based application）**：
   - 授權伺服器 **`MAY`** 與 public client 建立 client authentication method，但 **`MUST NOT`** 為了識別 client 而依賴 public client authentication（§2.3，行 874–877）。
   - RFC 6749 並未要求 public client 在 token endpoint 以 client password / `client_secret` 認證；未經認證的 public client 在 authorization code grant 的 token request 中 **`MUST`** 送出 `client_id`，而該 `client_id` 不是 secret（§2.2，行 842–845；§3.2.1，行 1261–1268；§4.1.3，行 1633–1635）。
   - 對 native application 或 user-agent-based application 發放用於 client authentication 的 client password 或其他 client credentials 是 **`MUST NOT`**；授權伺服器僅 **`MAY`** 針對「特定裝置上的特定 native application 安裝」發放 credentials（§10.1，行 3028–3033）。
   - Native application 使用 authorization code grant 時 **`SHOULD`** 不使用 client credentials（§9，行 2988–2990）。
   - 授權伺服器 **`MUST`** 在可行時認證 client；若因 client 性質無法認證，則 **`MUST`** 要求註冊 redirection URI，並 **`SHOULD`** 採用其他保護措施（§10.2，行 3055–3062；§10.1，行 3035–3042）。
   - Public client 使用 authorization code grant 時 **`MUST`** 使用 PKCE；授權伺服器 **`MUST`** 支援 PKCE，並對帶有有效 `code_challenge` 的流程在 token endpoint **`MUST`** 強制驗證 `code_verifier`（`rfc9700.md` §2.1.1，行 289–294、321–325）。

**簡言之：** 該工程師的主張是假的。`MUST` 的是「confidential client（或已獲發 client credentials 的 client）在 token endpoint 必須認證」，不是「所有 client 必須使用 client password / 內嵌 `client_secret`」。對 native application 與瀏覽器端 public client 發放供內嵌的靜態 client password，更是 RFC 6749 §10.1 明文禁止的 `MUST NOT`；正確方向是 public client 使用 PKCE（RFC 9700 §2.1.1 的 `MUST`），必要時採 sender-constraining（如 DPoP，RFC 9449）或 refresh token rotation（RFC 9700 §4.14.2），而不是內嵌靜態 secret。