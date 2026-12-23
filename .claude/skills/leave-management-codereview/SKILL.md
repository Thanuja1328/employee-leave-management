---
name: leave-management-codereview
description: Review all code changes implemented by the Development Agent against approved requirements
---

# leave-management-codereview

Review all code changes implemented by the Development Agent against approved requirements

## Instructions

1. **Mint a workflow id once at the start of every task that calls this assistant.** Reuse it for every invocation in that task. Suggested patterns:
   - From a shell: `workflow_id="leave-management-codereview-$(date +%Y%m%d-%H%M%S)-$$"`
   - From an LLM caller: include the related ticket key (e.g. `leave-management-codereview-EPMCDME-12345`) or a fresh UUID.
2. **Pass it as `--conversation-id` on every call** so the assistant has a clean, per-task server-side context. Do not rely on the implicit `CODEMIE_SESSION_ID` env-var fallback — that id is shared across every assistant invocation in your Claude session and causes cross-topic context bleed.
3. **For state-changing operations (create / update / delete) put the full final payload in one message.** Do not split the work into a "draft" turn followed by a "confirm and apply" turn — if server-side context is lost between turns, the confirmation message itself can be persisted as the resource content.
4. **After any write, re-fetch the resource and verify the written content matches what you sent.** If it does not match, the call was lost — resend in single-shot form with the full payload.

**File attachments are automatically detected** - any images or documents uploaded in recent messages are automatically included with the request.

**ARGUMENTS**: "message"

**Command format:**
```bash
codemie assistants chat "e7b0abd4-5e64-4ef9-8ed9-c563459d62f5" --conversation-id "<workflow-id>" "message"
```

## Examples

**Simple message:**
```bash
workflow_id="leave-management-codereview-$(date +%Y%m%d-%H%M%S)-$$"
codemie assistants chat "e7b0abd4-5e64-4ef9-8ed9-c563459d62f5" --conversation-id "$workflow_id" "help me with this"
```

**With file attachment** (reuse the same workflow id):
```bash
codemie assistants chat "e7b0abd4-5e64-4ef9-8ed9-c563459d62f5" --conversation-id "$workflow_id" "analyze this code" --file "script.py"
```

**With multiple files** (reuse the same workflow id):
```bash
codemie assistants chat "e7b0abd4-5e64-4ef9-8ed9-c563459d62f5" --conversation-id "$workflow_id" "review these files" --file "file1.png" --file "file2.py"
```