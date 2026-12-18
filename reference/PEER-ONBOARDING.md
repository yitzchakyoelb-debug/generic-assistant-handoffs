# Copy-ready setup for the other peer

> We are setting up only the fictional sorting reference in this repository. Use your own private state directory and generate your own Ed25519 key as Desk B. Share only `public.pem`; verify Desk A's public fingerprint directly with its owner through an independent authenticated channel before activation. Show me the complete reciprocal bundle and let me approve it once for my endpoint. It allows Desk A to request a sort of up to 12 fictional words on `fictional-demo`, and Desk B to execute once and return a signed result for that exact request. Desk A verifies without executing. This approval expires in 24 hours; either owner can revoke their local endpoint. Signed messages live for two minutes. Reject tamper, wrong audience and expiry. Pause unknown operations for the owner and do not repeat a duplicate. Do not create accounts, share private data, send actual notices, touch external records, spend or publish. No provider or account access is granted. If an actual provider needs sign-in or a capability is unavailable, report the exact gap rather than approving for me or changing settings. After setup, no per-task approval is needed for this routine fixture.

## Operator commands for Desk B

Run from your copy of the repository. Use a new private state path. The placeholder file path points to your authenticated copy of Desk A's public key, not a private key. Give the independently confirmed fingerprint, rather than one claimed in the files you received.

```sh
umask 077
WORK=$(mktemp -d)
B="$WORK/desk-b"
python3 peer.py keygen --state "$B" --role desk-b
FPA='paste-the-fingerprint-confirmed-with-desk-a'
DESK_A_PUBLIC='/path/to/verified-copy-of-desk-a-public.pem'
python3 peer.py activate --state "$B" --peer-public "$DESK_A_PUBLIC" \
  --expected-peer-sha256 "$FPA"
```

The owner reviews both directions then types `yes` once. After the approval, `serve --port 8765` starts the loopback receiver as described in the [quickstart](README.md), use the [isolated private HTTPS setup](HTTPS.md), or use the file route below. Desk B does not need Desk A's state directory. Desk A separately follows the same setup in the other role.

## File exchange without HTTP

These commands assume each owner activated their endpoint, `A` and `B` refer to their respective local state directories, your shell is in the repo, and you chose fresh file paths in a private exchange directory. In a two-host setup, transfer only the named file and use the path on that host. Complete the demonstration before the 120-second message expiry.

```sh
# Desk A: write a signed request to an unused fixture file.
python3 peer.py make --state "$A" --id paper-crane-file --out request.json \
  --words cloud stone bolt
# Desk B: receive request.json and emit a signed result to a new file.
python3 peer.py receive --state "$B" --envelope request.json --review-out result.json
# Desk A: receive the returned result.json and verify it.
python3 peer.py receive --state "$A" --envelope result.json
```

The initial rights decision is one approval per independent owner. Commands that create keys, activate that approval, choose transport and start or stop a local listener are distinct setup operations. A clone, a copied instruction, or an alert does not grant access to another service. This package does not assume any existing assistant can run a process, install a connector, or receive an inbound request.
