# Normative completeness checklist (r5)

Use this checklist whenever a research question asks about standards, RFCs,
security requirements, API contracts or version differences.

1. **Split the answer by actor / client type / token type.** Never answer for
   "clients" or "servers" as one undifferentiated group when the document
   distinguishes public vs confidential clients, authorization server vs
   resource server, access vs refresh vs ID tokens, or response types.
2. **Preserve the exact normative strength.** Keep `MUST`, `MUST NOT`,
   `SHOULD`, `SHOULD NOT`, `RECOMMENDED`, `MAY` and `OPTIONAL` separate. Do not
   upgrade `RECOMMENDED`/`MAY` into `MUST`, and do not flatten a conditional
   `SHOULD NOT` into an unconditional ban.
3. **Include every conditional alternative and exception.** If a clause says a
   client type `MAY` use an alternative when additional precautions are met,
   state both the alternative and its conditions. Example from OpenID Connect /
   RFC 9700 §2.1.1: public clients MUST use PKCE; confidential clients have
   PKCE RECOMMENDED, and confidential OpenID Connect clients MAY instead use
   the OpenID Connect nonce and ID Token Claim with additional precautions.
   Omitting such a `MAY` branch is a completeness defect even if the main rule
   is correct.
4. **Name the unique/current method and its qualifier.** If the source says
   `currently the only such method` for `S256`, quote that qualifier rather than
   stating an unqualified eternal rule.
5. **Separate what a client does from what an authorization server must
   support / enforce.** State both obligations with their own locators.
6. **Cite exact readable locators for every material claim** (file + line
   range/section + short verbatim quote). A quote within line bounds is not by
   itself proof of semantic entailment; read the surrounding sentence.
   Build each quote by extracting the cited line range from the authorized
   snapshot (whitespace-normalized), not by retyping from memory; never stitch
   across page headers/footers—widen the range or split the citation instead.
7. **State uncertainties and forbidden overstatements.** If a condition is
   unclear or absent from the authorized corpus, mark it `UNVERIFIED` rather
   than filling from memory.
8. **Literal question-clause closure.** Before emitting the final answer,
   enumerate every explicit clause and cross-reference in the question:
   each sub-question, actor/client type, comparison pair, false premise to
   correct, named RFC section, and any referenced earlier/later RFC. Answer
   each with a readable locator or mark it `UNSPECIFIED`/uncertainty. When a
   prompt contrasts two RFCs, state both sides and their differing normative
   strength/preconditions; omitting one side is a completeness defect even if
   the other side is accurate.
9. **Named/implicated section sweep.** For each RFC section named or directly
   implicated by the scenario, scan its normative sentences for the relevant
   actors and artifacts, not only the prompt's literal wording. Include
   applicable obligations such as client_id transmission/non-secrecy,
   proof identifiers (`jti`, `ath`), TLS/server-authentication requirements,
   redirect/URI scheme restrictions, token-request duties and error responses.
   Where implicated, also check error status/challenge duties such as
   `invalid_client` with HTTP 401 and `WWW-Authenticate`, PKCE server-side
   challenge/code association and `invalid_grant` on mismatch, refresh-token
   unforgeability, open-redirector bans, TLS server authentication at both
   authorization and token endpoints, `client_id` non-secrecy and token-request
   transmission, legacy-grant risk/preconditions, input sanitisation,
   resource-server token validation and token-type metadata.
   This deeper coverage is expected on the controlled high-allowance track, but
   must remain concise and cite readable original locators.
10. **Depth closure for each material point.** Do not stop at naming the rule.
    Pair each material point with its exact normative strength, its conditions
    and exceptions, the risk or rationale it addresses, a concrete actionable
    control, and positive and negative/rejection tests when the question asks
    for engineering application. Cover the attack vectors specific to the
    mechanism (for example open-redirect parameters and encoded/backslash/path
    variants, spoofed forwarding or client-certificate headers, replay or jti
    reuse, wrong signature, revocation/expiry, downgrade, or replica races)
    and label engineering inferences as implementation inference. When
    deciding whether a control is inference or normative, first check whether
    the cited RFC section states a MUST/SHOULD for that control (for example
    input sanitisation, resource-server token validation, TLS server
    authentication); cite the clause and preserve its strength rather than
    mislabelling it as inference. When
    contrasting an older and a newer RFC, quote the older rule's full
    preconditions as well as the newer rule's changed strength (for example,
    the original ROPC premises that the client is highly trusted and other
    grant types are unavailable versus RFC 9700's MUST NOT). Never pad depth
    by inventing thresholds, error codes, algorithms or storage requirements
    absent from the corpus.

Machine helper:

`python <plugin-root>/scripts/ckrs.py evidence-r5-verify --input <json> --out <dir>`
records source quality, operator-fed isolation, `DEFERRED` vs verified claim
dispositions and the formal digest. It complements, never replaces, reading the
original passage.
