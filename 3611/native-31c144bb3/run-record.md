# Native Desktop evidence — PR #3714 (closes #3611): top-bar space switcher title search

Lane id: `hk3611`. Every observation below comes from commands run and windows read during this session.
Screenshots are unedited `screencapture -x -l <CGWindowID>` captures of the native Tauri window. Each
`NN-*.tree.txt` beside a PNG is the accessibility tree (`orca computer get-app-state`) read at the same moment.

## Environment

| Item | Value |
| --- | --- |
| Run window (UTC) | 2027-01-02T00:42Z (Server start) – 2027-01-02T01:00Z (record written) |
| Machine | macOS 27.3.1 (build 26C91), `uname -m` = arm64, 16 GB |
| `git rev-parse HEAD` | `31c144bb3e94e6974c59f6539e2431c5cf845b84` |
| `git rev-parse HEAD:desktop` | `e1e117397ce830c8faf6ebd40304318fcf9c58ac` |
| `git status --porcelain` | empty (checked before the run and again at the end) |
| Tauri | tauri-cli 2.11.4; `tauri` crate 2.11.0 (Cargo.lock) |
| Rust | rustc 1.95.0 (59807616e 2026-04-14), cargo 1.95.0 |
| Node / pnpm | v22.22.3 / 11.24.0 (package.json `engines` asks for 24.14.1; Vite 8.3.7 ran fine) |
| Server | `powercontext` 1.6.5.dev93+g1b7026820.d20261231 from the worktree `.venv`; `api_contract_version` 1.6. `git diff --stat 1b7026820..HEAD -- src openapi` is empty, so the Server code is the same as HEAD. |
| Desktop binary | `$CARGO_TARGET_DIR/debug/powercontext-desktop` (shared target dir; hash in SHA256SUMS). `pnpm tauri dev` reported `Finished dev profile` and ran `target/debug/powercontext-desktop`; UI served by Vite from this worktree's `desktop/ui` at 127.0.0.1:1420. |

Launch (from `desktop/`; no other cargo/rustc running, memory free 67 % at start, 59 % at end):

```
export CARGO_TARGET_DIR=~/orca/workspaces/powercontext/hk-3611/desktop/src-tauri/target CARGO_BUILD_JOBS=4
pnpm tauri dev --config <evidence>/tmp/tauri-hk3611.json   # {"identifier":"com.powercontext.desktop.hk3611evidence"}
```

## Local Server

SQLite in a temporary directory under the evidence folder, loopback only, Access disabled, Dashboard disabled:

```
POWERCONTEXT_HOME=<evidence>/tmp/home
POWERCONTEXT_SERVER_DATABASE_KIND=sqlite
POWERCONTEXT_SERVER_DATABASE_URL=sqlite+aiosqlite:///<evidence>/tmp/home/powercontext.db
POWERCONTEXT_SERVER_ACCESS_MODE=disabled
POWERCONTEXT_SERVER_DASHBOARD_ENABLED=false
POWERCONTEXT_SERVER_LOGGING_ACCESS=true
POWERCONTEXT_SERVER_LOGGING_FORMAT=console
.venv/bin/powercontext server run --no-env-file --host 127.0.0.1 --port 55425
```

The first attempt with `sqlite:///…` was rejected at startup (`SQLite profile URL must use sqlite+aiosqlite`); the second started.

The Server's access log records operation names only, never paths or query strings. To capture method, path and
query, the Desktop connected through `logproxy.py` (included here). It is a stdlib loopback pass-through proxy on
127.0.0.1:56299 that forwards to 55425 and appends `<UTC> <METHOD> <path?query> -> <status>` per request.
Seeding and readback curls went directly to 55425, so the proxy log contains only Desktop traffic.

Desktop connection profile: **Connect an existing service** → name `Evidence local`, address
`http://127.0.0.1:56299`, authentication "Explicitly use an unauthenticated loopback server" → **Confirm and
connect**. Result: top bar `Evidence local` with "Connection available" and current space `Default`.

## Seed

The new database already contained one Scope, `Default` (`scp_7fqwjpgmavhft5n2pd9jgy34s9`). Commands:

```
for i in $(seq -w 1 57); do
  .venv/bin/powercontext --server-url http://127.0.0.1:55425 scope create \
    --title "Workspace $i" --summary "Evidence seed space $i" --idempotency-key "hk3611-seed-$i"
done        # 57 IDs printed, total 58 with Default
curl -s 'http://127.0.0.1:55425/v1/scopes?limit=50'                        # page 1: 50 items + next_cursor
curl -s -G http://127.0.0.1:55425/v1/scopes --data-urlencode cursor=<next_cursor> --data-urlencode limit=50
                                                                          # page 2: 8 items, next_cursor null
```

