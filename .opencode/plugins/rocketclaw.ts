import path from "path"
import fs from "fs"
import { fileURLToPath } from "url"
import { Plugin } from "@opencode/plugin"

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
  const fields: Partial<Record<string, string>> = {}
  for (const line of frontmatter.split(/\r?\n/)) {
    const pair = line.match(/^([A-Za-z][\w-]*):\s*(.*)$/)
    if (pair) fields[pair[1]] = unquote(pair[2].trim())
  }
  return fields
}

type BundledSkill = {
  name: string
  description?: string
  path: string
  content: string
  commandable: boolean
}

function loadSkills() {
  const skills: BundledSkill[] = []
  let entries: string[]
  try {
    entries = fs.readdirSync(skillsDir)
  } catch {
    return skills
  }
  for (const entry of entries) {
    const skillPath = path.join(skillsDir, entry, "SKILL.md")
    let content: string
    try {
      content = fs.readFileSync(skillPath, "utf8")
    } catch {
      continue
    }
    const block = content.match(/^---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)/)
    if (!block) continue
    const fields = parseFrontmatter(block[1])
    if (!fields.name) continue
    skills.push({
      name: fields.name,
      ...(fields.description ? { description: fields.description } : {}),
      path: skillPath,
      content: content.slice(block[0].length),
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
      for (const skill of skills) {
        editor.add({
          id: skill.name,
          name: skill.name,
          ...(skill.description ? { description: skill.description } : {}),
          path: skill.path,
          content: skill.content,
        } as Parameters<typeof editor.add>[0])
      }
    })

    await ctx.command.transform((editor) => {
      for (const skill of skills) {
        if (!skill.commandable) continue
        editor.add({
          name: skill.name,
          ...(skill.description ? { description: skill.description } : {}),
          execute: async ({ sessionID, prompt, delivery }) => {
            const attached = prompt.skills ?? []
            const alreadyAttached = attached.some((item) => item.id === skill.name)
            await ctx.session.prompt({
              ...prompt,
              sessionID,
              text: prompt.text ?? "",
              skills: alreadyAttached ? attached : [...attached, { id: skill.name }],
              delivery,
            })
          },
        })
      }
    })
  },
})
