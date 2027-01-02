# Native Desktop evidence: PR #3714 (closes #3611), title search in the top-bar space switcher

Lane id: `hk3611r4`. Everything below comes from commands run and windows read in this session. Each screenshot is an
unedited `screencapture -x -l 11487` capture of the native Tauri window (CGWindowID 11487). Each `NN-*.tree.txt` next to a
PNG is the accessibility tree (`orca computer get-app-state`) read at the same moment.

## Environment

| Item | Value |
| --- | --- |
| Run window (UTC) | 2027-01-02T09:53:45Z (start) to 2027-01-02T10:05:16Z (last UI step done, processes stopped) |
| Machine | macOS 27.3.1 (build 26C91), `uname -m` = arm64 |
| `git rev-parse HEAD` | `fbc68a8f75763ef8e336a11235551b02c3f185d8` |
| `git rev-parse HEAD:desktop` | `9778479e4cfc19b26bdd16fd4111025a2f153bb1` |
| `git status --porcelain` | empty at the start, after the run and after cleanup |
| Tauri | tauri-cli 2.11.4; `tauri` crate 2.11.0 (desktop Cargo.lock) |
| Rust | rustc 1.95.0 (59807616e 2026-04-14), cargo 1.95.0 (f2d3ce0bd 2026-03-21), pinned by `desktop/rust-toolchain.toml` |
| Node / pnpm | v22.22.3 / 11.24.0 |
| Server | `powercontext` 1.6.5.dev93+g1b7026820.d20261231 from the worktree `.venv` |
| Desktop binary | `$CARGO_TARGET_DIR/debug/powercontext-desktop`, built from scratch in this run (`Finished dev profile … in 48.13s`, 416 units). Its SHA-256 is in `SHA256SUMS`. |

The build and run used the following commands from `desktop/`. Before starting, no other `cargo` or `rustc` was running and 68 % of memory was free; at the end 67 % was free.

```
export CARGO_TARGET_DIR=~/orca/workspaces/powercontext/hk-3611/desktop/src-tauri/target CARGO_BUILD_JOBS=4
pnpm tauri dev --config <evidence>/tmp/tauri-hk3611r4.json   # {"identifier":"com.powercontext.desktop.hk3611r4evidence"}
```

## Local Server

The Server used SQLite in a temporary directory under the evidence folder, listened on loopback only, and ran with Access and the Dashboard disabled:

```
POWERCONTEXT_HOME=<evidence>/tmp/home
POWERCONTEXT_SERVER_DATABASE_KIND=sqlite
POWERCONTEXT_SERVER_DATABASE_URL=sqlite+aiosqlite:///<evidence>/tmp/home/powercontext.db
POWERCONTEXT_SERVER_ACCESS_MODE=disabled
POWERCONTEXT_SERVER_DASHBOARD_ENABLED=false
POWERCONTEXT_SERVER_LOGGING_ACCESS=true
POWERCONTEXT_SERVER_LOGGING_FORMAT=console
.venv/bin/powercontext server run --no-env-file --host 127.0.0.1 --port 61081
```

The Desktop connected through `logproxy.py`, the same proxy script as the previous run, copied into this folder. It is a stdlib loopback pass-through proxy on
127.0.0.1:61082 that forwards to 61081 and appends `<UTC> <METHOD> <path?query> -> <status>` for each request. It was run as
`python3 -I logproxy.py 61082 61081 <evidence>/tmp/proxy.log`. Seeding and readback requests went straight to 61081, so the proxy log holds only
Desktop traffic. `requests.log` is that log verbatim, except that the `GET /v1/connection/identity` polling lines are
left out (99 of 144 lines) and `#` section markers show when each step began.

The Desktop connection profile was created with **Connect an existing service**, name `Evidence local`, address `http://127.0.0.1:61082`, and
authentication "Explicitly use an unauthenticated loopback server", then **Confirm and connect**. The top bar then showed
`Current service: Evidence local, Connection available` and current space `Default`.

## Seed

The new database already held one Scope, `Default` (`scp_6wjzw0kk2mkk3x90y1w36pendg`). These commands added the rest:

