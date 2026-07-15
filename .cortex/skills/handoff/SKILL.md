# Skill: handoff
## Description
Produce a task envelope + contract-conformant brief for another agent.
Invoke as $handoff <agent> <task>.
## Behavior
1. Build the envelope (docs/A2A-PROTOCOL.md): contract, token_budget,
   acceptance criteria, pointers to exactly the files/objects needed.
2. Include relevant Failed approaches from memory so the receiver does not
   retry dead ends.
3. Write to .cortex/state/messages/<agent>/inbox/. Payload carries pointers,
   never bulk content.
