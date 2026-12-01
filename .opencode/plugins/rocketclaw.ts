import fs from "node:fs"
import path from "node:path"
import { fileURLToPath } from "node:url"
import { Plugin, type Skill } from "@opencode/plugin"

const pluginDir = path.dirname(fileURLToPath(import.meta.url))
const skillsDir = path.resolve(pluginDir, "../../skills")

function unquote(value: string) {
  if (value.length < 2) return value
  const quote = value[0]
  if ((quote !== '"' && quote !== "'") || value[value.length - 1] !== quote) return value
  const inner = value.slice(1, -1)
  return quote === '"' ? inner.replace(/\\(["\\])/g, "$1") : inner.replace(/''/g, "'")
}

// Scoped to the leading `---` block so a `name:`/`description:` line inside a
// fenced YAML example in the skill body cannot register a bogus command.
function parseFrontmatter(frontmatter: string) {
  const fields: Record<string, string | undefined> = {}
  for (const line of frontmatter.split(/\r?\n/)) {
    const pair = line.match(/^([A-Za-z][\w-]*):\s*(.*)$/)
    if (pair) fields[pair[1]] = unquote(pair[2].trim())
  }
  return fields
}

// Both transforms use the same bundled skills, keyed by their frontmatter names.
function loadSkills() {
  const skills = new Map<string, { info: Skill.Info; commandable: boolean }>()
  let entries
  try {
    entries = fs.readdirSync(skillsDir)
  } catch {
    return skills
  }
  for (const entry of entries) {
    const skillPath = path.join(skillsDir, entry, "SKILL.md")
    let content
    try {
      content = fs.readFileSync(skillPath, "utf8")
    } catch {
      continue
    }
    const block = content.match(/^---\r?\n([\s\S]*?)\r?\n---/)
    if (!block) continue
    const fields = parseFrontmatter(block[1])
    if (!fields.name || skills.has(fields.name)) continue
    const body = content.slice(block[0].length).replace(/^\r?\n/, "")
    skills.set(fields.name, {
      info: {
        id: fields.name,
        name: fields.name,
        ...(fields.description ? { description: fields.description } : {}),
        path: skillPath,
        content: body,
      } as Skill.Info,
      commandable: fields["user-invocable"] !== "false" && fields.slash !== "false",
    })
  }
  return skills
}

export default Plugin.define({
  id: "rocketclaw",
  async setup(ctx) {
    const skills = loadSkills()

    await ctx.skill.transform((editor) => {
      for (const { info } of skills.values()) {
        editor.add(info)
      }
    })

    await ctx.command.transform((editor) => {
      for (const { info: skill, commandable } of skills.values()) {
        if (!commandable) continue
        editor.add({
          name: skill.name,
          description: skill.description,
          execute: async ({ sessionID, prompt, delivery }) => {
            const attached = prompt.skills ?? []
            const existing = attached.findIndex((item) => item.id === skill.id)
            const attachments = existing === -1
              ? [...attached, { id: skill.id }]
              : attached.filter((item, index) => item.id !== skill.id || index === existing)
            await ctx.session.prompt({
              ...prompt,
              sessionID,
              text: prompt.text ?? "",
              skills: attachments,
              delivery,
            })
          },
        })
      }
    })
  },
})
