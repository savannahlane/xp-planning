# XP ↔ AE alignment map

`index.html` is the XP and CSC coverage dashboard: a static page with no framework, no build step and
no network requests. Its layout is hand-written (`index.html`, `assets/dashboard.css`, `assets/dashboard.js`).
Its **data** is generated: the block between `/*DATA-BEGIN*/` and `/*DATA-END*/` is rewritten by
`scripts/embed_data.py`, so change the source files, never that block. The page carries **counts only**: no
customer names and no ARR. Account names and ARR live in `tiering/xp_map.json` (the pipeline's account payload), they
decide which territory an account belongs to, and they are never written to `index.html` or `assets/`.
`tests/test_data.py` fails if one reaches a served file.

```
index.html                      the dashboard (hand-written shell + generated, anonymous data block)
assets/                         dashboard.css, dashboard.js, the Granicus logo (approved file only)
data/
  territories.json              ← THE territory model (every book). Edit this to change a territory.
  ca_regions.csv                ← NorCal or SoCal for each California Local ENT account (blank = unassigned)
  csc_coverage.json             generated: CSC seats and accounts extracted from the CS doc
  csc_xp_joined.json            generated: XP accounts joined to CSC accounts (exact or normalized name only)
  join_review.csv               generated: every near-miss and unmatched row, both sides
  validation.json, validation.md  generated: the full report, with account names and ARR (not served)
  us_states.json                US outlines and borders (offline map)
reference/local_cs_se_alignment.html  the CS doc the CSC data is extracted from (source file, not edited)
scripts/                        build_all.py, extract_csc.py, join_csc_xp.py, validate_territories.py,
                                embed_data.py, check_contrast.py, common.py
tests/test_data.py              invariants on the generated data
local_pods.html                 every SE book with its XPs and CSCs (generated, separate page)
XP_AE_Rebalance_Model.xlsx      the book the growth tiers are built from
research/*.md                   market research the territory scores read
tiering/                        the XP-to-account pipeline (see below)
  xp_map.json                   ← the account payload (names, ARR, owners). Private: never served. Was inside index.html.
  account_overrides.csv, fy2027_pipeline.csv, ae_territories.csv, state_overlay.csv
  update_whole_team_map.py      ← group-level rules (AE groups, Local SMG, pods, caps); rewrites tiering/xp_map.json
  territory_hypothesis.py       ← reads data/territories.json and stamps book, mterr, mstat on each account
  build_tiering.py, update_ae_territories.py, update_workbook.py, build_local_pods.py
```

**Run it:** `python3 scripts/build_all.py`, then from the repo root `python3 -m http.server 8765` and open
`http://127.0.0.1:8765/`. Run `python3 -m unittest discover -s tests` and `python3 scripts/check_contrast.py`
after changes. Filter state lives in the address bar (`?book=ent&role=xp&scn=prop`), so a view can be shared.

**Deploy (Railway).** The `Dockerfile` at the root is what Railway builds. It copies only `index.html` and
`assets/` into the image and serves them on `$PORT`. Do not change it to copy the whole repo: `data/`, `tiering/`,
`reference/` and the workbook hold customer names and ARR, and the image must not contain them. The page makes no
other requests, so nothing else needs to be served. A Railway public domain is open to anyone with the URL.

---

## Where to make a change

| I want to… | Edit | Then run |
|---|---|---|
| Move one **Enterprise** account (State or Local ENT) to another XP | `account_overrides.csv` → `new_xp` (check the rules below first) | `update_whole_team_map.py` |
| Move a **whole AE group** to one XP | `AE_OWNER` in `update_whole_team_map.py` | `update_whole_team_map.py` |
| Move a **Local SMG** account | Not per account. Change the AE group's line in `LOCAL_SMG_DESTINATION`, or the named lists `SOUTHERN_CA_LOCAL_SMG` / `SE_MM_SOUTH_FL` | `update_whole_team_map.py` |
| Change an account's **segment** (Enterprise ↔ Local SMG) | `account_overrides.csv` → `new_segment` | `update_whole_team_map.py` |
| **Remove** an account from the map | `account_overrides.csv` → `remove` = `yes` (permanent; see gotchas) | `update_whole_team_map.py` |
| Change **NY/NJ state**, **Kentucky state** or **North Dakota** owner | `NY_NJ_STATE_XP`, `KY_STATE_XP` / `KY_COUNTABLE`, or the ND block in `apply_assignments` | `update_whole_team_map.py` |
| Change who holds Marcy's former **enterprise** book | `TATIANA_ENTERPRISE_AES` / `TATIANA_ENTERPRISE_ACCOUNTS` | `update_whole_team_map.py` |
| Add **pipeline** (new logo or expansion ARR) | `fy2027_pipeline.csv` | `update_whole_team_map.py` |
| Say someone **holds no book** (manager, departed) | `NO_BOOK` | `update_whole_team_map.py` |
| Change **book-size caps** | `ENTERPRISE_TARGET`, `ENTERPRISE_MAX`, `LOCAL_SMG_MAX` | `update_whole_team_map.py` |
| Change the **pod-aligned** view (seats, who sits in them) | `POD_ASSIGNED`, `REGION_SHAPE`, `pod_seat()` | `update_whole_team_map.py` |
| Change a **State, Local ENT or Federal territory** (states, name, notes) | `data/territories.json` | `scripts/build_all.py` |
| Place a **California** Local ENT account in NorCal or SoCal | `data/ca_regions.csv` (`region` = `NorCal` or `SoCal`) | `scripts/build_all.py` |
| Change a Local SMG territory or its seats | `data/territories.json` (`group`, `seats`) | `scripts/build_all.py` |
| Change which accounts count as SD or Edu | `EDU`, `SD` in `territory_hypothesis.py` | `scripts/build_all.py` |
| Load a new version of the **CS alignment doc** (CSC seats, managers, coverage) | Replace the file in `reference/` | `scripts/build_all.py` |
| Force a **CSC join** the exact-name rule missed | `data/join_overrides.csv` with columns `xp_account,csc_account` (see `data/join_review.csv` for candidates) | `scripts/build_all.py --from join` |
| Change an **AE's territory** (not shown on the dashboard; the script only checks that every AE has a row) | `ae_territories.csv` | `update_ae_territories.py` |
| Load a new version of the **Local CS capacity model** (CSC and SE per account) | Nothing by hand. Pass the model's HTML file | `build_local_pods.py --cs-doc <file>` |
| Refresh **local_pods.html** after the XP map changes | Nothing | `build_local_pods.py` |
| Change a **state's** purchasing access, IT signal, etc. | `state_overlay.csv` | `build_tiering.py` |
| Change **growth-tier weights** | `W_STATE_SIDE`, `W_LOCAL_SIDE`, bands, blend in `build_tiering.py` | `build_tiering.py` |

All scripts run from the project root, e.g. `python3 tiering/update_whole_team_map.py`.

---

## Why an override didn't stick: the order rules run in

`update_whole_team_map.py` applies these in order for every account. **A later step overwrites an
earlier one.** `account_overrides.csv` runs second, so almost everything below it can overrule it.

1. Nathan Williamson's accounts → Jr Wycinsky.
2. **`account_overrides.csv`** — segment change, then `new_xp`.
3. `AE_OWNER` — the whole AE group goes to its fixed XP.
4. Bill Anderson's Texas accounts → `BILL_ANDERSON_TEXAS_XP` (Paige).
5. NY and NJ **State** accounts → `NY_NJ_STATE_XP` (Taylor).
6. North Dakota → Carolina Prieto; sister agencies become allocated children.
7. Kentucky **State** → `KY_STATE_XP` (Andy); anything not in `KY_COUNTABLE` becomes an allocated child.
8. `remove = yes` rows are dropped.
9. New pipeline logos from `fy2027_pipeline.csv` are added.
10. **Every Local SMG account** is reassigned by `local_smg_destination()`. `new_xp` on a Local SMG account is always ignored.
11. Tatiana enterprise rule (`TATIANA_ENTERPRISE_AES`, `TATIANA_ENTERPRISE_ACCOUNTS`).
12. Validations. Any failure stops the run and nothing is written.

In practice, a `new_xp` override only works when the account is Enterprise **and** none of steps 3–7
or 11 apply to it. When one does, the script now prints:

```
OVERRIDES IGNORED (2): new_xp in account_overrides.csv was overruled. Change the named rule instead:
  Ocala, FL: asked for Natalia Sanchez, got Ricardo Castro — set by Local SMG cut (...)
```

Fix those by changing the named rule, or delete the override row since it does nothing.

---

## Recipes by account type

**State or Local ENT account, AE not in any group rule.** Add a row to `account_overrides.csv`:

```
account,new_xp,new_segment,remove,note
"Albuquerque, NM",Colleen Moran,,,Why it moved
```

The name must match the page exactly, including punctuation. Quote any name containing a comma.
(`Connecticut Public Utilities Regulatory Authority [PURA],` really does end in a comma.)

**An account whose AE is in `AE_OWNER`.** The override is ignored. Either move the whole group by
changing the `AE_OWNER` line, or remove the AE from `AE_OWNER` and then use overrides for each account.
Removing an AE from `AE_OWNER` also removes the check that keeps that group together.

**Local SMG account.** Destinations are set per AE group, not per account:

- Most groups: `LOCAL_SMG_DESTINATION["<AE>"] = "<XP>"`.
- California: Carlos keeps what he holds today plus North/Central; accounts named in
  `SOUTHERN_CA_LOCAL_SMG` go to Marcy. Add or remove names there.
- Florida Ter 4: names in `SE_MM_SOUTH_FL` go to Natalia; the rest go to Ricardo.
- Luke Mulvaney: Texas → Luis, everything else → Eduardo (inside `local_smg_destination()`).

A Local SMG XP must be in `LOCAL_SMG_XPS`, must end up with at least one account, stays under
`LOCAL_SMG_MAX` (30), and keeps complex accounts (more than 7 capabilities) at a third of the book or less.

**Moving an account between Enterprise and Local SMG.** Set `new_segment` to `State`, `Local ENT` or
`Local SMG`. Moving to Local SMG hands the account to the Local SMG cut (step 10). Its AE must have an
entry in `LOCAL_SMG_DESTINATION`, or the run fails with "No Local SMG destination for AE group".

**Statewide enterprise agreements (Kentucky COT, North Dakota ITD).** The parent is countable; sister
agencies ride along as allocated $0 children. To make a Kentucky agency count toward the book, add
it to `KY_COUNTABLE`. For North Dakota, edit `carolina_countable` in `apply_assignments`.

**New logo from pipeline.** Add a row to `fy2027_pipeline.csv` with `in_us_book = yes`, a `tier`,
and an `ae` who already has accounts on the map. The XP comes from `AE_OWNER` if the AE is in it,
Taylor for NY/NJ, otherwise the `xp` column. A name already on the map is treated as expansion:
`nnarr` is added to its proposed ARR and nothing else changes.

**Federal and DC.** Every federal account is in DC and sits on the Federal pod seat with Jr
Wycinsky. District of Columbia is a Paige hold in every view (`PAIGE_DC`).

**Pod-aligned view.** It ignores current and proposed owners completely. Accounts go to a seat by
state and segment (`pod_seat()`), and each seat has one XP in `POD_ASSIGNED`. Overrides do not
touch it. US-based XPs must be within one hour of every state on their seat (`US_XP_TZ`).
The seat count per region is fixed in `REGION_SHAPE`. California's three midmarket seats are North
(Carlos), LA/Orange (Marcy) and San Diego/Inland (open, the names in `SD_INLAND_CA_LOCAL_SMG`).
Holds in `pod_seat()` keep the same person across proposed and pod for Kent Hartsfield → Steffany
(Cook County and the Ohio group), Allegheny County → Halena (Philadelphia stays on the Ohio seat),
and Washington state agencies → Paige (with DC).

**Territory model.** `data/territories.json` is the single source of truth for every territory, and
the page and the Python pipeline both read it. A territory has an id, name, book (`state`, `local_ent`, `local_mm`, `federal`),
type (`geographic` or `named_accounts`), states, and notes. `territory_hypothesis.place()` puts each account in a territory:
a `named_accounts` territory with a `selector` (Ben's SAM overlay) takes its accounts out of the geographic territories of the same
book first. Otherwise the account goes to the one geographic territory in its book that lists its state. No match is `none`;
two matches is `ambiguous` and the account is **not** assigned (it shows in the Checks panel and as its own card). A territory that
lists a California `substate` needs `data/ca_regions.csv`; a blank region is `substate_unassigned`. Nothing guesses. A Local MM
account is first put in a group by name (`EDU`, `SD`, otherwise core) and then placed only among territories of that `group`.
`seats` is how many AEs work a territory; CA (6) and FL (4) are single-state SMG core territories shared by several AEs, and the
split of accounts between them is not modelled.
DC is Federal. `update_whole_team_map.py` calls `territory_hypothesis.assign()` and stamps `book`, `mterr`, `mstat` and `mcand`
on every row; it does not change `cur`, `newxp` or `podxp`.

**CSC coverage.** `scripts/extract_csc.py` reads the CS doc's `const D` and records each seat's CSC, manager and branch.
`scripts/join_csc_xp.py` joins accounts on same state and same normalized name, one to one. XP data stays authoritative for ARR
and segment. Close calls are never accepted; they go to `data/join_review.csv`. An account with no CS row counts as having no
CSC, and the page says how many there are. Current uses today's CSC; Proposed uses the CS model's seat.

**Sales pods page.** `local_pods.html` lists every SE book in the Local CS capacity model as a pod, with its XP or XPs
(today and proposed, from the XP map) and its CSC or CSCs. A book with no XP accounts says so. The books are today's sales
territories, not the 2027 ones: the ENT books mix State and Local ENT, and the 2027 territory counts (State 19, Local ENT 13,
SMG 33) have no shape yet, so nothing maps to them. An XP-map account joins a book on account name, or on state plus ARR to
the dollar. An account not on the CS roster joins the book of its AE when the AE's last name is an SE book (`SE_ALIASES`
covers two spellings). Otherwise it sits in a book named for its AE group. An account under $50K ARR that is not on the roster
shows the open Select seat for its segment; at $50K or more it shows "Not on the CS roster" and the script lists each one.
Run it after any change to the XP map or the CSV. To add State, add the same CS columns for State to the CSV.

---

## Salesforce: today's XP and CSC

Two Salesforce report exports set the page's **Current** view:

- *Account Team-Experience Partners*: each account's XP team member, segment, state and Account ID.
- *Acct Roster-For Updating Territories*: each account's CSC and CSC territory, by Account ID.

When there are new exports:

    pip install openpyxl     # once; only this step needs it
    python3 scripts/import_salesforce.py "<Account Team-Experience Partners.xlsx>" "<Acct Roster-For Updating Territories.xlsx>"
    python3 scripts/build_all.py

`import_salesforce.py` keeps only the accounts in the XP report, joined to the roster on Account ID, in `data/salesforce.json`
(names and ARR; never served). `sync_salesforce.py` (a `build_all.py` step) matches them to the model one to one, on name and
state (Federal on name only, because the model puts Federal in DC), and stamps `sfid`, `sfxp`, `sfcsc`, `sfcterr`, `sfseg` on
each matched row. Current XP is `sfxp` where present, else `cur`; Current CSC is `sfcsc` where present, else the CS doc's CSC
(`common.current_xp`, `common.current_csc`). The model's `cur`, `newxp`, AE, segment and ARR are not changed, and Proposed is
not changed. Every difference is in `data/salesforce_reconcile.md`: XP moves, segment differences, model accounts Salesforce
does not have, and Salesforce XP accounts the model does not have (these are not added, because the model has no AE for them).
`XP_ALIAS` in `sync_salesforce.py` maps Salesforce spellings to the model's (Andrew OBrien is Andy O'Brien).

