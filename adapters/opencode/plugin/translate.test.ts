import { describe, expect, test } from "bun:test"
import { homedir } from "node:os"
import { join } from "node:path"
import { routeToolCall, summarizeInput, translateToolCall } from "./translate.ts"

const DIR = "/repo"

describe("translateToolCall", () => {
  test("maps shell, edit, write and read to guard payloads", () => {
    expect(translateToolCall(DIR, "shell", { command: "git status" })).toEqual({
      toolName: "Bash",
      toolInput: { command: "git status" },
      resource: "git status",
    })
    expect(translateToolCall(DIR, "edit", { path: "a.ts", oldString: "x", newString: "y" })).toEqual({
      toolName: "Edit",
      toolInput: { file_path: "/repo/a.ts", old_string: "x", new_string: "y" },
      resource: "/repo/a.ts",
    })
    expect(translateToolCall(DIR, "write", { path: "/abs/a.py", content: "print(1)" })?.toolInput).toEqual({
      file_path: "/abs/a.py",
      content: "print(1)",
    })
    expect(translateToolCall(DIR, "read", { path: "README.md" })?.toolInput).toEqual({
      file_path: "/repo/README.md",
    })
  })

  test("grep defaults to the session directory and keeps glob", () => {
    expect(translateToolCall(DIR, "grep", { pattern: "TODO", glob: "*.ts" })).toEqual({
      toolName: "Grep",
      toolInput: { pattern: "TODO", path: DIR, glob: "*.ts" },
      resource: `TODO:${DIR}`,
    })
  })

  test("glob is judged as a read of its root", () => {
    const sshDir = join(homedir(), ".ssh")
    expect(translateToolCall(DIR, "glob", { pattern: "*", path: "~/.ssh" })).toEqual({
      toolName: "Read",
      toolInput: { file_path: sshDir },
      resource: sshDir,
    })
    expect(translateToolCall(DIR, "glob", { pattern: "**/*.ts" })?.toolInput).toEqual({ file_path: DIR })
  })

  test("unknown and malformed inputs stay untranslated", () => {
    expect(translateToolCall(DIR, "webfetch", { url: "https://example.com" })).toBeUndefined()
    expect(translateToolCall(DIR, "shell", "git status")).toBeUndefined()
    expect(translateToolCall(DIR, "shell", {})?.toolInput).toEqual({ command: "" })
  })
})

describe("routeToolCall", () => {
  test("codemode always asks, even over a translated tool", () => {
    expect(routeToolCall("shell", true, true)).toBe("ask")
    expect(routeToolCall("read", true, true)).toBe("ask")
  })

  test("translated tools go to the guard", () => {
    expect(routeToolCall("shell", false, true)).toBe("guard")
    expect(routeToolCall("glob", false, true)).toBe("guard")
  })

  test("only local no-effect tools are allowed untranslated", () => {
    expect(routeToolCall("skill", false, false)).toBe("allow")
    expect(routeToolCall("question", false, false)).toBe("allow")
    expect(routeToolCall("todowrite", false, false)).toBe("allow")
  })

  test("network and spawn tools ask instead of passing", () => {
    expect(routeToolCall("webfetch", false, false)).toBe("ask")
    expect(routeToolCall("websearch", false, false)).toBe("ask")
    expect(routeToolCall("task", false, false)).toBe("ask")
    expect(routeToolCall("subagent", false, false)).toBe("ask")
    expect(routeToolCall("execute", false, false)).toBe("ask")
  })
})

describe("summarizeInput", () => {
  test("serializes and truncates long inputs", () => {
    expect(summarizeInput({ command: "ls" })).toBe('{"command":"ls"}')
    const long = summarizeInput({ data: "x".repeat(600) })
    expect(long.length).toBe(501)
    expect(long.endsWith("…")).toBe(true)
  })
})
