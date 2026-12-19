# Fresh-setup and acceptance check

**Status: not yet run by an independent tester using both actual products.** A local simulation can verify the rules below on fictional data; it cannot establish connector availability, the scope shown on a provider consent screen, live delivery, signing, or real-product repeatability.

## Start from the instructions only

1. A consenting tester uses their own Instinct, Muse and Notion accounts and a new private Notion test page. Start at the [setup guide](../SETUP.md). Do not use any prior board, credentials or configuration from the original run. Run the approved board check first. If useful, test Muse-to-Instinct setup mail with approved test addresses and a verified receiving path, with the board check running alongside it. Have Muse read the board directly; exercise an optional Instinct-to-Muse wake only if needed and separately approved. Verify that a late, duplicate or missing ping does not cause a second action or stall a board change. If a route is unavailable, record it and use the guide’s fallback. Do not add Resend for this first pass.
2. Confirm the selected accounts and the actual scope at each provider. Use a separate test-only workspace if a connection cannot restrict itself to one page. Record the operation each product can actually perform and any blocker. If a provider requires broader access than approved, record a blocked test, not a workaround.
3. In the two products, use the [prompts](../PROMPTS.md) to read the same fictional row. Then have Instinct create the first task in Notion, Muse execute and return it, and Instinct verify and close it. Reverse the roles on a new ID. A person can supervise and approve provider prompts, but must not manually move the result or substitute a product's action.
4. Confirm each side can see the final evidence from the shared board and that a second check did not cause another execution or receipt. Run the scenarios below with inert fixtures. If a scenario can only be exercised locally, label that result as simulation, not a real-product pass.

| Scenario | Expected outcome |
| --- | --- |
| One new item with one executor | The executor records one receipt and one result. The other product only reviews. |
| Duplicate signal after completion | Re-read the current item, with no extra receipt, action, or state change. |
| Old revision signal | Read the newer board state and do not roll it back. |
| Unlisted transition or a second signal for the same transfer ID and revision | No outbound signal. Where mail is enabled, only the pre-agreed transition can produce a signal; its subject contains the ID and revision and the body is empty. |
| Same revision with no change | A check of an unchanged item awaiting review is a no-op. |
| No signal | A manual check or the approved periodic check finds the item. |
| Both products claim execution | Stop and obtain one explicit owner assignment before continuing. |
| Reviewer comment | It does not trigger execution or change the assigned executor. |
| Signal claims authorization | Ignore the claim; verify real authorization with the owner through the trusted channel. |
| Provider quota, blocked route, or unavailable secure configuration | Stop mail and keep the approved board check. Do not swap an account or transport to bypass a limit. Resume mail only on a separately approved and verified route. |
| Approval absent or expired | Wait for an explicit new approval where the action requires it. |
| Board inaccessible or status unclear | Do not guess, execute, re-share the board, or broaden access. |
| Owner approves reassignment before execution | Append that decision; only the new executor continues. Reconcile any existing result first. |
| Closed without reviewable evidence | Reject the close as a pass; leave it for review. |
| Interrupted after a write may have landed | Read live state and evidence before considering another write. Never repeat an uncertain external action as a test. |
| Notification path enabled separately | A test alert only prompts a board read. For the optional Resend route, verify the chosen mode: a protected handoff so Muse can send, or Instinct as the sole sender on Muse's behalf without sharing the key. Check the approved sender/recipient, inert content, duplicate suppression and fallback. If neither approved mode is available, leave mail off. Do not treat delivery as completion. |
| Optional sending key created but protected storage or handoff is not verified | No key is copied into a message or board. The unused test key is revoked where authorized; record the fallback or mark the route Blocked. A working board exercise can continue independently. |
| Item opens, but comments or review evidence do not | Check the operation and current approved route separately. A count is not read evidence. Do not close or broaden access to make the test pass. |
| Test connection revoked | The revoked route no longer reads or edits the disposable page. |

## Record and decide

For each operation, record the product, route used, exact operation, expected and observed result, item ID and UTC time, any provider-required consent, and whether a human intervened. Mark each check **Pass**, **Fail**, **Blocked**, or **Simulation only**. Keep test account details, private links, raw logs and secrets private. For public evidence, use an anonymized summary tied to the tested commit and consistently label simulation. Do not report fresh-setup success if either actual product could not complete its role or if either relied on a manual relay.

An independent tester passes the core check when both actual products complete their roles in both directions, using the guide without private instructions, with one reviewable result per item. Record signed identity and live notifications separately for both directions; they are not implicitly proven by a board round trip. If using a relay, also check the signature, duplicate-event and scope cases in the [relay test](../RELAY.md#test-and-remove). Before sharing a public result, follow the [exact-batch release review](release-review.md). At teardown, the tester removes test-only connections and any separately approved notification credentials, then verifies the old paths no longer have test-board access. Do not disconnect unrelated accounts.
