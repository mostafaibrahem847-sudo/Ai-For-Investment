# Agent formats and packaging

Status: manifest contract checks and harness install checks recorded
2026-12-29 before the global country update. Before that update the Python suite
passed (441 passed), `python scripts/sync_core.py --check` was clean, and
`npm pack --dry-run` included all shipped manifests. The global country question,
browser research path, and manifest description changes were added after that
verification and were not re-tested per task instruction.
Install/list paths were tested for OpenCode 2.6.7 (2026-12-25/26), Codex CLI
0.164.0, Qwen Code 0.15.11, and Pi 1.12.0 (2026-12-29). Claude Code, Gemini CLI,
Grok Build/Cursor, Factory Droid, GitHub Copilot CLI, and OpenClaw were checked
against their official documentation only: their CLIs were not installed here.
No live model run was made for any harness. This page records the official
documentation behind each manifest and the exact checks performed.

## Shared format: Agent Skills

Every skill is a directory `skills/<id>/SKILL.md` with YAML frontmatter and a
Markdown body. Per the Agent Skills specification:

- `name` is at most 64 characters, lowercase letters, numbers, and hyphens only,
  and does not start or end with a hyphen.
- `description` is non-empty, at most 1024 characters, and says what the skill
  does and when to use it.
- The body holds instructions and paths relative to the skill directory. Supporting
  files live beside `SKILL.md` (our generated `scripts/`, `references/`, `assets/`,
  plus `knowledge/` on concept-explaining and report-term skills).

Our seven skill ids (`ai-for-investment`, `market-overview`, `nbe-products`,
`sharia-membership`, `technical-analysis`, `explain-term`, `learn-business`)
follow those rules.

Source: <https://agentskills.io/specification>.

## Portable package: Agent Plugins (Codex, Copilot CLI, Grok Build, OpenClaw)

Agent Plugins defines a directory with a required `plugin.json` at the root and
optional components in fixed locations: `skills/`, `mcp.json`, `hooks.json`. This
repository uses the root `plugin.json` (schema **1.0.0**) and the fixed `skills/`
directory. No MCP server or hooks are included in v1.

`plugin.json` stays on Agent Plugins **1.0.0** because the installed Codex CLI
0.164.0 rejects a 1.1.0 manifest with `Error: missing or invalid plugin.json`.
The 1.0.0 schema is closed (`additionalProperties: false`) and has no
`displayName`; the fields used are `$schema`, `name`, `version`, `description`,
`author`, `homepage`, `repository`, `license`, and `keywords`. Copilot CLI also
recognizes 1.1.0, but 1.0.0 is the portable choice across the tested tools.

### Codex CLI

Codex documentation describes the root `plugin.json` + `skills/` layout and
keeps `.codex-plugin/plugin.json` as a compatibility fallback. This repository
ships both:

- `plugin.json` - portable Agent Plugins 1.0.0 manifest used by the tested
  Codex install.
- `.codex-plugin/plugin.json` - Codex manifest with `"skills": "./skills/"`,
  display metadata (`interface`), author, and links.
- `.agents/plugins/marketplace.json` - repository marketplace named
  `ai-for-investment` with a local plugin entry whose source is `./`.

Tested with Codex CLI 0.164.0 on 2026-12-29 in an isolated temporary
`CODEX_HOME` from the repository root:

```powershell
codex plugin marketplace add . --json
codex plugin list --available --json
codex plugin add ai-for-investment@ai-for-investment --json
codex plugin list --json
```

The marketplace add and plugin add commands succeeded, the available/installed
list showed version `0.2.0`, and the installed cache contained all seven skill
directories under `skills/`; `codex plugin list --json` reported the plugin
installed and enabled. A probe confirmed that root `plugin.json` with schema
1.1.0 alone fails in Codex 0.164.0, while root 1.0.0 alone installs, and root
1.0.0 plus `.codex-plugin/plugin.json` also installs. No live Codex model turn
was run.

Sources:

