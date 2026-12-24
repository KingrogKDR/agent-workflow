import { Plugin } from "@opencode/plugin"
import { spawn } from "node:child_process"
import { realpathSync } from "node:fs"
import { isAbsolute, join } from "node:path"

const GUARD_ACTION = "agent-workflow.guard"
const GUARD_TIMEOUT_MS = 10_000
const SNAPSHOT_TIMEOUT_MS = 30_000
const FILE_CHECKS_TIMEOUT_MS = 120_000
const STOP_CHECKS_TIMEOUT_MS = 1_800_000
const TOOL_TARGET_LIMIT = 200
// Mirrors REVIEW_LIMITS in hooks/checks.py, which truncates the turn summary the reviewer reads.
const REVIEW_REQUEST_LIMIT = 6000
const REVIEW_ACTIONS_LIMIT = 80
const REVIEW_FINAL_LIMIT = 4000
// Tools with no file, shell or network effect the guard must judge; anything else untranslated asks.
const READ_ONLY_TOOLS = new Set(["glob", "webfetch", "websearch", "skill", "question", "todowrite", "task", "subagent"])

const pluginDirectory = realpathSync(import.meta.dir)
const hooksDirectory = join(pluginDirectory, "..", "..", "..", "hooks")
const guardPath = join(hooksDirectory, "guard.py")
const checksPath = join(hooksDirectory, "checks.py")
const stopAdapterPath = join(pluginDirectory, "..", "checks_opencode.py")

interface PythonResult {
  stdout: string
  stderr: string
  timedOut: boolean
  failed: boolean
}

function runPython(script: string, args: string[], input: string, timeoutMs: number): Promise<PythonResult> {
  return new Promise((resolve) => {
    const child = spawn("python3", [script, ...args], { stdio: ["pipe", "pipe", "pipe"] })
    let stdout = ""
    let stderr = ""
    let settled = false
    const finish = (result: PythonResult) => {
      if (settled) return
      settled = true
      clearTimeout(timer)
      resolve(result)
    }
    const timer = setTimeout(() => {
      child.kill("SIGKILL")
      finish({ stdout, stderr, timedOut: true, failed: true })
    }, timeoutMs)
    child.stdout.on("data", (chunk: Buffer) => {
      stdout += chunk.toString()
    })
    child.stderr.on("data", (chunk: Buffer) => {
      stderr += chunk.toString()
    })
    child.on("error", (error) =>
      finish({ stdout, stderr: `${stderr} ${error.message}`, timedOut: false, failed: true }),
    )
    child.on("close", (code) => finish({ stdout, stderr, timedOut: false, failed: code !== 0 }))
    child.stdin.end(input)
  })
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value)
}

function stringField(record: Record<string, unknown>, key: string): string {
  const value = record[key]
  return typeof value === "string" ? value : ""
}

function absolutePath(directory: string, path: string): string {
  return isAbsolute(path) ? path : join(directory, path)
}

interface TranslatedToolCall {
  toolName: string
  toolInput: Record<string, unknown>
  resource: string
}

function translateToolCall(
  directory: string,
  tool: string,
  input: unknown,
): TranslatedToolCall | undefined {
  if (!isRecord(input)) return undefined
  if (tool === "shell") {
    const command = stringField(input, "command")
    const workdir = stringField(input, "workdir")
    return {
      toolName: "Bash",
      toolInput: { command },
      resource: command,
    }
  }
  if (tool === "read") {
    const path = absolutePath(directory, stringField(input, "path"))
    return { toolName: "Read", toolInput: { file_path: path }, resource: path }
  }
  if (tool === "edit") {
    const path = absolutePath(directory, stringField(input, "path"))
    return {
      toolName: "Edit",
      toolInput: {
        file_path: path,
        old_string: stringField(input, "oldString"),
        new_string: stringField(input, "newString"),
      },
      resource: path,
    }
  }
  if (tool === "write") {
    const path = absolutePath(directory, stringField(input, "path"))
    return {
      toolName: "Write",
      toolInput: { file_path: path, content: stringField(input, "content") },
      resource: path,
    }
  }
  if (tool === "grep") {
    const path = stringField(input, "path")
    const toolInput: Record<string, unknown> = {
      pattern: stringField(input, "pattern"),
      path: path ? absolutePath(directory, path) : directory,
    }
    const glob = stringField(input, "glob")
    if (glob) toolInput.glob = glob
    const resource = `${stringField(input, "pattern")}:${toolInput.path}`
    return { toolName: "Grep", toolInput, resource }
  }
  return undefined
}

interface GuardDecision {
  decision?: string
  reason: string
  context?: string
}

function askDecision(reason: string): GuardDecision {
  return { decision: "ask", reason }
}

