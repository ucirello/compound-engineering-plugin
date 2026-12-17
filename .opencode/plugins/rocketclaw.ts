import fs from "node:fs"
import path from "node:path"
import { fileURLToPath } from "node:url"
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

function loadSkills() {
  const skills: {
    name: string
    description?: string
    skillPath: string
    body: string
    suppressed: boolean
  }[] = []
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

    // Read fields only from the leading block, never from examples in the body.
    const block = content.match(/^---\r?\n([\s\S]*?)\r?\n---/)
    if (!block) continue
    const fields: Partial<Record<string, string>> = {}
    for (const line of block[1].split(/\r?\n/)) {
      const pair = line.match(/^([A-Za-z][\w-]*):\s*(.*)$/)
      if (pair) fields[pair[1]] = unquote(pair[2].trim())
    }
    if (!fields.name) continue
    skills.push({
      name: fields.name,
      description: fields.description,
      skillPath,
      body: content.slice(block[0].length).replace(/^\r?\n/, ""),
      suppressed: fields["user-invocable"] === "false" || fields.slash === "false",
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
          path: skill.skillPath,
          content: skill.body,
        } as Parameters<typeof editor.add>[0])
      }
    })

    await ctx.command.transform((editor) => {
      for (const skill of skills) {
        if (skill.suppressed) continue
        editor.add({
          name: skill.name,
          description: skill.description,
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
