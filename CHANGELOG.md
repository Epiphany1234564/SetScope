# Changelog

## 0.2.0 · Windows editor preview

- Install a self-contained plugin ZIP. Run a scan from the level toolbar or Tools menu without entering Python.
- Filter findings and inventory in a bilingual floating panel. Locate one asset or select one or all related actors. Reopen the full local report and its folder.
- Show progress during actor collection and keep the last report if a scan fails. Check selections against the current scene and scan session.
- Prefer saved Texture2D registry dimensions over a temporary size returned during compilation. Older snapshots remain readable.
- Added [packaged editor checks](docs/plugin.md), panel screenshots and a [short artist trial](docs/try-it.md). Existing CLI and script workflows remain available.

## 0.1.0 · Preview

- Capture loaded or selected static mesh components and lights from the UE5 editor.
- Relate texture candidates to base materials, instance parameters, slots and actor paths.
- Exclude editor-only components such as camera previews and keep separate histories for editor and commandlet captures.
- Compare budgets across two snapshots in an offline English / Chinese report.
- Export JSON and CSV. Run CLI checks with explicit failure policies.
- Rebuild the Lantern Arcade demo with local engine primitives or use the included snapshots.

See [scope and limitations](docs/rules.md) before treating a finding as a production issue.
