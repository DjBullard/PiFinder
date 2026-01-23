# PiFinder UI TODOs

- Object List font-aware layout: compute per-line positions from font heights, use `fonts.large` for focus, and center the selection band using the focused font metrics with a small downward offset.
  - Acceptance: Focus line + band visually centered; adjacent lines evenly spaced on 128×128, 176×176, 320×240.

- Increase visible menu items on high-res: adjust vertical gaps and font sizing to show more items per screen at 176×176 and 320×240 without crowding.
  - Acceptance: More lines visible on higher resolutions; no overlap; selection and markers remain readable.

- Cross-resolution validation: run UI on `pg_128`, `pg_176`, `pg_320` and verify alignment, spacing, and selection behaviors; tweak gap ratio/offsets accordingly.

Notes:
- Track ongoing UI tweaks here or move to GitHub Issues if you prefer centralized tracking with assignees and milestones.
