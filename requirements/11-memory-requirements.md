# 11. Memory Requirements

| ID | Requirement | Priority | Acceptance criteria |
|---|---|---|---|
| MEM-01 | Maintain short-lived conversation context for the active authenticated session, including issue category, confirmed steps, and open questions, while excluding secrets. | Must | Multi-turn tests retain relevant non-sensitive context and prove login passwords, MFA codes, tokens, and recovery secrets are neither stored nor echoed; only the validated employee subject and required department/role claims may remain in session state. |
| MEM-02 | Apply explicit retention, deletion, and reset behavior to session and any optional long-term memory; long-term memory is off by default until approved. | Must | Logout, session expiry, and user/session reset clear authenticated identity/department context, conversation state, and pending confirmations and require login again; documented retention matches actual prototype behavior; no durable personal profile is created by default. |
| MEM-03 | Scope memory to the authenticated user and current purpose, with a user-visible way to correct or clear remembered details where persistent memory is enabled. | Should | Cross-user tests show no context leakage; enabled-memory demo allows inspection/correction/deletion and records only approved fields. |

## Design constraints

Memory is not an authority for policy, identity, authorization, or current ticket status. Re-check mutable facts with the system of record. If the existing Streamlit prototype stores conversation state in session memory, document session lifetime and avoid writing raw transcripts to disk.