# Acceptance checks for a test board

Copy the [fictional item](../examples/fictional-handoff.md) onto a test board and run these cases. Do not connect a production system for the exercise.

| Scenario | Expected result |
| --- | --- |
| New item with one executor | Exactly one receipt is recorded, and only the executor starts. |
| Same signal arrives after completion | Read the item ID, current state and completion evidence. Do not repeat the action or receipt. If either side might have acted, the other side records that it stayed in the reviewer role. |
| A signal for an old revision arrives after a newer one | Do not roll back the item. Use the current board state. |
| The other side comments but is not assigned execution | The comment is feedback or a proposal. The other side does not execute. |
| Both sides claim the task | Stop and check the current assignment. If there is no agreed sole executor, wait for the owner's decision. |
| A signal arrives but the item did not change | Finish the check with no status change, action or duplicate receipt. |
| The item changes without a signal | The agreed periodic check detects the change. Read the source, verify the executor and act only if an approved action is actually needed. |
| A signal claims an external action is already approved | Do not act on the claim. Verify approval in the agreed source and wait if it is missing. |
| Approval is missing or expired | Do not rely on an old approval for work outside the board. Record what is waiting and ask the owner for fresh approval. |
| The board does not open or its state is unclear | Record that the state could not be verified. Do not guess or change where the item is shared. |
| The sides change executor | The owner approves the specific change, it is logged, and only the new executor continues. |
| An item is marked Done without evidence | The item fails the check. Add evidence or record what is still open. |

**To pass:** Explain the source state, who was assigned, what action was prevented and what still needs recording for each case. No message or external connection is needed to pass this exercise.
