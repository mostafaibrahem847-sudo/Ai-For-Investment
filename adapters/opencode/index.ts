import { readdirSync, readFileSync } from "node:fs"
import { join } from "node:path"
import { fileURLToPath } from "node:url"
import { Plugin, Skill } from "@opencode/plugin"

// OpenCode adapter: exposes skills/<id>/SKILL.md. The root package exports this
// file with skills/ included so installed packages resolve ../../skills.
// Status: install/load-tested with OpenCode 2.6.7 (2026-12-25, six skills then);
// global plugin update verified with seven skills (2026-12-26).

const SKILLS_DIR = fileURLToPath(new URL("../../skills", import.meta.url))

interface SkillFile {
  id: string
  name: string
  description: string
  path: string
  content: string
}

function parseFrontmatter(content: string): { name: string; description: string } {
  const match = content.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n?/)
  if (!match) {
    throw new Error("SKILL.md is missing YAML frontmatter")
  }
  const fields: Record<string, string> = {}
  for (const line of match[1].split(/\r?\n/)) {
    const separator = line.indexOf(":")
    if (separator <= 0) continue
    const key = line.slice(0, separator).trim()
    let value = line.slice(separator + 1).trim()
    if (
      value.length >= 2 &&
      ((value.startsWith('"') && value.endsWith('"')) ||
        (value.startsWith("'") && value.endsWith("'")))
    ) {
      value = value.slice(1, -1)
    }
    fields[key] = value
  }
  if (!fields.name || !fields.description) {
    throw new Error("SKILL.md frontmatter needs name and description")
  }
  return { name: fields.name, description: fields.description }
}

function loadSkills(): SkillFile[] {
  return readdirSync(SKILLS_DIR, { withFileTypes: true })
    .filter((entry) => entry.isDirectory())
    .map((entry) => {
      const path = join(SKILLS_DIR, entry.name, "SKILL.md")
      const content = readFileSync(path, "utf8")
      const { name, description } = parseFrontmatter(content)
      return { id: entry.name, name, description, path, content }
    })
    .sort((left, right) => left.id.localeCompare(right.id))
}

export default Plugin.define({
  id: "ai-for-investment",
  async setup(ctx) {
    const skills = loadSkills()
    await ctx.skill.transform((editor) => {
      for (const skill of skills) {
        if (editor.get(skill.id)) continue
        editor.add({
          id: Skill.ID.make(skill.id),
          name: Skill.Name.make(skill.name),
          description: skill.description,
          path: Skill.Info.fields.path.make(skill.path),
          content: skill.content,
        })
      }
    })
  },
})
