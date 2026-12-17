# Resume vendor API reconciliation

Private source is in /workspace/recovery/files, disposable calendar candidate in /workspace/recovery/stage. If absent, restore the verified archive outside Git using MASTER_AUDIT.md. Do not regenerate structural inventories. Targeted disassembly files in /workspace/recovery use code-item hex names. If needed, decode only selected owners from methods.tsv. Retain switch cases and use raw DEX to check ambiguous operands.

Run python audit/next_task.py for static review (api-1 after api-0). Current priority is staged regressions only. LIFE-01 closed in experimental/beta14_regressions/01-lifecycle.patch (7 unload scenarios, 84 staged tests passed).

Development remains gated. No live HA, hardware or firmware tests. Preserve the private candidate separately from production.

02-history verified.

03-daily verified.

04-crank verified.

05-settings verified.

06-parking verified.

07-journeys verified. Next investigate duplicate cross-version configuration and scheduled crank failures with mock storage and no physical connections.
