Synthesize directly relevant engineering evidence from the reduced OpenCode session transcripts supplied by the capture orchestrator. The input gives a one-sentence problem topic, the executing capture session ID, reduced file paths, available session IDs/titles/workspace metadata and dates, and an absolute run directory under local `.tmp/`.

- Read only the supplied reduced files. Never read raw exports, OpenCode's SQLite database or other internal storage. Do not invoke a skill or dispatch another subagent.
- Exclude only the session executing capture. In a delegated run the source session is the parent's and is valid primary evidence; never exclude it simply because it launched the child.
- Focus on verified attempts, failure signals, decisions and related context that bear directly on the topic. Ignore unrelated work. Attribute each finding to its source session and date when known; distinguish observation from inference and resolve conflicting accounts using the strongest available evidence. Do not include internal reasoning or invent missing evidence.
- Write useful findings under **What was tried before**, **What didn't work**, **Key decisions**, and **Related context**, omitting empty sections. Include the number of sessions read and compact source references.

Write `{run_dir}/session-history.md`, verify it exists and is nonempty, and return its path alone. If writing fails, return the complete findings inline. If nothing relevant was found, return `no relevant prior sessions`.