## The 2027 territory plan (a guess)

State and Local SMG in `data/territories.json` are a guess written 2026-12-03 for review, not a plan the team supplied:
14 State AE territories plus the 5 State SAM seats from the account data (named accounts, by `person`), and Local SMG as
24 core, 7 SD and 2 Edu seats. Local ENT (13) and Federal are the team's. Every one of the 50 states has a territory in State,
Local ENT and each Local SMG group; `validate_territories.py` checks that and the seat counts (`every_state_has_a_territory`,
`headcount`), and so does `tests/test_data.py::TerritoryPlan`.

## Run order after a batch of edits

```
python3 tiering/build_tiering.py          # only if the workbook, overlay or weights changed
python3 tiering/update_workbook.py        # only if you want the xlsx refreshed too
python3 scripts/build_all.py              # assignments, CSC extract and join, validation, page data, local_pods.html
python3 tiering/update_ae_territories.py  # optional: checks every AE on the map has a row in ae_territories.csv
```

Read the console output. It lists every moved account, ignored overrides, book sizes against the
caps, and Local SMG loads per XP.

---

## Gotchas

- **Overrides are sticky.** The script edits `tiering/xp_map.json` in place and reads its own previous output
  next time. Deleting an override row does **not** put the account back. To reverse a move, change
  the row to name the XP you want now.
