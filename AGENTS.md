# skills

- Run `mise run gate` before every push (`hk.pkl` enforces this on `pre-push`).
- Keep this single root `AGENTS.md`; never add `CLAUDE.md`, `GEMINI.md`, `.cursorrules`, `.windsurfrules`, or `.clinerules`.
- Standards baseline: `thedavidweng/home` (`docs/standards.md`).
- Skill layout and authoring rules live in [CONTRIBUTING.md](CONTRIBUTING.md): each skill lives at `<category>/<skill-name>/SKILL.md`, registered in `README.md`, `README.zh-CN.md`, `.claude-plugin/plugin.json`, and the category `README.md` if present.
- Never commit personal paths, usernames, or credentials.
- Skills (reference only; install project-level via `npx skills add <pkg> -a codex`): `mattpocock/skills` (engineering/review), `emilkowalski/skills` (design/UI/motion), `thedavidweng/skills` (maintenance).
