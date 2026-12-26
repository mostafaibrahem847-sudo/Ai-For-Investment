# Agent formats and packaging

Status: format research notes; Python suite passes (2026-12-26: 436 passed). The
OpenCode plugin install/load path was tested with OpenCode 2.6.7 on 2026-12-25
(six skills listed then), and the global plugin update was verified on 2026-12-26
with all seven skills listed. Claude Code, Codex, and Pi installations and format
validators were not run for this revision. This page records the official
documentation the manifests and entry points were written from. Verify current
docs before publishing.

## Shared format: Agent Skills

Every skill is a directory `skills/<id>/SKILL.md` with YAML frontmatter and Markdown
body. Per the Agent Skills specification:

- `name` is at most 64 characters, lowercase letters, numbers, and hyphens only,
  and does not start or end with a hyphen.
- `description` is non-empty and at most 1024 characters and says what the skill
  does and when to use it.
- The body holds instructions and paths relative to the skill directory. Supporting
  files live beside `SKILL.md` (our generated `scripts/`, `references/`, `assets/`,
  plus `knowledge/` on concept-explaining and report-term skills).

Our seven skill ids (`ai-for-investment`, `market-overview`, `nbe-products`,
`sharia-membership`, `technical-analysis`, `explain-term`, `learn-business`)
follow those rules.

Source: <https://agentskills.io/specification>.

## Portable package: Agent Plugins (Codex and compatible clients)

Agent Plugins defines a directory with a required `plugin.json` at the root and
optional components in fixed locations: `skills/`, `mcp.json`, `hooks.json`. This
repository uses the root `plugin.json` (spec 1.1.0) and the fixed `skills/`
directory. No MCP server or hooks are included in v1.

Codex documentation describes the same root `plugin.json` + `skills/` layout for
portable Agent Plugins packages, with `.codex-plugin/plugin.json` kept as a
compatibility fallback. We do not ship a `.codex-plugin` folder; Codex can read the
portable root `plugin.json`. A local marketplace entry and an install test are not
included in v1.

Sources:

- <https://agent-plugins.org/> and the manifest schema referenced by `plugin.json`:
  <https://agent-plugins.org/schemas/1.1.0/plugin.schema.json>
- <https://developers.openai.com/plugins/build/plugins>
- <https://developers.openai.com/plugins/build/skills>

## OpenCode

Research docs: <https://opencode.ai/docs/build/plugins/> and
<https://opencode.ai/docs/skills/>.

OpenCode v2 plugins export a server part created with `Plugin.define({ id, async
setup(ctx) { ... } })` from `@opencode/plugin`. Skills are registered through a
transform editor:

```ts
import { Plugin, Skill } from "@opencode/plugin"

export default Plugin.define({
  id: "ai-for-investment",
  async setup(ctx) {
    await ctx.skill.transform((editor) => {
      editor.add({
        id: Skill.ID.make(skill.id),
        name: Skill.Name.make(skill.name),
        description: skill.description,
        path: Skill.Info.fields.path.make(skill.path),
        content: skill.content,
      })
    })
  },
})
```

`adapters/opencode/index.ts` implements that shape. It reads each
`skills/<id>/SKILL.md` frontmatter and file content and skips an id already
present in the editor. The adapter's own `package.json` uses `"type": "module"`,
`"exports": { ".": "./index.ts" }`, and a dependency on `@opencode/plugin: latest`;
the root `package.json` exports the same entry point (`"exports": { ".":
"./adapters/opencode/index.ts" }`) and includes both `adapters` and `skills` in
`files`.

Tested install (OpenCode 2.6.7, 2026-12-25, isolated config):

```powershell
opencode plugin add "github:mostafaibrahem847-sudo/Ai-For-Investment#main"
```

The root package installs with `adapters/opencode/index.ts` and `skills/`; the
adapter's `new URL("../../skills", import.meta.url)` resolves to the installed
package's `skills/` folder and also works from a repository checkout. The plugin
reported `active` and `/api/skill` listed all six skill ids shipped at that time.
Installing the `adapters/opencode` subdirectory directly (`::path:adapters/opencode`) failed with
`ENOENT ... skills` because npm packs only that subdirectory's files; that was why
the root package export was added. Tested alternatives: a project-local package
copy under `.opencode/plugins/ai-for-investment/` (auto-discovered, all six skills
listed then) or, in a checkout's `opencode.json(c)`, `"plugins": ["./adapters/opencode"]`.

## Claude Code

Research docs:

- <https://code.claude.com/docs/en/plugins/create>
- <https://code.claude.com/docs/en/plugins/components>
- <https://code.claude.com/docs/en/plugins/install>
- <https://code.claude.com/docs/en/plugins/cli-reference>
- <https://code.claude.com/docs/en/agent-sdk/skills>

Claude Code plugins carry `.claude-plugin/plugin.json` at the plugin root with
component directories (`skills/` here). The root `.claude-plugin/plugin.json` names
`ai-for-investment`, version `0.2.0`, MIT license, and the author. Expected local
use (not tested):

```powershell
claude --plugin-dir .
claude plugin validate .
```

The root `CLAUDE.md` is contributor-facing repository memory; Claude Code may load
it in a session started at the repository root and print the documented warning
when validating the plugin. That warning is expected; skill instructions live in
`skills/<id>/SKILL.md`. No marketplace entry is included in v1.

## Pi

Research docs:

- <https://docs.earendil.com/pi/latest/skills>
- <https://docs.earendil.com/pi/latest/packages>
- <https://docs.earendil.com/pi/latest/configuration>

Pi discovers skills as directories containing `SKILL.md` recursively under
user/project skill directories and supports Agent Skills locations such as
`~/.agents/skills/` and `.agents/skills/`. Pi packages declare skills in
`package.json`: our root manifest has keyword `"pi-package"` and
`"pi": { "skills": ["./skills"] }`, plus `files` covering `skills`, `core`, `docs`,
`adapters`, `README.md`, and `LICENSE`.

Expected local use (not tested):

```powershell
pi install .
# or from git
pi install git:github.com/mostafaibrahem847-sudo/Ai-For-Investment
```

## Verification notes

- OpenCode install/load was tested on 2026-12-25 with OpenCode 2.6.7: remote
  package install via `opencode plugin add` and project-local `.opencode/plugins/`
  discovery both reported the plugin `active` and listed all six skills shipped
  then. The global OpenCode plugin was updated on 2026-12-26 and listed all seven
  skills, including `learn-business`.
- No plugin install or load test was run for Claude Code, Codex, or Pi.
- Python script behaviour is covered by pytest (436 passed on 2026-12-26), but
  TypeScript type-checking of the adapter was not run because no Node
  dependencies were installed.
- `claude plugin validate .` and the expected root `CLAUDE.md` warning were not
  executed.
- OpenCode live model behaviour (asking the skill questions) was not tested here.
