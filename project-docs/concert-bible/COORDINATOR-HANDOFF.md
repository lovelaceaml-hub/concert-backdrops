# Healing Concert, Songs 1 to 9: coordinator handoff

Saved 2026-12-02 (about 22:50 UTC) when Anthony moved the coordinator chat from a cloud session to a local session on his Mac, to cut permission pop-ups and make it easier for the chats and the Concert Planner to work together.

The concert is December 6, 2026. Read [CONCERT-BIBLE.md](CONCERT-BIBLE.md) first: it holds the shared design rules every song follows.

## Anthony's standing directions for this work

- **A full-song film needs his approval, song by song (Anthony, 2026-12-02, about 23:20 UTC).** His words: "No song should be rendering a full song right now. The only one that I've approved is song three." Only Song 3 may render its full film. Every other song stays at stills, plans, design pages and short tests of a few seconds until he approves that song's film on the planner or in chat. This replaces the earlier rule that builders go straight from stills to the film.
- **Design work does not wait for him.** His earlier words: "I approve EVYERTHING. DONT WAIT FOR ME." His notes on the planner are relayed to builders as changes; they never block stills or plans.
- **Do not ask him to approve routine steps** or show him approval or trust prompts. Pick the higher quality option that finishes before December 5 and keep going. The one exception is starting a full-song film, above.
- **Quality bar (his Song 2 answers, applied to every song):** real 3D in Blender, expressions shown as lit words inside the 3D scene, three stills first and then the film, no flat 2D renders, nothing that looks cheap.
- **Nine different worlds.** No homes, houses, streets, villages or towns in any song. Spreading out to the whole world happens only in the shared ending, and in Song 9.
- 1080p60 until a film is approved; 4K60 only after his approval. No phone versions.
- No sung lyric text in Git. Lyrics may go in the private planner only.
- Cloud first for CPU work (GitHub Actions). GPU work may use his Mac (M1 Pro) under the project's load rules in the root AGENTS.md.
- Never write an em dash or en dash in anything he reads.

## The nine songs

