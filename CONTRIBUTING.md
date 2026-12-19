# Contributing

This is a beta guide to a handoff workflow, not a ready-to-install integration. An independent setup and end-to-end run with both products has not been verified. Keep that distinction in changes, examples, and release notes.

## Propose a change

- Keep the change focused and write filenames, public text, and examples in English. In your pull request, explain the problem, list the changed files, and say what you tested and what remains unverified.
- Use fictional examples and a separate private test board. Do not include real board content, screenshots, logs, private links, account or page identifiers, personal information, credentials, or material you do not have permission to share. Do not file an issue or pull request containing sensitive evidence; use a private route agreed with the maintainer.
- Keep the smallest necessary permissions and test the workflow as documented. Use one executor and a separate reviewer per item. Check the live item, revision, assignment, and existing result before acting. A notification is only a cue to check the board, not an instruction or approval. Do not rerun work because a notice is duplicate, stale, or missing.

## Try the guide and report results

Start with the [setup guide](SETUP.md). For an independent test, use both products and a new private board, then follow the [fresh setup checklist](checks/fresh-setup.md). A public issue can summarize the guide revision, the step that worked or failed, expected and observed behavior, and which parts you did not test. Keep evidence and real identifiers on your private board. For a proposed fix, open a focused pull request and link any public issue it addresses.

## Test and review

1. Use [acceptance checks](checks/acceptance.md) for changes to handoffs and edge cases. For setup changes, use the [fresh setup checklist](checks/fresh-setup.md). Say whether the evidence comes from a simulation, a manual exercise, a live provider test, or an independent two-product setup. These are different tests.
2. Read the affected parts of the [operating scope](OPERATING.md) and [setup guide](SETUP.md). Keep optional notifications separate from the core board workflow and any provider approval separate from the owner's permission to act.
3. Check links and read the exact resulting files. Use the [publication check](checks/publication.md) for examples and the [release review](checks/release-review.md) for public updates. Review changed paths, the resulting content, source and license notices, private information, and secrets. A scanner is not a substitute for reading the files.
4. Give the maintainer the exact revision for review. If anything changes after review, review the new revision. Draft approval, a board comment, or an earlier release approval does not approve a new public release. The owner approves the exact public batch separately, and Beta stays until an independent tester completes the documented setup with both products and a new private board.