The Server orders by Scope ID. Based on that order, three Scopes were renamed so that one `Release Assistant` is on page 1
and one on page 2:

```
P=".venv/bin/powercontext --server-url http://127.0.0.1:55425"
$P scope update scp_2g0074hgvwnxj4kte788w7d7t7 --title "Release Assistant" --summary "Release Assistant (sorts on page 1)" --expected-version 1
$P scope update scp_7tr1cxvc50mcze36p2pg2hjbkx --title "Release Assistant" --summary "Release Assistant (sorts on page 2)" --expected-version 1
$P scope update scp_3kgxj4dv1nf3qsqh60xg24teqb --title "Support Desk" --summary "Starting current space" --expected-version 1
```

Output:

```
scp_2g0074hgvwnxj4kte788w7d7t7  Release Assistant (version 2)
scp_7tr1cxvc50mcze36p2pg2hjbkx  Release Assistant (version 2)
scp_3kgxj4dv1nf3qsqh60xg24teqb  Support Desk (version 2)
```

Check: `curl -s -G http://127.0.0.1:55425/v1/scopes --data-urlencode query=Release --data-urlencode query_field=title`
returned exactly `scp_2g0074hgvwnxj4kte788w7d7t7` and `scp_7tr1cxvc50mcze36p2pg2hjbkx`, `next_cursor: null`.

| Key space | ID | Unfiltered position |
| --- | --- | --- |
| Release Assistant (page 1) | `scp_2g0074hgvwnxj4kte788w7d7t7` | page 1, row 11 |
| Release Assistant (page 2) | `scp_7tr1cxvc50mcze36p2pg2hjbkx` | page 2, row 7 |
| Support Desk (start space) | `scp_3kgxj4dv1nf3qsqh60xg24teqb` | page 1, row 21 |

<details><summary>Full unfiltered order (page, row, ID, title at listing time, before the rename)</summary>

