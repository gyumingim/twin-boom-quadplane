

===== result 1  =====
The screw audit tool now exists at `C:\Users\a3162\Desktop\비행기\design\cad\tools\screw_audit.py`, and I tested it on the current outputs. Those outputs are from the old build, before this revision. On them the audit **fails** (불합격): 78 screws, 85 violations, 187 warnings. These are real problems in the old parts, not tool errors.

**What I changed**
- `tools/screw_audit.py`:
  - Reads every screw from `out/manifest.json` (`parts.*.hardware_detail`, kind = screw), plus optional module logs in `out/hw/*.json` or `out/*hardware*.json`, or a file passed with `--hw <glob>`. A log can be a list, `{"screws":[...]}` or `{"items":[...]}`. Parts whose names start with `_` are skipped.
  - For each screw it reports part, position, axis, length, head surface and counterbore. It also finds the matching M3 insert on the screw's axis and works out how far the screw reaches into it.
  - If a part only logs a through-hole with no length on the same axis as a real screw, that record is merged into the screw so it isn't counted twice.
  - **Violations:** length not in {8, 12, 20}; no length anywhere (neither `screw_len` nor an `M3xN` label); missing position or axis; axis not a unit vector.
  - **Warnings:** length read from the label instead of `screw_len`; no `head_surface` (it is then guessed from the axis); no counterbore, so the head may stick out (item I); no matching insert; engagement under 3 mm; screw tip deeper than the 6.7 mm insert pocket.
  - **`--access` (new, about 4 s):** checks item A's 80 mm driver path. It puts each part's STL back into aircraft coordinates and adds the carbon/boom reference STEPs. It then checks that a Ø4 driver can go straight out 80 mm from each screw head (7 rays). If a part blocks it, that is a violation. A bought part hit within 12 mm counts only as a warning, because the screw is probably clamping it (gear arch).
  - Other options: `--strict` (exit code 1 if anything fails), `--quiet`, `--no-png`, `--no-refs`, `--manifest`, `--out`.
  - Outputs: a table on screen, `out/screw_audit.json`, and `out/img/tool-screw_map.png`. The map shows top and side views, coloured by length, with a line for each driver's approach direction. I looked at the image and it renders correctly.
- `cadlib.py`: `clearance_hole(..., **spec)` now passes extra fields into the hardware log, so modules can write `id=`, `screw_len=8|12|20` and `head_surface=` directly. Existing calls are unaffected; a quick test confirmed the fields are logged.

**Screw recording rule for all modules**
`log.add("screw", pos, dir, id=..., screw_len=8|12|20, head_surface="lower"|"side"|..., counterbore=[6.0, 3.2], label=...)`
- `pos` is the head-side entry point on the outer surface.
- `dir` is a unit vector pointing from the head into the part.
- The field named `length` is the through-hole length, not the screw length.
- Two exceptions: `horn_ail` was logged in its own local coordinates, and `gear_foot`'s position recovery is off by 2.2 mm.

**Current outputs (old design), location → length**

| Location | Count × length | Problem |
|---|---|---|
| Fuselage joints s0/s1/s2 (x 187/379/572), front counterbore | 8 × M3x8, about 21 in total | x≈187 and x≈379 driver paths blocked at 66 mm and 77 mm |
| Battery tray and FC-plate screws on the fuselage bottom | M3x8 | OK |
| Wing segment joints (C1, C3, OL1–3, OR1–3) | 2 each, M3x10 | Sideways, head in a pocket, blocked at 18 mm |
| Wing saddle bolts | 4 × M3x20 | Saddle is being removed (item F) |
| Tail centre stab joints | 4 × M3x10 | Sideways, blocked at 16 mm |
| Node caps (boom clamp) | 8 × M3x8 | Driver path blocked by the cap itself (0 mm) |
| Motor screws, servo covers and others | M3x16, M3x25, M3x35 | Lengths not allowed |
| Gear bolts at x 455/645 and firewall motor bolts | 14 records, no length | No length; gear wedge blocks the path |

Totals by length: M3x8 ×21, M3x10 ×28, M3x12 ×1, M3x16 ×4, M3x20 ×4, M3x25 ×2, M3x35 ×4, no length ×14.

**What other modules need to do**
- Log every screw with `screw_len` and `head_surface`.
- Point `pos` at the entry point on the outer surface.
- After rebuilding, run `python tools/screw_audit.py --access --strict`.

