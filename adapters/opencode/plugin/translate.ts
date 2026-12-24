import { homedir } from "node:os"
import { isAbsolute, join } from "node:path"

// Tools with no file, shell, network or spawn effect; everything else untranslated asks.
export const READ_ONLY_TOOLS = new Set(["skill", "question", "todowrite"])

const INPUT_SUMMARY_LIMIT = 500

export function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value)
}

export function stringField(record: Record<string, unknown>, key: string): string {
  const value = record[key]
  return typeof value === "string" ? value : ""
}

export function absolutePath(directory: string, path: string): string {
  if (path === "~" || path.startsWith("~/")) return join(homedir(), path.slice(1))
  return isAbsolute(path) ? path : join(directory, path)
}

export interface TranslatedToolCall {
  toolName: string
  toolInput: Record<string, unknown>
  resource: string
}

export function translateToolCall(
  directory: string,
  tool: string,
  input: unknown,
): TranslatedToolCall | undefined {
  if (!isRecord(input)) return undefined
  if (tool === "shell") {
    const command = stringField(input, "command")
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
  if (tool === "glob") {
    const path = stringField(input, "path")
    const target = path ? absolutePath(directory, path) : directory
    return { toolName: "Read", toolInput: { file_path: target }, resource: target }
  }
  return undefined
}

export type ToolRoute = "guard" | "allow" | "ask"

export function routeToolCall(tool: string, codemode: boolean, translated: boolean): ToolRoute {
  if (codemode) return "ask"
  if (translated) return "guard"
  return READ_ONLY_TOOLS.has(tool) ? "allow" : "ask"
}

export function summarizeInput(input: unknown): string {
  let summary: string
  try {
    summary = JSON.stringify(input) ?? String(input)
  } catch {
    summary = String(input)
  }
  return summary.length > INPUT_SUMMARY_LIMIT ? `${summary.slice(0, INPUT_SUMMARY_LIMIT)}…` : summary
}