| Page | Row | ID | Title |
| --- | --- | --- | --- |
| 1 | 1 | `scp_03w81772an1fvw1h7ek59vtndt` | Workspace 11 |
| 1 | 2 | `scp_06ch2tje00fxp2q2kehmms5t0k` | Workspace 36 |
| 1 | 3 | `scp_06fhp8gm8kej0yg5kdpgemnvb7` | Workspace 13 |
| 1 | 4 | `scp_0btfz36hxz2s6251tkkwj5v9jp` | Workspace 41 |
| 1 | 5 | `scp_0q9009bjsxmrk81awsk1gmqgf4` | Workspace 43 |
| 1 | 6 | `scp_18zkrz4chqejps04kj8ftyxfgd` | Workspace 31 |
| 1 | 7 | `scp_1d26vphvwhnz4e8wedf2y4p8vy` | Workspace 28 |
| 1 | 8 | `scp_1zxpd03w2hhj8z77pp2fxvyekm` | Workspace 06 |
| 1 | 9 | `scp_20nvtpsyv7gw87djebgaaftn41` | Workspace 02 |
| 1 | 10 | `scp_240mwz616qpffepjftxf96cghb` | Workspace 15 |
| 1 | 11 | `scp_2g0074hgvwnxj4kte788w7d7t7` | Workspace 44 |
| 1 | 12 | `scp_2kt3kt846x2zeb803m6sg94wt3` | Workspace 46 |
| 1 | 13 | `scp_2n0xbzg3nh2f9b1qgxaefha762` | Workspace 40 |
| 1 | 14 | `scp_2s1ypf85pyntycsemp804mgpsp` | Workspace 26 |
| 1 | 15 | `scp_2t4k1p7fga76wzmymv4m121zs4` | Workspace 10 |
| 1 | 16 | `scp_2x1gbacv07cweje1jyse9yrb39` | Workspace 48 |
| 1 | 17 | `scp_2x4msqp7ba07e4vj1p59vbhsd2` | Workspace 33 |
| 1 | 18 | `scp_391m7xmye5r2dnz6dkx62w5r4c` | Workspace 35 |
| 1 | 19 | `scp_3g49nx17p9p03jbxkmj7rb8eq7` | Workspace 54 |
| 1 | 20 | `scp_3gvjzegf46028y9xkp71marwgz` | Workspace 04 |
| 1 | 21 | `scp_3kgxj4dv1nf3qsqh60xg24teqb` | Workspace 53 |
| 1 | 22 | `scp_3q0t67hnaskjnxewxncsnf67n8` | Workspace 08 |
| 1 | 23 | `scp_3rmttm97gcft60dg5zc7r8f3cq` | Workspace 34 |
| 1 | 24 | `scp_3v0bnf06x7rqsprz49bezrxgxk` | Workspace 05 |
| 1 | 25 | `scp_3vtdsagdqkrzng3rvsn47jy7d0` | Workspace 24 |
| 1 | 26 | `scp_40565bmag3fbt9frfx2gycs6t5` | Workspace 16 |
| 1 | 27 | `scp_46mvr71pq46jtb7x0ge77tpd2q` | Workspace 38 |
| 1 | 28 | `scp_495hxjs9qb5ztxk555arcx0rcz` | Workspace 37 |
| 1 | 29 | `scp_4969v1njcfa8vtz1jczs5zhhty` | Workspace 01 |
| 1 | 30 | `scp_4c4k9pacnvdwxrxmhp8cwew2a7` | Workspace 45 |
| 1 | 31 | `scp_4e6we0hvk8dyst28mbh47es1c8` | Workspace 14 |
| 1 | 32 | `scp_4pgx9fh12rcrxfs1xp2rng5j3h` | Workspace 27 |
| 1 | 33 | `scp_4rx3tpm26q97fvvkhf4jxvw4vs` | Workspace 39 |
| 1 | 34 | `scp_50kz0q1yrtye1wcbsj7gtvfrg6` | Workspace 49 |
| 1 | 35 | `scp_513dhz7ty5g7tktcwncsgcsvj4` | Workspace 50 |
| 1 | 36 | `scp_51gxqjw6rwp2gb9jnkfpt76hbd` | Workspace 57 |
| 1 | 37 | `scp_52k0a803k9xz976408hrk3gyak` | Workspace 12 |
| 1 | 38 | `scp_53wtwfecp4j17mtxp41grmgx5s` | Workspace 20 |
| 1 | 39 | `scp_5a98p1chvxje528e3vfvxtrpxb` | Workspace 22 |
| 1 | 40 | `scp_5b3xes9a84yt1krfmm6wkz69md` | Workspace 17 |
| 1 | 41 | `scp_5f0x35s9snst2jgrna48vbbdj8` | Workspace 55 |
| 1 | 42 | `scp_5fdrje15pqtxjmk4qq9xktdc6j` | Workspace 23 |
| 1 | 43 | `scp_5q22p6snxpj8p7amgp4ed1q093` | Workspace 47 |
| 1 | 44 | `scp_68ykqvnpjv09vn11a4ktvke298` | Workspace 52 |
| 1 | 45 | `scp_69t1akxeh6c793jgs3xyf2qd2g` | Workspace 18 |
| 1 | 46 | `scp_6azvd4tsxw3shs32bjst92zqvn` | Workspace 09 |
| 1 | 47 | `scp_6grftdwh40aaenremffha2kgsp` | Workspace 30 |
| 1 | 48 | `scp_7117w3z6s5ec87wnwvjdv6xcrs` | Workspace 42 |
| 1 | 49 | `scp_75x8zfbss8r4btj4jnmz5q8k92` | Workspace 32 |
| 1 | 50 | `scp_78fpcez56m5ase8tb4520p4m9e` | Workspace 03 |
| 2 | 1 | `scp_7d0j28egmcnegdj0yhez6x1a0w` | Workspace 07 |
| 2 | 2 | `scp_7fqwjpgmavhft5n2pd9jgy34s9` | Default |
| 2 | 3 | `scp_7k4jgrgz657qbjcvhczxpex3pt` | Workspace 19 |
| 2 | 4 | `scp_7nxzkk9x6t25rcv14qyn3d4sm8` | Workspace 51 |
| 2 | 5 | `scp_7sghex14bvdz7gc6rk87wee89p` | Workspace 21 |
| 2 | 6 | `scp_7sk8axpebqzfmbt3nt13kt43gr` | Workspace 25 |
| 2 | 7 | `scp_7tr1cxvc50mcze36p2pg2hjbkx` | Workspace 56 |
| 2 | 8 | `scp_7x353pkfjgk2fvbcrcye9c6ynh` | Workspace 29 |

</details>

Start state: in English, the switcher was opened by keyboard, `Support` was typed, and Enter was pressed on the single
match. The top bar then showed `Support Desk`, and Home showed Exact scope `scp_3kgxj4dv1nf3qsqh60xg24teqb`.

## How input was delivered