- **`remove = yes` is permanent** for the same reason. The account is gone from the page. To bring it
  back, restore `tiering/xp_map.json` from version control and re-run.
- **Pipeline rows are sticky too.** Removing one from `fy2027_pipeline.csv` leaves the logo or the
  `fy27` ARR on the page.
- **Keep a copy of `tiering/xp_map.json` before running.** A failed run writes nothing, but a successful run
  with a wrong rule overwrites the page.
- **Growth tiers come from the workbook, not the page.** Moving an account never changes its tier.
  The tier is a property of the account and state, rebuilt only by `build_tiering.py`.
- `ae_territories.csv` needs a row for every AE on the map. Adding a pipeline logo under a new AE
  name will make `update_ae_territories.py` fail until that row exists.

## Common errors

| Message | Meaning / fix |
|---|---|
| `Override accounts not found in the map` | Name in `account_overrides.csv` doesn't exactly match the page. Check punctuation and trailing commas. |
| `No Local SMG destination for AE group 'X'` | A Local SMG account's AE has no line in `LOCAL_SMG_DESTINATION`. Add one. |
| `Enterprise books above the 20-account maximum` | Someone's countable Enterprise book exceeds `ENTERPRISE_MAX`. Move accounts off, or raise the cap. |
| `Local SMG books above the 30-account cap` / `one-third complex-account ceiling` | Rebalance `LOCAL_SMG_DESTINATION` or the CA/FL lists. |
| `<XP> still has proposed accounts` | Someone in `NO_BOOK` was assigned an account, usually through an override or `AE_OWNER`. |
| `<AE> accounts not with <XP>` | An `AE_OWNER` group got split. Usually a later rule (NY/NJ, Kentucky, Tatiana) collided with it. |
| `Carolina Prieto has unexpected countable accounts` | Something outside Idaho/North Dakota landed on Carolina. Add it to `CAROLINA_BEYOND_ID_ND` if intentional. |
| `<XP> (TZ) is more than an hour from <state>` | Pod seat breaks the timezone rule. Fix `POD_ASSIGNED` or `pod_seat()`. |
| `AEs on the map with no row in ae_territories.csv` | Add the AE to `ae_territories.csv`. |