async function runGuard(call: TranslatedToolCall, cwd: string): Promise<GuardDecision> {
  const payload = JSON.stringify({ tool_name: call.toolName, tool_input: call.toolInput, cwd })
  const result = await runPython(guardPath, [], payload, GUARD_TIMEOUT_MS)
  if (result.timedOut || result.failed) {
    const detail = result.timedOut ? "timed out" : `exited with ${result.stderr.trim()}`
    return askDecision(
      `The guard could not check this (${detail}), so it cannot check it: approve only if it is safe.`,
    )
  }
  const stdout = result.stdout.trim()
  if (!stdout) return {}
  let parsed: unknown
  try {
    parsed = JSON.parse(stdout)
  } catch {
    return askDecision("The guard produced unreadable output, so it cannot check this: approve only if it is safe.")
  }
  if (!isRecord(parsed) || !isRecord(parsed.hookSpecificOutput)) {
    return askDecision("The guard produced unreadable output, so it cannot check this: approve only if it is safe.")
  }
  const output = parsed.hookSpecificOutput
  const decision = typeof output.permissionDecision === "string" ? output.permissionDecision : undefined
  const reason = typeof output.permissionDecisionReason === "string" ? output.permissionDecisionReason : ""
  const context = typeof output.additionalContext === "string" ? output.additionalContext : undefined
  return { decision, reason, context }
}

function messageText(message: Record<string, unknown>): string {
  if (message.type === "user") return stringField(message, "text")
  if (message.type !== "assistant" || !Array.isArray(message.content)) return ""
  return message.content
    .filter((block): block is Record<string, unknown> => isRecord(block) && block.type === "text")
    .map((block) => stringField(block, "text"))
    .join("\n")
}

function toolTarget(block: Record<string, unknown>): string {
  const state = isRecord(block.state) ? block.state : {}
  const input = isRecord(state.input) ? state.input : {}
  const target =
    stringField(input, "command") ||
    stringField(input, "path") ||
    stringField(input, "pattern") ||
    stringField(block, "name")
  return target.slice(0, TOOL_TARGET_LIMIT)
}

interface TurnSummary {
  repliedTo: string
  request: string
  actions: string
  final: string
}

function turnSummary(messages: unknown): TurnSummary | undefined {
  if (!Array.isArray(messages)) return undefined
  const records = messages.filter(isRecord)
  const userIndexes = records
    .map((message, index) => (message.type === "user" && messageText(message).trim() ? index : -1))
    .filter((index) => index >= 0)
  if (userIndexes.length === 0) return undefined
  const turnStart = userIndexes[userIndexes.length - 1]
  const repliedTo =
    records
      .slice(0, turnStart)
      .reverse()
      .map(messageText)
      .find((text) => text.trim()) ?? "(none)"
  const actions: string[] = []
  let final = ""
  for (const message of records.slice(turnStart + 1)) {
    if (message.type !== "assistant" || !Array.isArray(message.content)) continue
    for (const block of message.content) {
      if (!isRecord(block)) continue
      if (block.type === "tool") actions.push(`${stringField(block, "name")}: ${toolTarget(block)}`)
      if (block.type === "text" && stringField(block, "text").trim()) final = stringField(block, "text")
    }
  }
  const request = messageText(records[turnStart])
  return {
    repliedTo: repliedTo.slice(-REVIEW_REQUEST_LIMIT),
    request: request.slice(-REVIEW_REQUEST_LIMIT),
    actions: actions.slice(-REVIEW_ACTIONS_LIMIT).join("\n") || "(none)",
    final: final.slice(-REVIEW_FINAL_LIMIT),
  }
}

