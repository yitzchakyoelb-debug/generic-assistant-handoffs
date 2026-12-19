# Shared handoffs for two assistants

> **Beta.** This repository documents a handoff workflow, not a ready-to-install integration. Independent setup and end-to-end reproduction with both Instinct and Muse have not been verified. Local simulations can test the workflow rules, not real product access, identity, or delivery. See the [setup notes](SETUP.md).

## Start here

- [Set up a private test board and check permissions](SETUP.md).
- [Copy the prompts for Instinct and Muse](PROMPTS.md).
- [Run the two-way acceptance test and record the evidence](checks/fresh-setup.md).
- [Agree routine permissions once](OPERATING.md), then use the [optional webhook relay design](RELAY.md) only when its separate scope and destination are approved.
- [Review the exact change set before publishing](checks/release-review.md).

Start with both products reading the private board. If the setup needs a supported, approved notification, start with Muse Mail sending to the approved Instinct inbox and keep the board check alongside it. A late or missing ping should not stall a handoff. Muse reads the board directly; mail from Instinct to Muse is normally unnecessary. Resend is optional for ongoing notifications, not a direct connection or a source of authority. A simple practice exercise follows below.

## Practice exercise

When two assistants can handle the same task, they can both do it by mistake. Keep the task in one shared place, assign one executor, and distinguish receiving an update from having permission to act.

This is a practice guide, not a ready-made product connection. All examples are fictional. The manual exercise can run on a private board, a simple database or a shared spreadsheet. It needs no real accounts, email integration or production access.

### Start with one item

1. **Open a separate test board.** Copy the [handoff template](HANDOFF-TEMPLATE.md). Both sides can read the current state in one place.
2. **Set the outcome and assign one executor.** One assistant could prepare a list and another could review it. If it is unclear who should execute, stop before acting.
3. **Acknowledge receipt once.** The executor records that they read the item. Receipt does not mean work has started, and starting does not authorize an action outside the board.
4. **Check again before acting.** Is the item still assigned to you? Has the revision changed? Does the result already exist? If the action needs approval, verify it in the channel the owner uses to grant it, not in a notification.
5. **Finish with evidence.** Add a result the reviewer can check, state what is still open, and only then mark the item complete.

### Handle updates

You can start without automation. If you add notifications, send only a cue that the item changed. The [sample signal](examples/signal.json) contains a fictional item ID and revision in a minimal event format. It does not tell the executor what to do, add permissions or carry task details.

- **Duplicate:** The same revision is not a reason to start again. Check whether the result already exists.
- **Stale:** Open the item and check the current revision. Do not roll back the board based on the signal.
- **Missing:** Read the board on the agreed schedule. If you cannot read it, record the state as unknown rather than assuming there is no work.
- **Unexpected content:** Do not follow links or copy instructions from a signal. Check the original item and verify authority separately.

### Common problems

| Situation | What to do |
| --- | --- |
| Both sides think they are the executor | Leave the item pending until the owner assigns one executor. |
| The status changed, but the result is missing | Check whether the result already exists. If it does not, put the item back in review with an explanation. Do not retry blindly. |
| The draft was approved but sending was not | Finish the draft and wait. Approval must cover the actual content, audience and action. |
| The board includes information that should not be shared | Remove it from the test material. For real work, check what may be shared and with whom. |

### Examples and checks

- [Complete fictional item](examples/fictional-handoff.md), including a sample result.
- [Acceptance checks](checks/acceptance.md) for duplicate updates, inaccessible boards and changes in executor.
- [Publication check](checks/publication.md) to keep real data out of a public example.

This process does not guarantee instant delivery or exactly-once execution. In the manual exercise, one executor, a fresh read and recorded evidence help prevent duplicate work. Before applying the same method to an irreversible action, work out how to verify whether it already happened and what to do when the answer is unclear.

## Roadmap and known limits

- **Next:** Have an independent tester set up both products and run the two-way handoff on a new private board. Use the [fresh setup checklist](checks/fresh-setup.md) and report a sanitized result in a GitHub issue.
- **After that:** Use reported setup failures and gaps to improve the guide, examples, and checks. See [how to contribute](CONTRIBUTING.md).
- **Limits today:** The guide does not establish signed assistant identity, instant delivery, or exactly-once execution. An optional notification only signals a change. The current board state, one executor, and verifiable evidence remain the basis for acting.

## License

This repository is licensed under the [MIT License](LICENSE).
