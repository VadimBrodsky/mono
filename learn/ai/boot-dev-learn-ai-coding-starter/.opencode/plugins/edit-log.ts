import { appendFile, mkdir } from "node:fs/promises";
import { dirname, join } from "node:path";
import { Plugin } from "@opencode/plugin";

export default Plugin.define({
  id: "bootdev.edit-log",
  setup: async (ctx) => {
    const logPath = join(ctx.location.directory, "logs", "plugin-tools.log");

    await ctx.tool.hook("execute.after", async (event) => {
      if (event.status !== "completed") return;
      if (!["edit", "write", "patch"].includes(event.tool)) return;

      await mkdir(dirname(logPath), { recursive: true });
      await appendFile(
        logPath,
        `${JSON.stringify({ tool: event.tool, status: "completed" })}\n`,
      );
    });
  },
});
