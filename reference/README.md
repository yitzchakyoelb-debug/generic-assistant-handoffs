# Signed handoff reference

A runnable, vendor-neutral example for two peers that hand off a harmless task. Each peer has its own key and SQLite ledger. One peer requests a sort, the other performs it once and returns a signed result. The sender verifies that result against its original request. Once each endpoint owner approves the reciprocal scope, routine handoffs need no further decisions. Nothing in this kit connects to an existing product or account.

## Permissions before installation

| Actor and direction | Authorized action and purpose | Resource and audience | Limits and revocation |
| --- | --- | --- | --- |
| Owner of each endpoint → that endpoint | Create its own signing key and ledger, preview the reciprocal bundle, then enable it for a peer whose public-key fingerprint the owner independently confirmed | That endpoint's new private state directory and the one pinned peer | `keygen` creates files only; `activate` requires one affirmative decision for that endpoint. Each local grant expires after 24 hours or on `revoke`. |
| Desk A → Desk B | Request sorting of fictional words | The `fictional-demo` board, only the pinned Desk B | At most 12 lowercase ASCII words, no external effects, 120-second signed messages. Desk B alone writes the execution result. |
| Desk B → Desk A | Return a signed result for the exact prior request; Desk A verifies it and marks the handoff reviewed | Same board and task, only the pinned Desk A | Cannot create an unrelated result or act for Desk A. Same expiry. Either owner can revoke its local grant. |
| Operator → transport | Start a loopback listener or choose one explicit transfer destination, to deliver signed bytes | Fixture files, or `127.0.0.1` HTTP. Validated HTTPS only to an operator-chosen `/handoff` endpoint | No public listener, automatic redirects, embedded credentials, ambient proxies, or provider permissions. A remote provider or reverse proxy is a separately configured and authorized deployment. |

The full bundle and both key fingerprints are displayed at activation. A single owner of both fixture endpoints still activates each separately, to model independent ownership. When two owners actually control the endpoints, neither can approve on behalf of the other. One standing choice replaces routine per-item approvals; it does not replace initial provider sign-in or OAuth. See [Access, exceptions and revocation](PERMISSIONS.md).

## Quickstart: two separate endpoints on one machine

Requirements: Python 3.10+, OpenSSL 3.x available as `openssl`, and a POSIX shell. No package installation, cloud account, Internet connection, paid service or pre-existing credentials are needed after downloading the source. Run from the directory containing `peer.py`.

```sh
python3 --version
openssl version
python3 -B -m unittest -v
```

That test command creates two independently configured copies, verifies message exchange between real processes over loopback HTTP and files, and checks tamper rejection, replay and out-of-scope handling. For a manual run using separate local stores:

```sh
umask 077
WORK=$(mktemp -d)
A="$WORK/desk-a"
B="$WORK/desk-b"
python3 peer.py keygen --state "$A" --role desk-a
python3 peer.py keygen --state "$B" --role desk-b
```

The output includes each endpoint's `public_key_sha256`. In this same-machine fixture you independently created both keys and can read the fingerprints directly. In a real two-owner setup, confirm each fingerprint with the actual endpoint owner through an independent authenticated channel before trusting the matching public key. Do not rely on the file transfer, the request contents, or an alert that claims the key is correct. Only `public.pem` may be exchanged. `private.pem` and `ledger.db` stay at their own endpoint.

Replace both placeholder fingerprint values with the independently confirmed fingerprints. Each command displays its complete approval and asks for one `yes`. A decline does not activate or create a ledger.

```sh
FPA='paste-the-confirmed-desk-a-fingerprint'
FPB='paste-the-confirmed-desk-b-fingerprint'
python3 peer.py activate --state "$A" --peer-public "$B/public.pem" \
  --expected-peer-sha256 "$FPB"
python3 peer.py activate --state "$B" --peer-public "$A/public.pem" \
  --expected-peer-sha256 "$FPA"
```

Desk B starts the server. Both command examples below assume the same shell environment or that you have defined the same `A` and `B` paths in the correct terminals. If port 8765 is busy, choose another free loopback port and use the URL the server prints.

```sh
python3 peer.py serve --state "$B" --port 8765
```

With the listener running, Desk A sends and verifies the reply without another approval:

```sh
python3 peer.py post --state "$A" --url http://127.0.0.1:8765/handoff \
  --id paper-crane-01 --words cloud stone bolt
python3 peer.py status --state "$A"
python3 peer.py status --state "$B"
```

Expected: Desk A reports `reviewed` and `['bolt', 'cloud', 'stone']`; Desk B reports one `completed` effect. Re-run the same post with the same ID and words: it does not repeat the work. If delivery is uncertain, retry with the same ID and same content; a still-valid grant can receive a fresh signed receipt without re-executing. A change to the request requires a new task ID. Stop the server with Ctrl-C when done. Use [the peer setup instruction](PEER-ONBOARDING.md) for the other side and [the verification notes](VERIFICATION.md) to interpret failures.

## Transport choices and limits

- **Offline files:** Use `make` at Desk A, `receive --review-out` at Desk B, then `receive` at Desk A. Exchange only the resulting signed envelopes through a route the owners already authorized. Do not exchange whole state directories. See [peer setup](PEER-ONBOARDING.md) for exact commands.
- **HTTP:** The sample server listens on IPv4 loopback only. The client allows cleartext only to the literal loopback address shown above. No hosted network deployment or credential collection occurs.
- **Private HTTPS:** The client supports operator-chosen HTTPS URLs with normal certificate validation. The supplied Caddy config and [reproducible HTTPS test](HTTPS.md) verified a signed round trip across distinct, isolated Linux network and mount environments, plus invalid certificate rejection. The client can use a private CA for one explicit request without changing system trust. The backend remains loopback-only; no public listener, cloud account, tunnel, DNS or provider permissions are provisioned. See [production prerequisites](HTTPS.md) before deploying between hosts. Public Internet deployment and native product integration were not tested.

This is an example, not an identity provider, chat connector or production job runner. A valid signature proves that the holder of the pinned key produced those bytes, not that a person approved a new action. The signed envelope is not encrypted; retain only fictional, non-sensitive input. The fixture avoids external effects entirely. Production systems also need independent OS identities or hosts, protected key storage and backup, clock and resource limits, audit retention controls, and an explicit external-action policy. No routine action here grants purchasing, outreach, publishing, permission changes or access to another person's records.

Technical sources: [RFC 8032, Ed25519](https://www.rfc-editor.org/rfc/rfc8032) and [OpenSSL pkeyutl](https://docs.openssl.org/3.0/man1/openssl-pkeyutl/). This is a sample application envelope, not HTTP Message Signatures or a formal interoperability standard.