| Song | World | Branch | PR | Builder session | State at handoff |
| --- | --- | --- | --- | --- | --- |
| 1 All You Stars of Zion | Deep space; stars gather into a carnation | `claude/s01-rich-v2` | [#138](https://github.com/lovelaceaml-hub/concert-backdrops/pull/138) | [s01](https://claude.ai/code/session_01DSHsMdQd9xPHoXeTxr3FkQ) | Plan and 3 stills on planner. 1080p60 film rendering in the cloud; some parts failed when the Blender download site refused runners (HTTP 403), fixed in 9488f63; failed parts to be rerun, then joined and delivered. |
| 2 The Rose | Moonlit rose garden | `claude/s02-rich-v2` | [#139](https://github.com/lovelaceaml-hub/concert-backdrops/pull/139) | [s02](https://claude.ai/code/session_01DSHsMcQcPLcvvhPGHjenju) | Plan and 3 real 3D stills on planner. A full-quality frame took about 10 minutes on one cloud machine; told to copy Song 5's route (about 8 to 16 denoised samples, 100 parallel parts), and to render 30 fps blended to 60 if 60 fps would take over 8 hours. Film starting. |
| 3 I Reminisce About Your Love | Lamp-lit keepsake table; letters fold into paper carnations and birds | `claude/s03-rich-v2` | [#149](https://github.com/lovelaceaml-hub/concert-backdrops/pull/149) | [s03](https://claude.ai/code/session_01DSHsMdhMyhpbTaRbVD3vFu) | Plan and 3 stills on planner. Film starting. |
| 4 I'm Sorry, Please Forgive Me | Rain on a still lake before dawn | `claude/s04-rich-v2` | [#147](https://github.com/lovelaceaml-hub/concert-backdrops/pull/147) | [s04](https://claude.ai/code/session_01DSHsMfwao2YWvhzPcxzSqx) | Plan and 3 lake stills on planner (no buildings). Film rendering (f6916fb). |
| 5 God Bless You! | Above the clouds at sunrise; blessings fall as glowing petals | `claude/s05-rich-v2` | [#142](https://github.com/lovelaceaml-hub/concert-backdrops/pull/142) | [s05](https://claude.ai/code/session_01DSHsMfUWNqi3S9YJvUa9LP) | Plan and first 3 stills on planner (a little washed out). Sun rays and lower exposure fixed in db3b84d. Film rendering on 100 cloud parts. This song's route (`tools/s05_3d/`, `.github/workflows/s05-3d.yml`) is the model for the others. |
| 6 Heavenly Mother Tells Us to Be Grains | Golden grain field in the morning; grains sprout into carnations | `claude/s06-rich-v2` | [#141](https://github.com/lovelaceaml-hub/concert-backdrops/pull/141) | [s06](https://claude.ai/code/session_01DSHsMfy3c3pPZjTCJN386V) | Plan on planner, no stills yet. Grain-field stills rendering in the cloud (b0a8901); film started on 100 parts with an optional 30 fps blended to 60 route (5b2ec14). Old village stills on the branch are to be replaced. |
| 7 May No One Ever Feel Lonely | Lanterns on a golden lake at dusk, gathering into a heart | `claude/s07-rich-v2` | [#145](https://github.com/lovelaceaml-hub/concert-backdrops/pull/145) | [s07](https://claude.ai/code/session_01DSHsMgX5gYbxPRKdd2QSrB) | Plan on planner, no stills yet. Cottage stills removed (0c98548); lantern lake stills and film coming from the cloud job. |
| 8 Out of Heaven, Favor From God | Mountain-top blossom tree at sunset, light pouring down | `claude/s08-rich-v2` | [#140](https://github.com/lovelaceaml-hub/concert-backdrops/pull/140) | [s08](https://claude.ai/code/session_01DSHsMedwsrcynuTKqVpArY) | Builder wrote the plan and 3 stills to the planner itself. Film run 46978167310 started (2bc61d0). |
| 9 Let's Save the World | The whole Earth in daylight from orbit, kind words circling as ribbons | `claude/s09-rich-v2` | [#143](https://github.com/lovelaceaml-hub/concert-backdrops/pull/143) | [s09](https://claude.ai/code/session_01DSHsMfNbvWB8ULJwguEPZR) | Builder wrote the plan and 3 stills to the planner. Told to render true 60 fps in two rounds (or 30 fps blended to 60 if over 8 hours). Film script pushed (53f04e7). |

**Update, 2026-12-02 about 23:20 UTC:** at Anthony's direction every full-song film run except Song 3's was cancelled (runs 46975911505, 46991851301, 46983949054, 46993548816, 46988083569, 46983053354, 46978167310, 46987634534, 46987078672), and each builder was told on its pull request not to start any full-song render until a coordinator comment says Anthony approved it. Song 3's true 60 fps film (run 46988607489) continues. Song 6's stills run (46986709915) continues. Song 7 was told to rerun its stills on their own. The film notes in the table above describe the state before this update.

The cloud account runs at most 40 Actions jobs at once across all songs, so approved films share those machines.

The builder pull requests stay open on purpose: the builders keep pushing stills and plans to them. Merge each one only after its approved film is delivered and checked.

## How the builders report

- Builders are cloud sessions. They cannot message the coordinator directly. After every upload or finished step they post a comment on their own pull request starting with `UPLOADED:` or similar. The automatic code reviewer (Codex) also comments on every commit; builders fix its findings themselves.
- The coordinator sends builders instructions with the session tools (send_message to the session ids above). Their pages are also open at the session links in the table.
- In a local session, check progress with `gh api "repos/lovelaceaml-hub/concert-backdrops/issues/<PR>/comments?per_page=100"` and `git log origin/claude/sNN-rich-v2`, or ask Claude to watch the nine pull requests on a schedule.
- Most builders could not reach the planner tools from their cloud sessions, so they push their plan JSON and stills to their branch and the coordinator loads them into the planner. Songs 8 and 9 wrote to the planner themselves.

## The Concert Planner

- Link: https://claude.ai/artifact/1SAvCedZLDEPTJzr1kChaj (artifact slug `0383b4ba-d953-4c4b-bd67-8541038a046c`; use the slug for edits and database writes).
- Each song has a **Plan** tab (`#p01` to `#p09`) and a **Sections and render** tab (`#r01` to `#r09`).
- Database layout:
  - `songplan/sNN`: a full plan written directly (Songs 8 and 9).
  - `songplanref/sNN`: `{url: "/_blob/<id>"}` pointing at an uploaded plan JSON asset. The page uses this when `songplan/sNN` is missing. Songs 1 to 7 use this. The same compact JSON files are saved in [planner/](planner/) (times only, no lyric text).
  - `sNN_render/now`: `{title, pct, text, updated, stills, sections, full}` for the render tab.
  - `sNN_choices/<id>`: Anthony's notes (`approval`, `whole`, `sec_<id>`, question ids), each `{choice, other, notes, t}`.
  - `sNN_findings/<id>`: `{text, section, state}`.
  - `sNN_requests/<id>`: `{text, section, created, state, reply}`; relay new ones to the builder, then write the reply.
  - `keep/now.ids`: asset ids the "Clear old files" button must keep. Add every new still and plan asset here (version 11 at handoff).
- **Concert bible tab** (`#bible`, added 2026-12-03 at Anthony's request: "put the bible into the concert planner as something that is editable"). Anthony edits the bible there, section by section or all at once.
  - `bible/now`: `{text, updated, by, repo_commit, repo_synced_at, repo_path}`. `text` is the whole of [CONCERT-BIBLE.md](CONCERT-BIBLE.md) as markdown.
  - `bible_assets/now`: `{map: {"references/...jpg": "/_blob/<id>"}}`, the planner file for each picture the bible shows (`![caption](path)`, path relative to CONCERT-BIBLE.md). Upload a new bible picture as an asset, add it here and to `keep/now`.
  - `bible_history/<id>`: `{text, saved, replaced, by}`, the text each save replaced (the tab's "Earlier versions" can bring one back).
  - Keeping the two copies the same, at every check: if `bible/now.updated` is later than `repo_synced_at`, Anthony edited it in the planner. Copy `text` into CONCERT-BIBLE.md exactly, merge it to main, then set `repo_commit` and `repo_synced_at` (equal to `updated`). If CONCERT-BIBLE.md changes in Git instead, write the new text to `bible/now` (with `ifVersion`), with `by: "Claude, from the repo (main)"` and `updated` and `repo_synced_at` set to the commit time. Tell the builders on their PRs when the bible changes. His planner edits win over older repo text.
- To load a builder's stills: `git show origin/claude/sNN-rich-v2:project-docs/concert-bible/songs/sNN/still-N.jpg`, upload the three images and the updated plan JSON as assets, set `songplanref/sNN` to the new JSON url, and add the ids to `keep/now`.

### Plan JSON asset ids at handoff

| Song | Plan asset | Stills |
| --- | --- | --- |
| 1 | 44e74da27827c5a12f37fe13d5ff2d73 | 30d23471..., 16a04a01..., a01933d6... |
| 2 | 1950e64f509cf4d8954514b18948ba98 | 8c67bf08..., 8b3c7394..., d8d07841... |
| 3 | ca9fbdebcb0522a6746f20a998393b64 | ebe54d08..., dcf651f9..., 8fe243fa... |
| 4 | b80d1d380d18bf4eb1db5be8f236ac53 | c779defa..., 9d2184f9..., 455a43e4... |
| 5 | 086706b45c09f92aa43eb0ae875bbbd2 | 00f24c46..., 22eca0b4..., 67e6c905... |
| 6 | 6f8c1e4ef373bd24730f8d32f367bb9a | none yet |
| 7 | 6ad42b8d308a4bf31c07cddc4edf5f10 | none yet |
| 8 | in `songplan/s08` | decd0cdb..., ed7cd29a..., 95ca8734... |
| 9 | in `songplan/s09` | 8b384fc7..., be0671bc..., bd8acb96... |

## Still to do

1. Put the Song 6 and Song 7 stills on the planner when they land, and check them against the quality bar and their world.
2. As each approved film finishes: check it, put it on the planner's render tab (`sNN_render/now`, `full` and `sections`), and send Anthony the file.
3. Add each song's audio and sung-line text to its plan (lines from the Drive `words.json`, planner only, never Git).
4. Relay Anthony's planner notes (`sNN_choices`, `sNN_requests`) to the builders as changes.
5. Keep checking that no builder is stuck, paused or waiting on a question; answer for Anthony with the higher-quality option.
6. Merge each builder pull request once its film is delivered and checked.

## Earlier scheduled check-ins

Two coordinator scheduled tasks exist and are both turned off (`trig_01YDfciuCuTHXwoZVs1jWTde`, `trig_01DMUah55zx1NGiKkjhVUnqp`). They are not needed.