All switcher interaction used the keyboard: Tab to the `Current memory space` trigger, then Enter, typing in the
search box, ArrowDown, Enter and Esc. Orca cannot click the popup trigger in the background because it would open a
menu. **Load more spaces**, nav buttons, the Record memory form and the language list were driven through
accessibility presses.

Another application took key focus during Scenario 1. Each time, the Radix menu opened and then closed at once. The
proxy logged a fresh `GET /v1/scopes?limit=50` for each of those opens. To continue, the window was brought to the
front once with `orca computer click … --restore-window`, and everything after that was background input.

For the 中文 run, the accessibility focus report lagged one keypress behind on ArrowDown. The screenshot and the
selection request show which row was highlighted.

## Scenarios

### 1. Unfiltered list and Load more (English) — PASS

- Trigger focused (`pop up button Current memory space: Support Desk`) → Enter. Focus landed in `Search spaces by title`.
- 50 `menu item` rows with full IDs, current `Support Desk` checked (Value 1), followed by **Load more spaces**.
  Request: `GET /v1/scopes?limit=50`. Screenshot `01-en-switcher-first-page.png` / tree.
- **Load more spaces** → `GET /v1/scopes?limit=50&cursor=<opaque>`. The tree then had 58 rows with 58 distinct
  IDs, including `Default` and the page-2 `Release Assistant`. **Load more** disappeared, and focus moved to
  the first new row `Workspace 07 scp_7d0j28egmcnegdj0yhez6x1a0w` (page 2, row 1). Screenshot
  `02-en-switcher-after-load-more.png` / tree.

### 2. Title search (English) — PASS

- Esc, Enter on the trigger again, then typed `Release`.
- The **Matching spaces** group held exactly `Release Assistant scp_2g0074hgvwnxj4kte788w7d7t7` and
  `Release Assistant scp_7tr1cxvc50mcze36p2pg2hjbkx`. A separate **Current space** group held `Support Desk
  scp_3kgxj4dv1nf3qsqh60xg24teqb` (checked). Screenshot `03-en-search-release.png` / tree.
- Requests (from `requests.log`):
  `GET /v1/scopes?limit=50` (menu open), then `GET /v1/scopes?limit=50&query=Release&query_field=title -> 200`.
  Only one search request was sent for the query.

### 3. Keyboard selection of the page-2 space (English) — PASS

- From the search box: ArrowDown → `Release Assistant scp_2g0074…`, ArrowDown → `Release Assistant
  scp_7tr1cxvc50mcze36p2pg2hjbkx`, which is highlighted in `04-en-highlight-page2-release.png`. Then Enter.
- Request `GET /v1/scopes/scp_7tr1cxvc50mcze36p2pg2hjbkx -> 200`, then statistics.
- The top bar showed `Current memory space: Release Assistant`, Home showed Exact scope
  `scp_7tr1cxvc50mcze36p2pg2hjbkx`, and focus returned to the trigger. Screenshot `05-en-selected-page2-release.png` / tree.

### 4. Save a memory in the page-2 space and read it back — PASS

- **Memories** → **Record memory**. The dialog named Service `Evidence local`, address `http://127.0.0.1:56299/`
  and Current space `Release Assistant scp_7tr1cxvc50mcze36p2pg2hjbkx`. Typed `Release train leaves Friday`
  (`06-en-record-memory-dialog.png`) → **Save to current space**.
- Requests: `POST /v1/memory/remember -> 200`, `POST /v1/atomic-memory/list -> 200`,
  `GET /v1/scopes/scp_7tr1cxvc50mcze36p2pg2hjbkx/artifacts/atomic-memory/art_699ff5dabb8548da90c62c28f1a19f3c/revisions/1 -> 200`.
  Server log: `application.scope.completed operation="remember_memory" outcome="success" scope="scp_7tr1cxvc50mcze36p2pg2hjbkx"`.
- Desktop readback: "1 memory", row `Release train leaves Friday`, and Memory details showing content
  `Release train leaves Friday`, status In use (`07-en-memory-readback.png` / tree). The 中文 Memories page
  also showed "1 条记忆" with the same row (`12-zh-memories-page2-release.png` / tree).
- Server readback (direct HTTP to the Server, exact commands and output):

