# Spec template

For a feature whose behaviour is not yet written down. Save as `docs/specs/NNNN-title.md` (or where the project keeps specs), get it approved, then plan. Skip for bug fixes and changes an issue already specifies. An existing spec format wins.

```markdown
# <feature>

Status: draft | approved
Issue: <link>

## Problem
<who is blocked, and by what; 2-3 sentences>

## Out of scope
- <what this change does not do>

## Behaviour
- AC1: given <state>, when <action>, then <observable result>
- AC2 (error): given <invalid input or missing permission>, then <status and message>
- AC3 (empty / loading / concurrent): ...

## Data and contract
<new or changed fields, endpoints, events; link the OpenAPI file, don't copy it>

## Constraints
<auth, tenant, performance, compatibility, migration>

## Open questions
- <question> (owner)
```

Rules:
- Each acceptance criterion is testable and gets at least one test; name the AC in the test or the PR.
- Say what, not how: design goes in the plan, lasting decisions in an ADR.
- Unknowns go under Open questions. Never fill them with guesses.
- Behaviour changes during implementation: update the spec and tell the user.