```
for i in $(seq -w 1 57); do
  .venv/bin/powercontext --server-url http://127.0.0.1:61081 scope create \
    --title "Workspace $i" --summary "Evidence seed space $i" --idempotency-key "hk3611r4-seed-$i"
done        # 57 IDs printed; 58 Scopes with Default
curl -s 'http://127.0.0.1:61081/v1/scopes?limit=50'                          # page 1: 50 items, next_cursor set
curl -s -G http://127.0.0.1:61081/v1/scopes --data-urlencode cursor=<next_cursor> --data-urlencode limit=50
                                                                            # page 2: 8 items, next_cursor null
```

The Server orders Scopes by ID. Using that order, three Scopes were renamed:

```
P=".venv/bin/powercontext --server-url http://127.0.0.1:61081"
$P scope update scp_1fex3qhyerpbmg8th9yf6jyxmt --title "Release Assistant" --summary "Release Assistant (sorts on page 1)" --expected-version 1
$P scope update scp_7rznffak994x3ka4xksjs9v059 --title "Release Assistant" --summary "Release Assistant (sorts on page 2)" --expected-version 1
$P scope update scp_2yw0yfhs3s5kzdaedmmkwa9fjw --title "Support Desk" --summary "Starting current space" --expected-version 1
```

Output:

```
scp_1fex3qhyerpbmg8th9yf6jyxmt  Release Assistant (version 2)
scp_7rznffak994x3ka4xksjs9v059  Release Assistant (version 2)
scp_2yw0yfhs3s5kzdaedmmkwa9fjw  Support Desk (version 2)
```

To check the seed, `curl -s -G http://127.0.0.1:61081/v1/scopes --data-urlencode query=Release --data-urlencode query_field=title` was run. It
returned exactly `scp_1fex3qhyerpbmg8th9yf6jyxmt` and `scp_7rznffak994x3ka4xksjs9v059`, with `next_cursor` null.

| Key space | ID | Unfiltered position |
| --- | --- | --- |
| Release Assistant (page 1) | `scp_1fex3qhyerpbmg8th9yf6jyxmt` | page 1, row 11 (was `Workspace 25`) |
| Release Assistant (page 2) | `scp_7rznffak994x3ka4xksjs9v059` | page 2, row 6 (was `Workspace 50`) |
| Support Desk (start space) | `scp_2yw0yfhs3s5kzdaedmmkwa9fjw` | page 1, row 21 (was `Workspace 18`) |
| Default | `scp_6wjzw0kk2mkk3x90y1w36pendg` | page 1, row 47 |

Page 2 rows 1–8 were `scp_7gx8kbvv1jzk3kjg9ttqtcxjnn` (Workspace 37), `scp_7jmvxyzmy9pdp0fzf0ws1rch6f`,
`scp_7q6j28x38v98t8qa75nh5xx0x0`, `scp_7rf5pc145422f5pstvq6t9w2yj`, `scp_7rqfvta1a8p3fgej6fbx8g2bw5`,
`scp_7rznffak994x3ka4xksjs9v059` (Release Assistant), `scp_7z5vjmre5zkbvvn741cnjbwr3x` and `scp_7zvns9vwsgdfjz5sn9rap29ztj`.

Scenarios 1–6 ran against these 58 Scopes. One more Scope was created only **after** scenario 6, for the IME check:
`scope create --title "项目发布助手" --summary "IME check space" --idempotency-key "hk3611r4-seed-ime"` →
`scp_6ste1jsbemggy4x6p3eh4c89bn`, the only title match for `发布`. It ended up unused; scenario 7 explains why.

The start state was set up in English: the switcher was opened by keyboard, `Support` was typed, and Enter was pressed on the single
match. The top bar then showed `Current memory space: Support Desk`, and Home showed Exact scope `scp_2yw0yfhs3s5kzdaedmmkwa9fjw`.

## Input delivery

Every action was background input through `orca computer`. The window was never brought forward, and `--restore-window` was not
used. Inside the switcher, input was keyboard only: Tab until the focus report named the `Current memory space` trigger, then Enter, typing,
ArrowUp/ArrowDown, Enter and Esc. **Load more spaces** was also reached and pressed by keyboard. Navigation buttons,
the Record memory form and the Language list were driven with accessibility presses.

## Scenarios

### 1. Unfiltered list and Load more (English): PASS

