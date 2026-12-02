import { spawnSync } from "node:child_process"
import { readdirSync } from "node:fs"
import { basename, join } from "node:path"
import { Plugin } from "@opencode/plugin"

export default Plugin.define({
  id: "example-outputs",
  async setup(ctx) {
    await ctx.tool.transform((editor) => {
      editor.add({
        name: "example_outputs",
        description:
          "Run every examples/*.slop program and return its filename, exit code, and first output line.",
        input: {
          type: "object",
          properties: {},
          additionalProperties: false,
        },
        execute: async () => {
          const examplesDirectory = join(ctx.location.directory, "examples")
          const examples = readdirSync(examplesDirectory)
            .filter((filename) => filename.endsWith(".slop"))
            .sort()
            .map((filename) => {
              const result = spawnSync(
                "uv",
                ["run", "sloperator.py", join("examples", filename)],
                {
                  cwd: ctx.location.directory,
                  encoding: "utf8",
                },
              )

              return {
                name: basename(filename),
                exitCode: result.status ?? 1,
                firstLine: (result.stdout ?? "").split(/\r?\n/, 1)[0] ?? "",
              }
            })

          return { content: JSON.stringify({ examples }) }
        },
      })
    })
  },
})