export default Plugin.define({
  id: "agent-workflow",
  async setup(ctx) {
    const directory = ctx.location.directory
    const notes = new Map<string, string[]>()
    const finalSent = new Set<string>()

    await ctx.permission.hook("evaluate", (event) => {
      if (event.action !== GUARD_ACTION) return
      if (event.effect === "allow") event.effect = "ask"
      const reason = event.metadata?.reason
      event.message = typeof reason === "string" && reason ? reason : "The guard asks before this runs."
    })

    await ctx.tool.hook("execute.before", async (event) => {
      const ask = async (resource: string, reason: string) => {
        await ctx.permission.assert({
          sessionID: event.sessionID,
          agent: event.agent,
          source: { type: "tool", messageID: event.messageID, id: event.id },
          action: GUARD_ACTION,
          resources: [resource],
          metadata: { reason },
        })
      }
      const call = translateToolCall(directory, event.tool, event.input)
      if (!call) {
        if (!event.codemode && READ_ONLY_TOOLS.has(event.tool)) return
        await ask(
          event.tool,
          event.codemode
            ? "Code-mode execution can run shell commands the guard cannot check: approve only if it is safe."
            : `The guard cannot check the ${event.tool} tool: approve only if it is safe.`,
        )
        return
      }
      const cwd = event.tool === "shell" && isRecord(event.input) && stringField(event.input, "workdir")
        ? absolutePath(directory, stringField(event.input, "workdir"))
        : directory
      const outcome = await runGuard(call, cwd)
      if (outcome.context) {
        const pending = notes.get(event.sessionID) ?? []
        pending.push(outcome.context)
        notes.set(event.sessionID, pending)
        return
      }
      if (outcome.decision === "deny") throw new Error(outcome.reason)
      if (outcome.decision === "ask") await ask(call.resource, outcome.reason)
    })

    await ctx.tool.hook("execute.after", async (event) => {
      if (event.status !== "completed") return
      if (event.tool !== "edit" && event.tool !== "write") return
      if (!isRecord(event.input)) return
      const path = absolutePath(directory, stringField(event.input, "path"))
      const result = await runPython(
        checksPath,
        ["file"],
        JSON.stringify({ tool_input: { file_path: path } }),
        FILE_CHECKS_TIMEOUT_MS,
      )
      if (result.timedOut) {
        console.error("agent-workflow file checks timed out")
        appendToResult(event.result, `Checks on the edited file timed out after ${FILE_CHECKS_TIMEOUT_MS}ms.`)
        return
      }
      if (result.failed) {
        console.error(`agent-workflow file checks failed: ${result.stderr.trim()}`)
        appendToResult(event.result, "Checks on the edited file could not run; see the server log.")
        return
      }
      const stdout = result.stdout.trim()
      if (!stdout) return
      let parsed: unknown
      try {
        parsed = JSON.parse(stdout)
      } catch {
        console.error("agent-workflow file checks: unreadable output")
        appendToResult(event.result, "Checks on the edited file produced unreadable output; see the server log.")
        return
      }
      if (!isRecord(parsed) || parsed.decision !== "block") return
      const reason = typeof parsed.reason === "string" ? parsed.reason : ""
      if (reason) appendToResult(event.result, reason)
    })

    await ctx.session.hook("prompt", async (event) => {
      finalSent.delete(String(event.sessionID))
      const result = await runPython(
        checksPath,
        ["snapshot"],
        JSON.stringify({ session_id: String(event.sessionID), cwd: directory }),
        SNAPSHOT_TIMEOUT_MS,
      )
      if (result.timedOut || result.failed) {
        console.error(
          `agent-workflow snapshot ${result.timedOut ? "timed out" : `failed: ${result.stderr.trim()}`}; stop checks will not run this turn`,
        )
      }
    })

    await ctx.session.hook("experimental.step", (event) => {
      const pending = notes.get(event.sessionID)
      if (!pending || pending.length === 0) return
      notes.delete(event.sessionID)
      event.messages.push({ text: pending.join("\n\n"), description: "agent-workflow guard note" })
    })

    await ctx.session.hook("experimental.idle", async (event) => {
      if (event.background.length > 0) return
      let summary: TurnSummary | undefined
      try {
        summary = turnSummary(await ctx.session.context({ sessionID: event.sessionID }))
      } catch (error) {
        console.error(`agent-workflow stop checks: could not read session context: ${String(error)}`)
        return
      }
      const payload = JSON.stringify({
        session_id: String(event.sessionID),
        replied_to: summary?.repliedTo ?? "(none)",
        request: summary?.request ?? "",
        actions: summary?.actions ?? "(none)",
        final: summary?.final ?? "",
      })
      const result = await runPython(stopAdapterPath, [], payload, STOP_CHECKS_TIMEOUT_MS)
      if (result.timedOut || result.failed) {
        console.error(
          `agent-workflow stop checks failed: ${result.timedOut ? "timed out" : result.stderr.trim()}`,
        )
        return
      }
      const stdout = result.stdout.trim()
      if (!stdout) return
      let parsed: unknown
      try {
        parsed = JSON.parse(stdout)
      } catch {
        console.error("agent-workflow stop checks: unreadable output")
        return
      }
      if (!isRecord(parsed)) return
      const reason = typeof parsed.reason === "string" ? parsed.reason : ""
      if (parsed.decision === "continue" && reason) {
        await ctx.session.synthetic({ sessionID: event.sessionID, text: reason })
      } else if (parsed.decision === "final" && reason && !finalSent.has(String(event.sessionID))) {
        finalSent.add(String(event.sessionID))
        await ctx.session.synthetic({ sessionID: event.sessionID, text: reason })
      }
    })
  },
})

function appendToResult(
  result: { content?: string | ReadonlyArray<{ type: "text"; text: string } | { type: "file"; uri: string; mime: string; name?: string }> },
  text: string,
) {
  if (typeof result.content === "string") {
    result.content = result.content ? `${result.content}\n\n${text}` : text
  } else if (Array.isArray(result.content)) {
    result.content = [...result.content, { type: "text", text }]
  } else {
    result.content = [{ type: "text", text }]
  }
}