- The trigger had focus (`pop up button Current memory space: Support Desk`), and Enter moved focus to `Search spaces by title`.
- The menu showed 50 `menu item` rows with full IDs, with the current `Support Desk` checked (`Value: 1`), followed by **Load more spaces**.
  Request: `GET /v1/scopes?limit=50`. Evidence: `01-en-switcher-first-page.png` and its tree file.
- From the search box, ArrowUp ×4 cycled through the controls (Create memory space → Select space by ID → Load more spaces). The focus report
  lagged by one key, and a fresh read confirmed `menu item Load more spaces`. Enter then sent
  `GET /v1/scopes?limit=50&cursor=<opaque> -> 200`. The menu then had 58 rows with 58 distinct IDs, including `Default` and both
  `Release Assistant` rows. **Load more** was gone, and focus moved to the first new row,
  `Workspace 37 scp_7gx8kbvv1jzk3kjg9ttqtcxjnn` (page 2, row 1). Evidence: `02-en-switcher-after-load-more.png` and its tree file.

### 2. Title search (English): PASS

- Pressing Esc closed the menu. Enter on the trigger opened it again, and `Release` was typed.
- The group **Matching spaces** held exactly `Release Assistant scp_1fex3qhyerpbmg8th9yf6jyxmt` and
  `Release Assistant scp_7rznffak994x3ka4xksjs9v059`. A separate group, **Current space**, held `Support Desk
  scp_2yw0yfhs3s5kzdaedmmkwa9fjw` (checked). Evidence: `03-en-search-release.png` and its tree file.
- The requests in `requests.log` were:
  `2027-01-02T09:59:35Z GET /v1/scopes?limit=50 -> 200` (menu open) and
  `2027-01-02T09:59:36Z GET /v1/scopes?limit=50&query=Release&query_field=title -> 200`. The Desktop sent one search request for the query.

### 3. Keyboard selection of the page-2 space (English): PASS

- From the search box, ArrowDown ×2 gave focus to `menu item Release Assistant scp_7rznffak994x3ka4xksjs9v059`, as shown in
  `04-en-highlight-page2-release.png` and its tree file. Enter followed.
- Requests: `GET /v1/scopes/scp_7rznffak994x3ka4xksjs9v059 -> 200`, then `POST /v1/stats`.
- The top bar showed `Current memory space: Release Assistant`, Home showed Exact scope `scp_7rznffak994x3ka4xksjs9v059`, and
  focus returned to the trigger. Evidence: `05-en-selected-page2-release.png` and its tree file.

### 4. Save a memory in the page-2 space and read it back: PASS

- **Memories** → **Record memory**. The dialog named Service `Evidence local`, address `http://127.0.0.1:61082/` and
  Current space `Release Assistant scp_7rznffak994x3ka4xksjs9v059`. `Release train leaves Friday` was typed
  (`06-en-record-memory-dialog.png`), then **Save to current space** was pressed.
- Requests: `POST /v1/memory/remember -> 200`, `POST /v1/atomic-memory/list -> 200`, and
  `GET /v1/scopes/scp_7rznffak994x3ka4xksjs9v059/artifacts/atomic-memory/art_f1effd01a62341f287f6338637ee7f30/revisions/1 -> 200`.
  The Server log recorded `application.scope.completed" operation="remember_memory" outcome="success" … scope="scp_7rznffak994x3ka4xksjs9v059"`.
- In the Desktop, the page showed "1 memory" and the row `Release train leaves Friday`. Memory details showed content
  `Release train leaves Friday` with status In use (`07-en-memory-readback.png` and its tree file). In 中文, the 记忆 page showed
  "1 条记忆" with the same row (`14-zh-memories-page2-release.png` and its tree file).
- Server readback used direct HTTP to the Server. Exact commands and output:

```
$ curl -s -X POST http://127.0.0.1:61081/v1/atomic-memory/list -H 'content-type: application/json' -d '{"scope_id":"scp_7rznffak994x3ka4xksjs9v059"}'
{"items":[{"artifact":{"family":"atomic-memory","artifact_id":"art_f1effd01a62341f287f6338637ee7f30","revision":1},"kind":"note","text":"Release train leaves Friday","state":"active","state_version":0,"merged_into_id":null}],"next_cursor":null}
$ curl -s -X POST http://127.0.0.1:61081/v1/atomic-memory/search -H 'content-type: application/json' -d '{"scope_id":"scp_7rznffak994x3ka4xksjs9v059","query":"Release train leaves Friday"}'
{"mode":"text","hits":[{"memory":{"artifact":{"family":"atomic-memory","artifact_id":"art_f1effd01a62341f287f6338637ee7f30","revision":1},"kind":"note","text":"Release train leaves Friday","state":"active","state_version":0,"merged_into_id":null},"score":0.01639344262295082,"matched_by":["text"]}]}
$ curl -s -X POST http://127.0.0.1:61081/v1/atomic-memory/list -H 'content-type: application/json' -d '{"scope_id":"scp_1fex3qhyerpbmg8th9yf6jyxmt"}'
{"items":[],"next_cursor":null}
$ curl -s -X POST http://127.0.0.1:61081/v1/atomic-memory/search -H 'content-type: application/json' -d '{"scope_id":"scp_1fex3qhyerpbmg8th9yf6jyxmt","query":"Release train leaves Friday"}'
{"mode":"text","hits":[]}
```

  The note is in the page-2 space (`scp_7rzn…`). The page-1 `Release Assistant` (`scp_1fex…`) has zero memories and
  zero search hits for the text.

### 5. 中文: search and select by ID: PASS

- The language was switched with Settings → 语言 → 简体中文. From 首页, the start space was reset to `Support Desk` (search `Support`, then Enter); the top bar
  showed `当前记忆空间: Support Desk`.
- Enter on the trigger showed the placeholder `按名称搜索空间`, 50 rows with `Support Desk` checked, and **加载更多空间**
  (`10-zh-switcher-first-page.png` and its tree file).
- `Release` was typed. Group **匹配的空间** held both `Release Assistant` rows with full IDs, and group **当前空间** held
  `Support Desk scp_2yw0yfhs3s5kzdaedmmkwa9fjw` (checked). The actions `按 ID 选择空间`, `重命名当前空间` and `创建记忆空间` were also shown
  (`11-zh-search-release.png` and its tree file). Requests: `GET /v1/scopes?limit=50` and
  `GET /v1/scopes?limit=50&query=Release&query_field=title -> 200`.
- ArrowDown ×2 gave focus to `Release Assistant scp_7rznffak994x3ka4xksjs9v059` (`12-zh-highlight-page2-release.png`), and Enter
  sent `GET /v1/scopes/scp_7rznffak994x3ka4xksjs9v059 -> 200`. The top bar showed `当前记忆空间: Release Assistant`, and 精确空间
  showed `scp_7rznffak994x3ka4xksjs9v059` (`13-zh-selected-page2-release.png` and its tree file).

### 6. Esc with text in the search box: PASS (English and 中文)

- English (current space `Release Assistant`, page 2): the switcher was opened and `Support` typed. **Matching spaces** showed `Support Desk
  scp_2yw0…`, and **Current space** showed `Release Assistant scp_7rzn…` (`08-en-esc-before.png` and its tree file). After Esc the tree had no
  `menu` nodes, focus was on `Current memory space: Release Assistant`, and the space was unchanged (`09-en-esc-after.png` and its tree file).
  No request followed the Esc: the log was checked at 10:00:53Z, and the last line was still the 10:00:39Z search.
- 中文: the same steps from 记忆 (`15-zh-esc-before.png`, `16-zh-esc-after.png` and their tree files). After Esc the menu was closed, focus was on
  `当前记忆空间: Release Assistant`, and no request followed (the log was checked 6 s later).
- This matches the documented behavior in `docs/en/development/desktop-interface.md`: "Press `Esc` to close the menu without switching."

### 7. IME confirmation Enter (中文 UI): PASS, with the notes below

**Input source.** `defaults read com.apple.HIToolbox AppleEnabledInputSources` lists Apple Pinyin
(`com.apple.inputmethod.SCIM.ITABC`) among the enabled sources. A read-only Carbon query (`TISCopyCurrentKeyboardInputSource`)
showed that the input source **already selected** on this Mac was `com.tencent.inputmethod.wetype.pinyin` (WeType Pinyin). That
is also what `AppleSelectedInputSources` shows. The test used this already-selected IME. No input source was added, selected
or changed, no IME mode was toggled, and no system setting was touched. The selected source was the same at the end.

