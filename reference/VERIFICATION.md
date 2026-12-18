# Release-candidate verification

Run `python3 -B -m unittest -v` at the source root. The automated test uses two separately configured code installations, two generated Ed25519 keys, two SQLite stores, a receiver process bound to an ephemeral loopback port, and a separate sender process. It exchanges only public keys during pairing; the request and receipt are signed messages. The integration suite models independently controlling each endpoint, with scripted fixture-only assent to the previously displayed scope. It does not test separate OS credentials or remote hosts.

| Test | Expected and observed outcome |
| --- | --- |
| Clean install and HTTP round trip | Separate ledgers reach `reviewed` at Desk A and `completed` at Desk B; one execution result. |
| File round trip | Same verified result using request and signed review files. |
| Bitwise content change without a fresh valid signature | Rejected; no task row. |
| Signed unsupported action | `paused_scope`; one waiting row, no result or external side effect. |
| Duplicate request ID and concurrent identical request | Exactly one completion and cached signed review; no duplicate execution. |
| Cached review expired | Fresh signed review returned for the same result, no re-execution. |
| Revoke grant or provide the wrong fingerprint | Pairing or later receipt fails, no result executed. |
| Expired or wrong-board signed request | Rejected, no task result. |
| Wrong key or review with no matching request | Rejected, no transition to reviewed. |
| Duplicate JSON keys and non-loopback cleartext | Rejected. |

The reference signs the exact envelope payload bytes with a fixed application prefix. It validates canonical public keys, strict JSON fields, signature, audience, time, nonce, prior task and allowed action separately. The envelope offers integrity and origin proof tied to the pinned key, not confidentiality. The fixture has no remote TLS termination, provider credentials, or connector onboarding to test. Its loopback success is not evidence for any third-party deployment. A remote transport, independent OS boundary, and business side effects must each be evaluated separately. Do not treat an unsigned HTTP status as proof of a peer response.

## Isolated HTTPS verification

The separate command in [HTTPS.md](HTTPS.md) ran a second clean test using two Linux network and mount namespaces, each with its own endpoint files and key. Caddy terminated TLS 1.3 on the receiver's private test interface and forwarded to its loopback-only backend. Both peers' mount namespaces hid the other endpoint directory. The sender accepted the test CA, rejected an unrelated CA before a signed exchange, and could not reach either plaintext port. A valid HTTPS request produced a verified signed return result; a duplicate kept the receiver's completion count at one; modified content was rejected; a signed unsupported request waited with no result. No live domain, cloud service, or production hosting was involved. This is more than a two-process loopback test, but is not a test on independently administered physical hosts.