Files are in `C:\Users\a3162\Desktop\비행기\design\cad\`:
- `tools\screw_audit.py`
- `out\screw_audit.json`
- `out\img\tool-screw_map.png`

===== result 2  =====
I've applied A, B and C to the small parts. All screws in this module are now M3×12, the part is valid and fits 240³, and `horn_ail` is deleted. Running `python parts_small.py` from the cad folder passes: 1 part, valid closed single solid, fits 240³, inserts have enough wall, and no interference with the carbon arch reference at either the front or rear position.

**What I changed** (only in `C:\Users\a3162\Desktop\비행기\design\cad\parts_small.py`)

1. **`gear_foot` (×4, same part, PLA, 26×38.9×27.4, about 9.3 g each)**
   - The screw is now M3×12 instead of M3×16. It goes straight in along the leg normal, from the lower/inner face, through the slot and the Ø3.2 hole in the carbon strip, into an insert pressed in from the top face. The insert sits on a flat face, perpendicular to it, with at least 1.6 mm of wall around it.
   - Thicknesses: 7.5 mm from slot centre to the lower face, 9.0 mm from slot centre to the top face.
   - Screw fit: the head sits in a Ø6×3.2 counterbore, flush. About 4.4 mm of thread engages the insert. The screw tip stops 1.3 mm below the top face, so nothing pokes out.
   - Driver path: I added a check that sweeps a Ø8 cylinder 80 mm outward from the screw head and tests it against the foot itself, the mirrored foot, both carbon arches, and any part in the manifest whose bounding box is nearby. Nothing is in the way. The result is stored in the manifest under `meta.driver_path`.
2. **`horn_ail` deleted.** The current `parts_wing.py` makes an integral horn on `ail_R2`/`ail_L2`, so there are no inserts for this part to screw into. The STL, STEP and manifest entries were removed automatically.
3. **Screw records** now include id, position, axis, `screw_len`, `head_surface` and counterbore. `meta.screw_instances` lists all four positions in aircraft coordinates.
4. **Images** were renamed to `out/img/small_parts.png` and `small_gear_assembly.png`. I checked both and they look right. The old `tail_small_*.png` images are cleaned up.

**Screw table**

| Location | Position (x, y, z) | Axis (head → part) | Length | Head face |
|---|---|---|---|---|
| Front foot, R/L | (455, ±139.7, −123.6) | (0, ±0.495, 0.869) | M3×12 | lower/inner face of leg |
| Rear foot, R/L | (645, ±139.7, −123.6) | (0, ±0.495, 0.869) | M3×12 | lower/inner face of leg |

**Interfaces**
- **Carbon arch strip (20×2.5):** needs a Ø3.2 hole 22 mm from each leg end. The foot geometry comes from `K.gear` (track 325, zG −133, front leg 27.8°, rear leg 31.5°). If the fuselage agent moves the arch top height, the foot follows when rebuilt. The front and rear angles differ by 3.75°, so one shared part with a slot covering both angles still works.
- **Aileron horn:** depends on `parts_wing.py` keeping the integral horn. If the wing agent removes it, a screwed horn (M3×8 on a 6.5 mm base) would need to come back here, plus inserts in the aileron.

**Issues for others**
- The screw audit will warn "no matching insert on the axis" for the foot. The insert is installed from the opposite side to the screw (the screw threads into it from the slot side), and the audit only pairs inserts and screws that point the same way. The fit itself is fine, and the insert record carries `mate=gear_foot_screw`.
- `build_all.py` (not mine) still says "gear_foot M3×16" (line 593) and mentions horn_ail (line 602). The same line 593 also lists gear-mount screws as M3×25, which isn't one of the three allowed lengths. That belongs to the fuselage gear mounting.

===== result 3  =====
I wrote `tools/assembly_views.py`. It renders the four subassembly images (wing, fuselage, tail, nodes) without errors in about 10 seconds, and I opened each image to check it. The images are made from the current manifest and STLs, which still hold the previous revision's parts, so they need re-running after the other agents rebuild. The tool changes no CAD parts and no screws or interfaces.

**What it does**
- **Input:** it reads `out/manifest.json` and the STLs. It puts each STL back into aircraft coordinates by undoing the print rotation and checking the size against the part's recorded bounding box. If the size doesn't match, it uses the part's STEP file instead.
- **Screws:** it reads them the same way as the existing `tools/screw_audit.py` (the manifest plus any `out/hw/*.json` logs). It accepts `screw_len` or a "M3xNN" label, uses `axis` or `dir`, and takes `head_surface`.
- **Carbon tubes and bought parts:** these are drawn in dark grey and not exploded. Long tubes are cut off near the parts so a boom doesn't fill the picture.
- **Groups:** decided by part name: `wing_/ail_/servo_cover/horn_ail` are wing, `fus_/gear_` are fuselage, `tail_` is tail, `node_` is nodes. A part with `centre_body`/`cbody` in its name appears in both the fuselage and wing images. A module can override this by setting `meta.asm` on the part.
- **Explosion:** parts move apart within each cluster, so the left and right node blocks each explode on their own. Parts sitting inside another part (hatch, FC plate, firewall) are pushed out through the nearest face.
- **Each image has:**
  - a large exploded iso view;
  - two exploded orthographic views;
  - a part-by-screw-length table (M3x8 / x12 / x20 / length unknown);
  - Korean labels and a coordinate-axis marker.
- **Screw marks:** each screw is a dot coloured by length (8 green, 12 orange, 20 red, unknown or illegal purple). An 80 mm line runs outward from the head along the driver path, so a blocked approach is easy to see. The wing view is stacked vertically because the wing is long.
- **Options:** `--groups`, `--explode` (default 0.45, 0 shows it assembled), `--view AZ EL`, `--cell`, `--no-refs`, `--prefix`.

**Current output (old revision)**

| Group | Parts | Screws | Note |
|---|---|---|---|
| wing | 15 | 28 | 4 are M3x20; 24 have no recorded length |
| fuselage | 13 | 32 | 13 are x8, 1 is x12; 18 have no length |
| tail | 12 | 12 | none have a length |
| nodes | 6 | 10 | 8 are x8; 2 have no length |

Those purple "no length" screws are the old records, which lack `screw_len`; they will clear once the modules record screws by the new rule. The tool has no screw table of its own beyond this.

**Known limits**
- In the nodes image the small clamp caps sit partly hidden under the boom because they move only a little, and the legend overlaps the left block slightly.
- Labels can overlap in crowded orthographic views, such as the wing's top view.

Run it again after the rebuild with `python tools/assembly_views.py`. Meshes are cached in `out/cache/asm/*.npz` and refresh automatically when a source file's timestamp changes.

Files are in C:\Users\a3162\Desktop\비행기\design\cad:
- tools\assembly_views.py
- out\img\asm_wing.png
- out\img\asm_fuselage.png
- out\img\asm_tail.png
- out\img\asm_nodes.png
- out\asm_views.json — per image: parts with their explode offsets in mm, tubes shown, every screw (id, part, position, axis, length, head surface), and counts per length. It's meant as input for the assembly guide.

===== result 4  =====
I wrote `tools/mass_cg.py` and ran it on the current manifest, which is still the old build (LW-PLA skins, 4 screw lengths outside 8/12/20). The script works and drew its plot, but the numbers it reports are a problem: total mass is 4123 g against the 3300 g design, and the CG is too far aft to fix by moving the battery.

**What the tool does**
- **Printed parts (`out/manifest.json`):** uses each part's `est_mass_g` by default. A module can override this per part with `meta.mass_g`, or with `meta.rho_eff` for an effective density (e.g. foamed LW-PLA 0.6–0.8).
- **Part position:** the part's centre of volume from its STEP file (centre of surface for vase/single-wall parts), cached in `out/cache/mass_cg_centroids.json`. If there is no STEP file it uses the bounding-box centre.
- **Multiple copies of a part:** `meta.instances` gives the positions. The aileron horn and the 4 gear feet are placed from design values because they have no aircraft position.
- **Carbon:** STEP volume × 1.55 g/cm³ for each carbon reference, skipping the duplicate references listed in `build_all.py`.
- **Bought items:** `meta.mass_g` on the reference.
- **Everything not printed** (motors, ESCs, servos, FC, wiring, battery) comes from the computeDesign budget, minus the items the CAD already covers. A pusher aluminium X-mount (10 g, estimated) is added if no CAD reference exists for it.
- **Hardware:** screws are counted from the screw log, merging duplicate records of the same screw. Masses are 0.35 + 0.045·L g per screw, 0.45 g per insert and 0.64 g per magnet. An insert with no logged screw counts as an M3×12.
- **Battery bay:** taken from a fuselage part's `meta.battery_bay` = `{x1, x2, z_floor}` if one exists, otherwise from the old design values. The tool works out the battery x needed to hit the CG target and limits it to the bay.
- **CG target:** x 551, allowed range 540.3–573.2 (the aero limits combined with ±22.5 for hover).
- **Before/after comparison:** I saved the old-build result as `out/mass_cg_baseline.json` (LW-PLA era, 4123 g). Every run now prints the change against it; `--set-baseline` replaces it.
- **Warnings:** any printed part that isn't PLA, and parts that look stale (more than 30 min older than the rest of their group).
- **Options:** `--fast` (reuse cached centres only), `--drop-stale`, `--quiet`, `--no-png`. It respects `CAD_OUT`.

**Results on the old build**

| Group | g | x | z |
|---|---|---|---|
| Electronics, motors, servos (computeDesign) | 1212 | 598.5 | 60.3 |
| Fuselage | 541 | 453.9 | 3.2 |
| Battery | 506 | 129.7 | −30.4 |
| Carbon tubes, rods, plates (from CAD) | 487 | 720.3 | 60.5 |
| Wing | 487 | 586.2 | 83.2 |
| Node blocks | 349 | 576.7 | 75.1 |
| Tail | 304 | 1295.5 | 164.4 |
| Screws, inserts, magnets | 128 | 670.5 | 48.8 |
| Bought lift-motor mounts | 72 | 551 | 49.7 |
| Landing gear | 37 | 550 | −120.9 |

- **Total:** 4123 g, which is 823 g over the 3300 g design. Printed parts are 1718 g (LW 949 + PLA 769).
- **Screws in the old build:** 94 screws and 79 inserts. The length mix is M3×8 ×21, ×10 ×28, ×12 ×31, ×16 ×4, ×20 ×4, ×25 ×2, ×35 ×4, so the 10/16/25/35 lengths break the 3-length rule.
- **CG:** x 585.5, z 51.2, outside the allowed 540.3–573.2. Without the nose payload (the old design balanced it with 263 g at x 92), the battery would have to sit at x −151 to reach the target. That is impossible; the bay only allows centres from 129.7 to 173.3.
- **Single-material warning:** if every part kept its current shape and were simply printed in solid PLA, printed mass would rise from 1718 g to 2730 g (+1012 g). The thin single-wall PLA redesign has to win that back, or the aircraft gets heavier still.
- **CG fix needed:** pulling the CG forward needs about 12 mm × 4.1 kg ≈ 50 g·m of moment. Options are to make the parts aft of x 551 lighter, move the FC, ESCs or pusher ESC forward, lengthen the bay forward, or add nose ballast.

**What other modules need to do for this to work**
- Every printed part needs a STEP file in aircraft coordinates, so its centre can be computed.
- Log each screw as `kind:"screw"` with `screw_len`, and inserts as `kind:"insert"`. Log hatch magnets as `kind:"magnet"`; if none are logged the tool uses the design's 8 magnets.
- Use `meta.qty` plus `meta.instances` for parts printed more than once.
- Give bought references `meta.kind:"bought"` and `meta.mass_g`. The pusher X-mount will only be counted from CAD once it has a reference named `bought_push*` or `*xmount*`.
- The fuselage or centre-body part should set `meta.battery_bay` for the new flat battery floor.
- Remove obsolete manifest entries with `cadlib.remove_from_manifest`.

The before/after mass change can be reported once the revision is rebuilt; just rerun `python tools/mass_cg.py`.

Files are in `C:\Users\a3162\Desktop\비행기\design\cad`:
- `tools\mass_cg.py`
- `out\mass_cg.json`
- `out\mass_cg_baseline.json`
- `out\img\tool-mass_cg.png`

===== result 5  =====
The node blocks are rebuilt and pass every check in my module. One thing is still open: the wing module has to add the matching cut-outs in C3/C1 for my new inner joint. Until it does, the full assembly will show the inner tongues colliding with C3.

**File changed:** `C:\Users\a3162\Desktop\비행기\design\cad\parts_nodes.py`. I left `iface_wing_node.py` alone; the wing agent wrote it at 16:17 and I use its shapes as they are.

**What changed**
- **A, outer panel joint:** the old sideways M3×10 screws at the y 342 face are gone. Two tongues from `IF.node_tongues` stick out of that face into OR1 (x 562 and 604, y 342→355.5). Each has an insert at y 349.5, and an M3×8 goes straight up from OR1's lower pad.
- **A, joint to C3 (new):** the old M3×25 bolt through the centre spar is gone. It was the only thing stopping the node block sliding outward along y. I replaced it with two more tongues of the same iface shape on the inner face (`IF.tongue(g, x, 258, -1, anchor=False)`, x 562 and 604, y 258→244.5). Each has an insert at y 250.5, with an M3×8 from C3's lower pad. The centre spar is now held between the two node blocks' socket bottoms at y ±306.
- **D (dihedral 0):** the outer spar Ø10 and outer rear rod sockets are now horizontal. Socket depths are unchanged.
- **Boom clamp caps:** the screw spacing went from ±14.0 to ±14.2 so the wall between the boom bore and each insert is 2.0 mm. The bottom outer edges are rounded R3. I added a Ø6.4 well under each counterbore, because the boom ring was partly blocking the screw head and driver.
- **No protrusions:** the top of the node block has no holes or bumps any more, and every screw head sits recessed in a Ø6×3.2 counterbore. The boom clamps are the only thing outside the wing surface.
- **Weight (E):** two sealed hollow pockets inside each block, with 45° roofs so they print without supports. Each block went from 168.4 g to 132.9 g, which is 71 g lighter for the pair. Everything is regular PLA.
- **Removed code:** the old printed lift-mount and firewall code is deleted. The motor mounts are bought (kept as reference shapes) and the firewall comes from the fuselage module.

**Parts** (all valid closed solids, fit 240³, no interference with each other or the spar/boom references)

| Part | Print size (mm) | Mass |
|---|---|---|
| `node_block_R` / `_L` | 44.9 × 111 × 118 | 132.9 g each |
| `node_cap_front_R` / `_L`, `node_cap_rear_R` / `_L` | 25 × 37.4 × 13.8 | 3.0 g each |

**Screws:** all 16 are M3×8, head on the lower surface, driven straight up from below. All 16 have a clear 80 mm path for a Ø6 driver. The audit tool reports them all OK: they match their inserts with 5.2–6.0 mm thread engagement.

| Joint | Screw ids | Position (x, y, z) | Axis |
|---|---|---|---|
| OR1 → node block | `node_R-OR1-1`, `-2` | (562, ±349.5, 62.19), (604, ±349.5, 63.28) | ≈ +z (along the lower-skin normal) |
| C3 → node block | `node_R-C3-1`, `-2` | (562, ±250.5, 62.05), (604, ±250.5, 62.90) | ≈ +z |
| Cap → node block | `node_cap_{front,rear}_{i,o}_R/L` | x 538.75 / 621, y ±285.8 / ±314.2, z 44 | +z |

The left side is the mirror (`_L` ids, mating part C1 / OL1). I log the OR1 and C3 screws on the node block too, at the same positions the iface `screw_rec` gives, so the audit merges them with the wing module's records.

**Interfaces**
- **Outer panel:** I follow `iface_wing_node.py` exactly. OR1 needs `panel_pads` and `panel_cuts` from it.
- **C3 / C1 (the open item):** C3 needs, at x 562 and 604, `IF.pad(g, x, 258, -1, gap=0.5)`, `IF.envelope(g, x, 258, -1, gap=0.5)` and `IF.screw_cut(g, x, 258, -1)`; C1 is the mirror. The gap 0.5 matches the current notch clearance. I couldn't message the wing agent (no other agent was reachable), so this needs passing on.
- **Unchanged:** the node block outline, the notch C3 wraps around, the spar and rod positions, and the wire pass.

Images are in `C:\Users\a3162\Desktop\비행기\design\cad\out\img\` (`nodes_block.png`, `nodes_assembly.png`); I checked `nodes_block.png` and the tongues look right.

===== result 6  =====
The tail now uses only screws driven straight in from outside, and the old M3×35 and M3×16 are gone. All tail screws are M3×8 or M3×12, and every screw head sits in a counterbore at or below the surface. I only edited `parts_tail.py`. It builds, every check passes, and the screw audit passes all 12 tail screws with no warnings.

**Checks run in `main()` (results in `out/tail_check.json`):**
- **Parts:** all 12 are valid, closed, single solids and fit 240³. The largest print box is `tail_stab_R/L` at 135×236×14, and `tail_joint_R/L` is 59×30×172.
- **Interference:** none between any parts or bought items (boom, spars, rods).
- **Screwdriver path:** a Ø5.5 × 80 mm straight line from each screw head out to open air is clear for all 12.
- **Outer-surface check:** I added this to `parts_tail.py` (no shared tool). It compares each assembled part to the theoretical outer surface (stab airfoil, fin airfoil, boom fairing). Nothing sits more than 0.3 mm outside it. The only exceptions are the two control horns, on `tail_elev_C` and `tail_rudder`. They are counted separately and still stick out because they drive the surfaces.
- **Insert pockets:** all 6 have walls ≥ 1.6 mm. Hole Ø4.2 with a 1 mm chamfer, 6.7 mm deep and blind. Each sits in a solid pad or block, with a 0.4 mm relief on the mating face.

**What changed per joint:**
- **Stab C ↔ R/L:** no screws. R and L each have a 70 × 30 mm tongue (the airfoil shrunk 1.0 mm) that slides into a socket inside C, 0.15 mm clearance. The Ø10 spar and the wire channel pass through the tongue, so C is trapped between R and L. The old access windows on the underside and the M3×10 screws are removed.
- **Stab R ↔ fin:** 2 × M3×12 from the top into inserts in the fin top. The Ø8 fin spar into the stab socket keeps it aligned.
- **Fin ↔ joint:** the joint has a tongue rising inside the fin root, with a 0.8 mm fin skin around it. 2 × M3×8 go in from the outboard side face through pads moulded into the fin, into inserts in the tongue. The fin spar sits in a socket inside the tongue.
- **Joint ↔ boom:** the joint is now a smooth Ø30 sleeve over the boom end, tapering to Ø22 at the front with no step. A solid core goes inside the boom end. 2 × M3×8 from below go through the sleeve and the boom bottom wall into inserts in the core. The old keel under the joint is gone.
- **Printing:** the joint is printed standing on its rear end cap and the fin is printed root-down; all tongue and pad edges are 45° so neither needs support.
- **Material:** every part is now plain PLA (thin 0.45 mm walls). Fill factors and manifest entries are updated.

**Screw table (R shown; L is the mirror image):**

| id | position (x, y, z) | direction (head → part) | length | counterbore depth / reach into insert | head on |
|---|---|---|---|---|---|
| tail_stab_R>fin_R#1 | 1252, 300, 242.45 | (0, 0, −1) | M3×12 | 5.2 / 5.8 | top |
| tail_stab_R>fin_R#2 | 1292, 300, 243.17 | (0, 0, −1) | M3×12 | 6.64 / 5.8 | top |
| tail_fin_R>joint_R#1 | 1262, 306.85, 74 | (0, −1, 0) | M3×8 | 3.2 / 5.8 | outboard side |
| tail_fin_R>joint_R#2 | 1262, 306.78, 88 | (0, −1, 0) | M3×8 | 3.2 / 5.8 | outboard side |
| tail_joint_R>boom#1 | 1340, 300, 35 | (0, 0, +1) | M3×8 | 3.4 / 5.2 | bottom |
| tail_joint_R>boom#2 | 1356, 300, 35 | (0, 0, +1) | M3×8 | 3.4 / 5.2 | bottom |

Totals for the tail: M3×8 ×8 and M3×12 ×4. Each screw is logged with id, position, direction, `screw_len`, `head_surface`, `counterbore` and `reach`. Inserts are logged with `boss_d`.

**Mass:** the tail went from 304.1 g to 398.4 g (+94 g).
- Most of the increase is the joints: 37.7 g → 64.9 g each. The sleeve needs a 4.9 mm wall so the screw heads sit flush, and the joint now carries the boom core and the fin tongue.
- Moving the thin parts from LW-PLA to PLA adds about 20%: stab C 33.0 → 38.2 g, stab R/L 35.1 → 44.1 g, elevators 13.5–14.7 → 14.9–16.2 g, fins 29.5 → 34.6 g, rudders 12.4 → 13.5 g.
- This puts more weight at the tail, which matters for the CG.

**Interfaces for other modules and owners:**
- **Boom:** it still ends at x 1370, and the joint now covers x 1200–1372, up to Ø30. The boom needs two Ø3.5 holes in its bottom wall at x 1340 and 1356, drilled through the joint holes as a guide. It also needs one Ø5 wire hole in its top wall at x 1306; servo wires run inside the boom.
- **`build_all.py` (not mine to edit):** its tail assembly step (line 589) still describes M3×35, M3×10, M3×16 and the keel, so whoever owns it needs to update that text.
- **Images and files:**
  - I wrote `tail_iso.png`, `tail_under.png`, `tail_right.png`, `tail_parts.png` and `tail_sections.png`.
  - I deleted my old `tail_small_tail_*.png` images.
  - I left the older `tail_views.png`, `tail_corner_R.png` and `tail_iso_front.png`; they are stale.
  - Part, ref and hardware entries are updated in `manifest.json`.

Files are in C:\Users\a3162\Desktop\비행기\design\cad:
- parts_tail.py
- out\tail_check.json
- out\img\tail_sections.png

===== result 7  =====
I wrote `C:\Users\a3162\Desktop\비행기\design\cad\tools\driver_path_check.py` and ran it on the current outputs. It fails: 13 screws have a blocked driver path and 10 more have their heads inside a closed space, out of 84 screws in total. The wing and fuselage agents were rebuilding while I ran it, so the wing results changed between runs. The figures below are from the last full run, which used the new lap-joint wing records. I changed no CAD parts; this task was only the tool.

**What the tool checks**
- **Inputs:** every screw record in `out/manifest.json` (`hardware_detail` entries with kind `screw`), plus `out/hw/*.json`. It reuses the record loader in `tools/screw_audit.py`.
- **Assembly:** all parts and carbon/bought reference parts are loaded from their STEP files in aircraft coordinates, using the same duplicate-reference list as `build_all.py`. Parts in local coordinates (`meta.local_coords`, e.g. the control horn) are reported as skipped.
- **Driver path:** a Ø6 × 80 mm cylinder runs from the head outward along -axis, with a bounding-box prefilter. It is intersected with every other part. A screw is **BLOCKED** if the overlap is more than 0.5 mm³. The screw's own part is tested with Ø5.6, so touching the wall of its Ø6 counterbore does not count. If only the own part clips the head edge by less than 5 mm³, the status is **tight** (a warning, not a failure).
- **Records on an inner layer:** if the screw axis passes through a clearance hole in another part just outside the recorded position, the head is moved out to that part and the check repeats (up to 3 layers). This is how the old saddle-bolt records on the fuselage shell were resolved.
- **Outside surface:**
  - 26 rays go out in all directions from just outside the head. If fewer than 4 escape the assembly, the status is **INTERNAL**: the head is inside the fuselage or a narrow gap, so it is not on an outer surface.
  - The tool also measures how deep the head sits (warns if deeper than 3.7 mm). A screw with no counterbore whose head sits on the surface is flagged "카운터보어 없음 — 머리가 겉면 위로 돌출" (head sticks out). This connects to the no-protrusion request.
  - It also flags lengths other than 8/12/20 and a missing `head_surface`.
- **Outputs:** a table, `out/driver_path_check.json`, `out/img/tool-path_overview.png` (top/side/front views with each 80 mm path drawn) and `out/img/tool-path_blocked.png` (±6 mm section close-ups of the failing screws). I checked both images.
- **Options:** `--strict` (exit code 1 on failure), `--only fus_,wing_` (filter by part-name prefix), `--render-only` (redraw the images from the JSON), `--no-png`. A full run takes about 6–7 minutes.

**Results**
- **Clear (61):** all new wing joints (`stub-C3`, `wing528`, `wing714`, `node-OR1`, `node_*-C3/OR1`, all M3x8 from below), the node caps, servo covers, `tail_stab_L/R`, `tail_joint_L/R`, `gear_foot_screw`, and `fus_shell_s0#4`, `s1#4`, `s3#1/#2`.
- **BLOCKED (13):**
  - `tail_stab_C#1–4`: sideways screws at the split face. The stab's own skin blocks the path at 16 mm.
  - `fus_shell_s0#3`, `fus_shell_s1#1/#2`: fuselage segment flange screws. The shell blocks them at 66–77 mm, and `fus_bat_tray` also blocks `s0#3`.
  - `fus_shell_s2#6/#7`, `fus_shell_s3#5/#6`, `fus_gear_wedge_645#1/#2`: landing-gear bolts. The bought gear arch (`ref_gear_arch_front/rear`) has no hole modelled. Each record needs to sit on the arch's lower surface, or the arch reference needs holes.
- **INTERNAL (10):** `fus_shell_s0#1/#2`, `s1#3`, `s2#1–3`, `fus_firewall#1–4`. These heads are inside the fuselage, so they are not reachable from outside.
- **Head sticks out, no counterbore (8):**
  - `fus_shell_s3#7–10`: side screws for the firewall.
  - `fus_shell_s2#4/#5` and `s3#3/#4`: leftover saddle-bolt records that now point into empty space because `wing_C2` was removed. They should be deleted from the fuselage module under item F.
- **Records:** most fuselage and tail records still lack `screw_len` and `head_surface`, and many lengths are 10/16/35 rather than 8/12/20.

**Interfaces for the other modules**
- Record each screw with `HwLog.add("screw", pos, dir, screw_len=8|12|20, head_surface=..., counterbore=[6.0, 3.2], id=...)`.
- `pos` must be the head-side hole entry on the outer skin, or the counterbore floor. `dir` points from the head into the part.
- Screws are only accepted if they are put in from outside on an outer surface, so lap-joint screws must go in from the lower or side skin.

===== result 8  =====
I rebuilt the wing to meet A, B, C and I, and every wing part passes its checks. The `parts_wing.py` build runs clean: 14 printed parts, all valid single solids, all within 240 mm. The fuselage-side stub screws have no matching inserts yet, because the fuselage hasn't been rebuilt with its stub.

**Protrusions (the user's complaint):**
- The old screw pockets in the lower surface and the 4 wing-to-fuselage bolts (M3x20) and saddle are gone.
- Every joint now overlaps inside the skin: one part has two small tongues with M3 inserts, and the other part has a matching thickened pad on its lower skin.
- Every wing screw goes straight up from the lower surface, with its head sunk in a Ø6 x 3.2 counterbore, so nothing stands proud.
- The servo cover sits flush with the lower surface.
- The surface check (each part compared with the theoretical wing shape, limit 0.3 mm) passes on every part. The servo cover is the worst at 0.08 mm.
- **One feature still sticks out:** the aileron control horn on `ail_R2`/`ail_L2`, by 12 mm. It is part of the control linkage, not a fastener, so I allowed it in the check and left it external.

**Other changes:**
- **Wing root:** the old centre section C2 is removed; the fuselage's centre body now carries the wing stub. `wing_C3` (and its mirror C1) now runs from y 104.5 to 342. The stub has the tongues and inserts; C3 has the pads and the screw heads.
- **C3 to node block:** I added a joint because the node agent put two inner tongues on the node block (y 258 → 244.5). C3 now has matching pads and two more M3x8 screws there.
- **Screw lengths (B):** every wing screw is M3x8, including the servo cover (was M3x10). The screw audit shows 6.0 mm thread engagement for the wing joints and 6.6 mm for the cover, with no violations.
- **Other checks:**
  - **Clearance:** no overlap between neighbouring wing parts, or against the node and stub tongues.
  - **Driver access:** the line below each of the 28 screw records is clear for 80 mm against the wing parts.
  - **Node block:** the current node block geometry also shows zero overlap.
- **Dihedral 0 and PLA only (D, E):** spars, rear rod and aileron hinge are now straight. All parts are regular PLA, and the internal spar webs went from 1.2 to 0.9 mm.

**Mass change:** the wing goes from 486.7 g (LW-PLA, including C2) to **852.4 g** (all PLA), about +366 g. Most of that is the denser material (1.24 vs 0.60 g/cm³). Removing C2 saves about 55 g, and the new tongues and pads add about 4 g per screw.

| Part (R; L is the mirror) | Span y (mm) | Print height (mm) | Mass (g) |
|---|---|---|---|
| `wing_C3` / C1 | 104.5–342 | 237.5 | 95.3 |
| `wing_OR1` / OL1 | 342.5–528 | 199.0 | 93.7 |
| `wing_OR2` / OL2 | 528–714 | 199.5 | 112.9 |
| `wing_OR3` / OL3 | 714–900 | 186.0 | 80.5 |
| `ail_R1` / L1 | ailerons, 360–597 | 236.6 | 19.8 |
| `ail_R2` / L2 | ailerons, 597–837 | 239.6 | 20.3 |
| `servo_cover_R` / L | — | 4.6 | 3.7 |

**Screw table (all M3x8, head flush in the lower surface; left side is the mirror):**

| Joint | Screw location (x, y) | Head in | Insert in |
|---|---|---|---|
| Stub to C3 | (562, 112) and (604, 112) | C3 | fuselage centre body |
| Node block to C3 | x 562 / 604, y 250.5 | C3 | node block (inner tongues) |
| Node block to OR1 | x 562 / 604, y 349.5 | OR1 | node block (outer tongues) |
| OR1 to OR2 | x 562 / 604, y 535.5 | OR2 | OR1 |
| OR2 to OR3 | x 562 / 604, y 721.5 | OR3 | OR2 |
| Servo cover | 4 per side, at (563.5/608, 578/619) | cover | OR2 |

That makes 28 wing screws in total; the 4 stub-joint ones (2 per side) don't have their inserts built yet.

**Interfaces:**
- **`iface_wing_node.py`** (new, mine): the shared joint shape used by everyone, the tongue x positions (562 and 604), and the node-block functions. The nodes agent already imports it and uses the same screw ids.
- **`iface_wing_fus.py`**: I created it, then the fuselage agent took it over. Their stub face is at y 104.2 with a 0.3 mm gap, so C3 starts at 104.5. My code uses their version unchanged, and their centre body is 2 × (104.2 + 13.5) ≈ 235 mm wide.

Every screw is logged with id, position, axis, `screw_len`, `head_surface` and counterbore. I also changed the shared cover-fixing constants: cover bosses are now 4.6 mm tall (was 4.4).

Files are in `C:\Users\a3162\Desktop\비행기\design\cad`:
- `parts_wing.py`
- `iface_wing_node.py`
- `iface_wing_fus.py`
- `out\wing_report.json`
- `out\img\wing_overview.png`
- `out\img\wing_detail.png`
- `out\img\wing_sections.png`