- <https://developers.openai.com/codex/plugins/build>
- <https://developers.openai.com/plugins/build/plugins>
- <https://developers.openai.com/plugins/build/skills>
- <https://agent-plugins.org/> and
  <https://agent-plugins.org/schemas/1.0.0/plugin.schema.json>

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
"./adapters/opencode/index.ts" }`) and includes `adapters`, `skills`, and the
agent manifests in `files`.

Tested install (OpenCode 2.6.7, 2026-12-25, isolated config):

```powershell
opencode plugin add "github:mostafaibrahem847-sudo/Ai-For-Investment#main"
```

The root package installs with `adapters/opencode/index.ts` and `skills/`; the
adapter's `new URL("../../skills", import.meta.url)` resolves to the installed
package's `skills/` folder and also works from a repository checkout. The plugin
reported `active` and `/api/skill` listed all six skill ids shipped at that time.
The global plugin was updated on 2026-12-26 and listed all seven skills,
including `learn-business`. Installing the `adapters/opencode` subdirectory
directly (`::path:adapters/opencode`) failed with `ENOENT ... skills` because npm
packs only that subdirectory's files; that was why the root package export was
added. Tested alternatives: a project-local package copy under
`.opencode/plugins/ai-for-investment/` (auto-discovered, all six skills listed
then) or, in a checkout's `opencode.json(c)`, `"plugins":
["./adapters/opencode"]`.

## Claude Code

Research docs:

- <https://code.claude.com/docs/en/plugins/create>
- <https://code.claude.com/docs/en/plugins/components>
- <https://code.claude.com/docs/en/plugins/install>
- <https://code.claude.com/docs/en/plugins/cli-reference>
- <https://code.claude.com/docs/en/agent-sdk/skills>

Claude Code plugins carry `.claude-plugin/plugin.json` at the plugin root with
component directories (`skills/` here). The root `.claude-plugin/plugin.json`
names `ai-for-investment`, version `0.2.0`, MIT license, and the author.
Expected local use (not tested; `claude` was not installed):

```powershell
claude --plugin-dir .
claude plugin validate .
```

The root `CLAUDE.md` is contributor-facing repository memory; Claude Code may
load it in a session started at the repository root and print the documented
warning when validating the plugin. That warning is expected; skill
instructions live in `skills/<id>/SKILL.md`. No Claude marketplace entry is
included in v1. Copilot CLI also reads `.claude-plugin/plugin.json` as a legacy
format.

## Qwen Code

Research docs:

- <https://qwenlm.github.io/qwen-code-docs/en/users/extension/introduction/>
- <https://qwenlm.github.io/qwen-code-docs/en/users/features/skills/>
- <https://qwenlm.github.io/qwen-code-docs/en/users/extension/agent-plugins/>

The repository root ships `qwen-extension.json` (`name` and `version`) because
the installed Qwen Code 0.15.11 does not recognize Agent Plugins (its bundle has
no `agent-plugins-v1` support). Qwen Code discovers extension skills from the
extension's `skills/` directory; its `qwen extensions list` command showed all
seven skills. Newer Qwen Code docs also describe Agent Plugins, which the root
`plugin.json` covers.

Tested with Qwen Code 0.15.11 on 2026-12-29 in an isolated temporary home:

```powershell
qwen extensions link .
qwen extensions list
```

`qwen extensions link` (with the confirmation prompt accepted) created the link
and enabled the extension; `qwen extensions list` showed `ai-for-investment
(0.2.0)`, user and workspace enabled, and all seven skills. Qwen documentation
also provides `qwen extensions install <source>` for a GitHub URL or local path;
that command was not run here. Qwen registers extension skills as
`<extensionName>:<skillName>` per its docs; live loading and model use were not
tested.

## Pi

Research docs:

- <https://docs.earendil.com/pi/latest/skills>
- <https://docs.earendil.com/pi/latest/packages>
- <https://docs.earendil.com/pi/latest/configuration>

Pi discovers skills as directories containing `SKILL.md` recursively under
user/project skill directories and supports Agent Skills locations such as
`~/.agents/skills/` and `.agents/skills/`. Pi packages declare skills in
`package.json`: our root manifest has keyword `"pi-package"` and
`"pi": { "skills": ["./skills"] }`, plus `files` covering `skills`, `core`,
`docs`, `adapters`, the agent manifests, `README.md`, and `LICENSE`.

Tested with Pi 1.12.0 on 2026-12-29 using a temporary `--agent-dir`:

```powershell
pi --agent-dir <tmp> install .
pi --agent-dir <tmp> list
```

`install` printed `Installed ...`, `list` showed the package, and a temporary
`settings.json` was created. Documented local/Git use (global install not run
here):

```powershell
pi install .
pi install git:github.com/mostafaibrahem847-sudo/Ai-For-Investment
```

Runtime skill listing and live model use were not checked.

## Gemini CLI

Research docs:

- <https://geminicli.com/docs/extensions/>
- <https://geminicli.com/docs/extensions/reference/>
- <https://geminicli.com/docs/extensions/writing-extensions/>

Gemini CLI extensions require `gemini-extension.json` at the extension root;
the manifest defines `name`, `version`, and optional fields such as `description`.
Gemini CLI loads agent skills from `skills/` in the extension directory. The
repository ships that root manifest. Documented usage (not tested; Gemini CLI
was not installed):

```powershell
gemini extensions install <source>
gemini extensions link .
```

`gemini extensions install` copies a GitHub repository URL or local path into
the Gemini extensions directory; `gemini extensions link <path>` creates a
development symlink. Restart the CLI session after install or update.

## Grok Build / Cursor

Research docs:

- <https://cursor.com/build/agents-window/reference/plugins>

Grok Build supports both Agent Plugins (`plugin.json` at the plugin root) and
its native format (`.cursor-plugin/plugin.json`). The repository ships both.
When a manifest does not specify a `skills` field, the native parser uses
automatic folder discovery: each subdirectory of `skills/` containing a
`SKILL.md` is a skill. Our `.cursor-plugin/plugin.json` carries the shared
metadata only, so the seven skills load from the default `skills/` directory.
Not tested; neither CLI was installed here.

## Factory Droid

Research docs:

- <https://docs.factory.com/harness/plugins>

Factory Droid reads `.factory-plugin/plugin.json` natively and gives it
precedence over `.claude-plugin/`. It discovers skills from
`skills/<name>/SKILL.md` and supports `.claude-plugin/` plugins as a
compatibility format. The repository ships `.factory-plugin/plugin.json` with
the shared metadata only; no hooks are shipped.

Droid's CLI manages marketplaces, not standalone plugin folders: documented
commands are `droid plugin marketplace add <source>` and
`droid plugin install <plugin@marketplace>`. The repository does not ship a
`.factory-plugin/marketplace.json` wrapper, and `droid` was not installed here,
so the local install path is unverified.

## GitHub Copilot CLI

Research docs:

- <https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/plugins-creating>
- <https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference>
- <https://docs.github.com/en/copilot/reference/plugin-and-marketplace-reference>

Copilot CLI recognizes Agent Plugins (the docs mention both 1.0.0 and 1.1.0) at
the plugin root and legacy plugins through `.claude-plugin/plugin.json`. The
repository ships both manifests and the fixed Agent Plugins `skills/`
directory. Documented commands include `copilot plugin install <specification>`
and `copilot plugin marketplace add <source>`. Not tested; `copilot` was not
installed here.

## OpenClaw

Research docs:

- <https://docs.openclaw.ai/plugins/bundles>

OpenClaw treats root `plugin.json` as an Agent Plugins 1.0.0 bundle and loads
immediate child directories of `skills/` that contain `SKILL.md`. It also
recognizes Codex, Claude, and Cursor bundles. Documented commands (not tested;
`openclaw` was not installed here):

```powershell
openclaw plugins install ./<checkout>
openclaw plugins inspect ai-for-investment
```

## Other harnesses reviewed

No dedicated manifest was added for these because their documented plugin
format is not an Agent Plugins or Agent Skills bundle:

- **Cline**: `cline plugin install` takes a TypeScript/JavaScript plugin package
  with a `package.json` `cline.plugins` entry; it is a code plugin for the Cline
  SDK/CLI/Kanban, not a skills bundle.
- **Devin / Windsurf (Devin Desktop, Devin CLI)**: has its own agent plugin
  format and skills directories, not an Agent Plugins manifest.
- **Amp**: plugins are code packages; skills are imported into personal or
  workspace skill repositories, not shipped as a plugin manifest.
- **Kilo Code**: plugins are TypeScript/JavaScript modules; Agent Skills are
  discovered separately from skill directories.

## Verification notes

- OpenCode 2.6.7 install/load tested on 2026-12-25 (six skills shipped then);
  global plugin updated on 2026-12-26 and listed all seven skills.
- Codex CLI 0.164.0 marketplace add, available/install, cache skills, and
  installed/enabled list checked on 2026-12-29 in a temporary `CODEX_HOME`.
- Qwen Code 0.15.11 local link and extensions list checked on 2026-12-29 in an
  isolated temporary home; all seven skills listed and enabled.
- Pi 1.12.0 install/list checked on 2026-12-29 with a temporary `--agent-dir`;
  runtime skill discovery was not checked.
- `tests/test_agent_manifests.py` adds offline checks for JSON syntax, shared
  name/version/description, closed Agent Plugins 1.0.0 fields, the Codex
  marketplace entry and skill directory, and `package.json` `files` coverage.
- Not run: Claude Code (`claude plugin validate .`), Gemini CLI, Grok
  Build/Cursor, Factory Droid, GitHub Copilot CLI, OpenClaw, TypeScript
  type-checking of the OpenCode adapter (no Node dependencies installed), and
  live model behavior for any harness.