**Background key presses reach the IME.** `orca computer press-key` with the letter keys f, a, b, u in the search box produced
the marked text `fa'bu`, underlined, with WeType's syllable separator (`17-zh-ime-probe-composing.png` and its tree file). The Desktop also searched
the marked text, as `GET /v1/scopes?limit=50&query=fa%27bu&query_field=title`. Esc then closed the menu with no switch.

**Why `项目发布助手` was not used.** WeType's marked text is pinyin letters, and Enter commits those letters, not Chinese
characters. Getting `发布` needs Space or a candidate-number key, which is not an Enter confirmation. A composition that Enter
confirms therefore has to be a letter run that matches a title. The Server's title search turned out to be case-sensitive:
`query=support` returned `{"items":[],"next_cursor":null}`, and `query=upport` returned only `Support Desk`. A composed `support`
(request `query=support`) showed `没有匹配的空间`. That attempt's screenshot was not kept, and Esc closed the menu with no switch.

**Steps.** The current space was `Release Assistant`, page 2.

1. Enter on the trigger opened the search box. The letter keys u, p, p, o, r, t were sent through WeType. The field showed the marked
   text `upport`, underlined and unsegmented, and **exactly one** match: `Support Desk scp_2yw0yfhs3s5kzdaedmmkwa9fjw`.
   The current `Release Assistant` appeared under 当前空间 (`18-zh-ime-composing-single-match.png` and its tree file). Request:
   `GET /v1/scopes?limit=50&query=upport&query_field=title -> 200`.
2. **First Enter.** The underline disappeared, so the composition was committed. The picker **stayed open**, the value was still `upport`,
   the single match was still listed, and focus stayed in the search box. The only request was a repeat of the same search,
   `2027-01-02T10:04:01Z GET /v1/scopes?limit=50&query=upport&query_field=title -> 200`. There was no `GET /v1/scopes/{id}` and
   **no switch** (`19-zh-ime-after-confirm-enter.png` and its tree file).
3. **Second Enter.** It selected the single match: `2027-01-02T10:04:16Z GET /v1/scopes/scp_2yw0yfhs3s5kzdaedmmkwa9fjw -> 200`.
   The top bar showed `当前记忆空间: Support Desk` (`20-zh-ime-second-enter-selected.png` and its tree file). 首页 showed 精确空间
   `scp_2yw0yfhs3s5kzdaedmmkwa9fjw` (`21-zh-ime-selected-home.png` and its tree file).

Limits:
- The native WebKit key events (keyCode, `isComposing`) were not instrumented. The observation is the visible outcome: with one match
  showing, the Enter that committed the composition did not select, and the next Enter did.
- This is the new tree only. The old tree was not rebuilt to show that it would have selected on the first Enter.
- The check used WeType Pinyin, the IME already selected. Apple Pinyin is enabled but was not selected, because selecting it would change the user's
  input source.
- This run did not run the vitest regression test.

## Cleanup

- The Desktop app (SIGTERM), `tauri dev`, pnpm, Vite, the proxy and the Server were all stopped. Afterwards `pgrep` found no desktop, tauri, vite,
  proxy, Server, cargo or rustc process.
- `~/Library/Application Support/com.powercontext.desktop.hk3611r4evidence` (profiles.json and profiles.lock) was deleted.
  This run created no identifier-named `~/Library/Caches` or `~/Library/WebKit` entry. The directories
  `~/Library/Caches/PowerContext Desktop` and `~/Library/WebKit/PowerContext Desktop` are named after the product. They were created
  2026-12-31, before this run, and the dev WebView uses them too, so they were not deleted. The interface language was set
  back to 简体中文, the value at launch.
- The temporary Server home, SQLite database, raw logs and scratch files under `tmp/` were deleted after `requests.log` and this
  record were written.
- `desktop/src-tauri/target` was deleted after the binary hash was computed.
- No files tracked by git were changed, nothing was committed or pushed, and no external service was contacted.

## Not verified

- The packaged or installed app. This run used `tauri dev`, which runs the debug binary and the Vite dev server.
- Authenticated (Bearer) connections, cursor expiry (`410`), and error or retry paths.
- An IME whose composition Enter commits Chinese characters (for example Zhuyin or Japanese). A Chinese-title query committed
  through an IME was also not tried.
