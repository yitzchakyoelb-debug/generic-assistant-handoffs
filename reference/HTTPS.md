# Private HTTPS with Caddy

The normal quickstart remains local HTTP or offline signed files. This optional test proves encrypted transport plus application-level signatures across two isolated environments, without a cloud account, real domain, globally trusted test CA or public port. Install prerequisites before entering the isolated network.

## What to grant before starting

- The operator needs permission to run a throwaway Linux user, network and mount namespace with a private virtual link (`veth`), and to create and delete files in a new temporary directory. This runs as a regular host user on Linux systems that allow unprivileged user namespaces. It does not need `sudo`, system trust changes, a publicly bound listener, access to someone else's account, or a provider token. Do not broaden host privileges if namespace creation is prohibited; use the ordinary local test on that host instead.
- Each endpoint owner authorizes its same local bundle once after verifying the other public-key fingerprint. The test harness approves both fixture bundles only for its own generated keys and fictional tasks. An actual operator must make that choice for each endpoint it controls; HTTPS does not grant approval.
- The receiver runs Caddy with an explicit certificate and key, a specific private bind address and only the `/handoff` POST route. Its application binds to loopback. The proxy reaches it inside that environment; other processes in the same environment may also reach the backend. The sender trusts the matching CA for these requests only; never turn off certificate or hostname validation. See [the full permissions](PERMISSIONS.md).

## Reproduce the isolated test

Prerequisites: Linux with network and mount namespaces and `veth`, util-linux `unshare`, `mount`, Python 3.10+, OpenSSL 3.x, and Caddy installed from your system package manager or [official instructions](https://caddyserver.com/docs/install). Tested with Caddy 2.11.9 and the optional `pyroute2` version in the requirement file. If your distribution disables unprivileged namespaces or `veth`, the command stops; the base files/loopback suite remains available.

From this directory, supply your installed Caddy executable. Install the pinned test dependency into a new disposable environment, not system Python. The namespace has no Internet route; fetch dependencies first. This is a test-only dependency; the normal reference itself still has no Python packages to install.

```sh
umask 077
VENV=$(mktemp -d)
python3 -m venv "$VENV"
"$VENV/bin/python" -m pip install -r transport/requirements-test.txt
CADDY=$(command -v caddy)
unshare --user --map-root-user --net --mount --propagation private \
  "$VENV/bin/python" -B transport/tls_test.py --caddy "$CADDY"
```

Expected JSON: `result` is `passed`, the two network namespace IDs and mount namespace IDs differ, `wrong_ca_rejected` is true, the result is `reviewed`, and `completed_result_count` is one. The Linux namespace maps its internal root to the regular caller and does not give host-root access. Within the test, the stores are distinct and each opposite private directory is masked. This validates separation in the tested process environments, not protection from an administrator with control of the host.

The test creates and deletes throwaway Ed25519 endpoint keys and a separate temporary TLS CA and certificate, never printing or packaging private keys. It uses only [RFC 5737 documentation addresses](https://www.rfc-editor.org/rfc/rfc5737) inside the virtual link, with no default IPv4 route. It tests that the wrong CA is rejected, that plaintext ports are unreachable between endpoints, and that the encrypted signed response, tamper rejection, duplicate avoidance and owner exception work. It shuts down the application and proxy on exit. The normal local suite is `python3 -B -m unittest -v`.

## Before deployment on separate hosts

These are prerequisites, not steps this repository runs automatically:

1. Place each peer under a different restricted service identity or host. Each peer alone holds its signing private key and writable, durable ledger. Exchange only public keys and authenticate fingerprints independently. Keep the two signing keys separate from TLS keys. Keep clocks synchronized, document grant expiry and rotation, and test revocation in both directions.
2. Choose a private network path or an explicitly authorized public TLS endpoint with a verified hostname. Set up DNS and a current certificate chain and renewal plan at that host, or use a controlled private CA with a deliberate trust distribution path. Use the [Caddy TLS](https://caddyserver.com/docs/caddyfile/directives/tls) and [reverse proxy](https://caddyserver.com/docs/caddyfile/directives/reverse_proxy) documentation as appropriate to your distribution. `transport/Caddyfile` expects `HANDOFF_TLS_SITE` (hostname or IP plus port), `HANDOFF_TLS_BIND` (the authorized interface address), `HANDOFF_TLS_CERT`, `HANDOFF_TLS_KEY` and `HANDOFF_LOCAL_PORT`. It uses only explicit certificate files, does not request ACME certificates, and binds neither a public HTTP redirect nor an admin API. Start the reference backend on loopback before applying the proxy config. Run Caddy validation before enabling the listener. Configure and authorize any external TLS provider separately.
   For an already authorized **private** test host, configure the receiver like this. Replace every sample destination and certificate path; do not bind a broader interface to make an unplanned connection work. Run the commands as the receiver's restricted operator, and start the backend in a separate terminal.

   ```sh
   python3 peer.py serve --state /path/to/receiver-state --port 8765
   ```

   ```sh
   export HANDOFF_TLS_SITE=relay.example.invalid:8443
   export HANDOFF_TLS_BIND=192.0.2.2
   export HANDOFF_TLS_CERT=/path/to/server-chain.pem
   export HANDOFF_TLS_KEY=/path/to/server-tls.key
   export HANDOFF_LOCAL_PORT=8765
   caddy validate --config transport/Caddyfile --adapter caddyfile
   caddy run --config transport/Caddyfile --adapter caddyfile
   ```

   With the real endpoint name matching the certificate, Desk A may use `peer.py post --url https://relay.example.invalid:8443/handoff ...` (replace the fictional destination). A private CA requires `--ca-file` pointing at the CA certificate the operator independently trusts. The TLS certificate trust does not replace the separately pinned application keys.

3. Restrict ingress to the agreed peers using network controls. Keep the backend private; proxy only the intended method and path and set request, rate and connection limits for your load. The sample bounds body size and some timeouts, and does not supply production rate limiting, authentication for administrative endpoints, monitoring or high availability. Recheck that direct HTTP is unreachable.
4. Use a normally trusted chain or pass `--ca-file PATH` to `peer.py post` for a private CA trusted only for that invocation. The server certificate must match the hostname or IP in the URL. Never use a verification bypass. Start with fictional data. Verify success, invalid cert rejection, tamper/replay, revocation, and receiver-side result counts before allowing any production traffic. Do not assume a network failure means the peer did no work; retry the same task ID and content after checking the ledger.
5. Run this reference only for the harmless fixed workflow until a separate review covers any real actions, transport privacy, sender identity, provider permissions, rollback, and data retention. HTTPS protects the sender-to-proxy leg. The same host's loopback leg is HTTP; the signed payload retains integrity between peers, but the proxy and endpoint can read it. If your design requires confidentiality from its proxy, you need a different transport or payload encryption.

The test does not validate a public domain, Internet routing, certificate renewal, multi-host service operation, remote provider setup or actual assistant onboarding. The two-peer example provides a process and permissions contract. Installing a native connector or granting a real provider authority remains a separate task requiring the actual connector's capabilities and the account owner's consent.