```
$ curl -s -X POST http://127.0.0.1:55425/v1/atomic-memory/list -H 'content-type: application/json' -d '{"scope_id":"scp_7tr1cxvc50mcze36p2pg2hjbkx"}'
{"items":[{"artifact":{"family":"atomic-memory","artifact_id":"art_699ff5dabb8548da90c62c28f1a19f3c","revision":1},"kind":"note","text":"Release train leaves Friday","state":"active","state_version":0,"merged_into_id":null}],"next_cursor":null}
$ curl -s -X POST http://127.0.0.1:55425/v1/atomic-memory/search -H 'content-type: application/json' -d '{"scope_id":"scp_7tr1cxvc50mcze36p2pg2hjbkx","query":"Release train leaves Friday"}'
{"mode":"text","hits":[{"memory":{"artifact":{"family":"atomic-memory","artifact_id":"art_699ff5dabb8548da90c62c28f1a19f3c","revision":1},"kind":"note","text":"Release train leaves Friday","state":"active","state_version":0,"merged_into_id":null},"score":0.01639344262295082,"matched_by":["text"]}]}
$ curl -s -X POST http://127.0.0.1:55425/v1/atomic-memory/list -H 'content-type: application/json' -d '{"scope_id":"scp_2g0074hgvwnxj4kte788w7d7t7"}'
{"items":[],"next_cursor":null}
$ curl -s -X POST http://127.0.0.1:55425/v1/atomic-memory/search -H 'content-type: application/json' -d '{"scope_id":"scp_2g0074hgvwnxj4kte788w7d7t7","query":"Release train leaves Friday"}'
{"mode":"text","hits":[]}
```

  The page-2 space (`scp_7tr1…`) holds the note. The page-1 `Release Assistant` (`scp_2g00…`) has zero
  memories and zero search hits for the text.

### 5. 中文: search and select by ID — PASS

- Settings → 语言 → 简体中文. 首页. Start space reset to `Support Desk` (search `Support`, Enter). The top bar showed
  `当前记忆空间: Support Desk`.
- Trigger → Enter: placeholder `按名称搜索空间`, 50 rows, **加载更多空间** (`08-zh-switcher-first-page.png` / tree).
- Typed `Release`. Group **匹配的空间** held both `Release Assistant` rows with full IDs. **当前空间** held
  `Support Desk scp_3kgxj4dv1nf3qsqh60xg24teqb`. Also shown: `按 ID 选择空间`, `重命名当前空间`, `创建记忆空间`
  (`09-zh-search-release.png` / tree).
  Requests: `GET /v1/scopes?limit=50`, `GET /v1/scopes?limit=50&query=Release&query_field=title -> 200`.
- ArrowDown ×2 highlighted `Release Assistant scp_7tr1cxvc50mcze36p2pg2hjbkx` (`10-zh-highlight-page2-release.png`),
  then Enter → `GET /v1/scopes/scp_7tr1cxvc50mcze36p2pg2hjbkx -> 200`. The top bar showed `当前记忆空间: Release
  Assistant`, with 精确空间 `scp_7tr1cxvc50mcze36p2pg2hjbkx` (`11-zh-selected-page2-release.png` / tree).

### 6. Esc with search text — PASS (English and 中文)

- English: current `Release Assistant` (page 2). Opened the switcher and typed `Support`. **Matching spaces**
  showed `Support Desk`, and **Current space** showed `Release Assistant scp_7tr1…`. Pressed Esc: the menu closed (no menu
  or search nodes in the tree), focus returned to `Current memory space: Release Assistant`, Exact scope stayed
  `scp_7tr1cxvc50mcze36p2pg2hjbkx`, and no request was sent after Esc.
- 中文: same steps from 记忆. After Esc the menu closed, focus went to `当前记忆空间: Release Assistant`, and no request followed.
- This matches the documented "Press `Esc` to close the menu without switching."

An earlier English Esc attempt was discarded because the Tab sequence started inside page content: Enter opened the
"Get setup prompt for MiniMax Code" dialog, and Esc closed it. No data was changed. The opener was then changed to press Tab until the
trigger itself reported focus.

## Cleanup

- Desktop app, Vite, proxy and Server stopped with SIGTERM.
- `~/Library/Application Support/com.powercontext.desktop.hk3611evidence` (profiles.json and profiles.lock) deleted. No
  matching `~/Library/Caches` or `~/Library/WebKit` entry was created. Pre-existing user profiles were not touched.
- The temporary Server home/SQLite database and raw logs under `tmp/` were deleted after `requests.log` was extracted.
- No files tracked by git were changed. Nothing was committed or pushed, and no external service was contacted.

## Not verified

- The packaged or installed application. This run used `tauri dev` (debug binary and Vite dev server).
- Authenticated (Bearer) connections, cursor expiry (`410`) and error or retry paths.
- Keyboard traversal of **Load more spaces**, which was pressed through accessibility.
- Page-1/page-2 stability of the unfiltered order while the menu is open, which the Server describes as deterministic identity order.
