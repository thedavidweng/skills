# Contributing

## Add a skill

Run `mise run validate-plugin` after editing a skill. The [validator](scripts/validate_skill_index.py) defines the required file format, support-file pointers, UI metadata and catalog parity.

Write the description in third person with a concrete trigger: say what the skill does and when to use it. `SKILL.md` is for the agent: name the failure and the action, not what the upstream docs or a competent agent already say.

Add support files only when the agent cannot act from `SKILL.md` alone. Say when to read or run each one.

## Constraints

- No personal paths, usernames, or credentials
- Every command in the skill is one you ran
- Index edits belong with the skill they describe
