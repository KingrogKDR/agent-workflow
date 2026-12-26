import { describe, expect, test } from "bun:test"
import { homedir } from "node:os"
import { join } from "node:path"
import { briefedSubagent, translateToolCall } from "./translate.ts"

const DIR = "/repo"

test("a subagent gets the brief after its own prompt", () => {
  expect(briefedSubagent({ agent: "general", prompt: "Find X." }, "Report proof.")).toEqual({
    agent: "general",
    prompt: "Find X.\n\nReport proof.",
  })
})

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
