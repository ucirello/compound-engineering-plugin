import { readdirSync, readFileSync } from "node:fs"
import { join } from "node:path"
import { fileURLToPath } from "node:url"
import { Plugin, Skill } from "@opencode/plugin"
import { load } from "js-yaml"

const skillsDir = fileURLToPath(new URL("../../skills/", import.meta.url))

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value)
}

function loadSkills() {
  return readdirSync(skillsDir).flatMap((entry) => {
    const skillPath = join(skillsDir, entry, "SKILL.md")
    let markdown: string
    try {
      markdown = readFileSync(skillPath, "utf8")
    } catch (error) {
      if (isRecord(error) && (error.code === "ENOENT" || error.code === "ENOTDIR")) return []
      throw error
    }

    const frontmatter = markdown.match(/^\uFEFF?---[ \t]*\r?\n([\s\S]*?)\r?\n---[ \t]*(?:\r?\n|$)/)
    if (!frontmatter) return []
    const fields = load(frontmatter[1], { filename: skillPath })
    if (!isRecord(fields) || typeof fields.name !== "string" || !fields.name) return []

    const metadata = isRecord(fields.metadata) ? fields.metadata : {}
    const autoinvoke = metadata["opencode/autoinvoke"]
    const description = typeof fields.description === "string" ? fields.description : undefined
    const suppressCommand = [fields.slash, fields["user-invocable"]].some(
      (value) => value === false || value === "false",
    )

    return [{
      name: fields.name,
      skillPath,
      description,
      body: markdown.slice(frontmatter[0].length),
      suppressCommand,
      autoinvoke: typeof autoinvoke === "boolean"
        ? autoinvoke
        : fields["disable-model-invocation"] !== true,
    }]
  })
}

export default Plugin.define({
  id: "rocketclaw",
  async setup(ctx) {
    const skills = loadSkills()

    await ctx.skill.transform((editor) => {
      for (const skill of skills) {
        editor.add({
          id: Skill.ID.make(skill.name),
          name: Skill.Name.make(skill.name),
          ...(skill.description ? { description: skill.description } : {}),
          path: Skill.Info.fields.path.make(skill.skillPath),
          content: skill.body,
          autoinvoke: skill.autoinvoke,
        })
      }
    })

    await ctx.command.transform((editor) => {
      for (const skill of skills) {
        if (skill.suppressCommand) continue
        const id = Skill.ID.make(skill.name)
        editor.add({
          name: skill.name,
          ...(skill.description ? { description: skill.description } : {}),
          async execute({ sessionID, prompt, delivery }) {
            const attached = prompt.skills ?? []
            await ctx.session.prompt({
              ...prompt,
              sessionID,
              text: prompt.text ?? "",
              skills: attached.some((item) => item.id === id) ? attached : [...attached, { id }],
              delivery,
            })
          },
        })
      }
    })
  },
})
