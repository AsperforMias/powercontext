# Native Desktop evidence: PR #3711 (closes #1899), explicit retry for failed memory searches and exact revision reads

Lane id: `hk1899`. Everything below comes from commands I ran and windows I read during this session. The
screenshots are unedited `screencapture -x -l 10450` captures of the native Tauri window (CGWindowID 10450). UI
state quoted below comes from the accessibility tree (`orca computer get-app-state`), read at the moment described.

## Result summary

| # | Scenario | Language | Result |
| --- | --- | --- | --- |
| 0 | Search with the Server process **stopped** (SIGTERM, connection refused) | English | Observed (not PASS/FAIL): the connection-level recovery page appears instead of **Retry search**. See "Finding" |
| 1 | Search `Friday` while the Server is unavailable → error + **Retry search** | English | PASS |
| 2 | **Retry search** while still unavailable → fails again, **Retry search** still offered | English | PASS |
| 3 | Server restored, **Retry search** clicked several times quickly → results, exactly one search request | English | PASS (two bursts: 3a, 3b) |
| 4 | Open older exact revision 3 while unavailable → **Retry memory read** | English | PASS |
| 5 | Server restored, **Retry memory read** → revision 3 text, not revision 4 | English | PASS |
| 1-zh | Search `cancelled` while unavailable → 请求超时。 + **重试搜索** | 中文 | PASS |
| 3-zh | Restored, **重试搜索** clicked 5 times quickly → results, exactly one search request | 中文 | PASS |
| 4-zh | Open older exact revision 4 (head is 5) while unavailable → **重试读取记忆** | 中文 | PASS |
| 5-zh | Restored, **重试读取记忆** → revision 4 text, not revision 5 | 中文 | PASS |

## Environment

| Item | Value |
| --- | --- |
| Run window (UTC) | 2027-01-02T01:11Z (Server start) to 2027-01-02T01:25Z (teardown) |
| Machine | macOS 27.3.1 (build 26C91), `uname -m` = arm64 |
| `git rev-parse HEAD` | `2cdd5b70342b1fc78af6f06341467e277be78d14` |
| `git rev-parse HEAD:desktop` | `8ad3e9713d4daea03674985c105925c2c525ed06` |
| `git status --porcelain` | empty before the run and after it |
| Tauri | tauri-cli 2.11.4; `tauri` crate 2.11.0 (`desktop/src-tauri/Cargo.lock`) |
| Rust | rustc 1.95.0 (59807616e 2026-04-14), from `desktop/rust-toolchain.toml` |
| Node / pnpm | v22.22.3 / 11.24.0 |
| Server | `powercontext` 1.6.5.dev93+g1b7026820.d20261231 from the worktree `.venv` |
| Desktop binary | `$CARGO_TARGET_DIR/debug/powercontext-desktop` with `CARGO_TARGET_DIR=~/orca/workspaces/powercontext/hk-3611/desktop/src-tauri/target`. `pnpm tauri dev` re-linked the `powercontext-desktop` crate (`Finished dev profile … in 13.62s`) and ran that binary. SHA-256 taken while the app was running: see `SHA256SUMS`. The UI was served by Vite from this worktree's `desktop/ui`. |
| Memory | `memory_pressure` free: 62 % at start, 60 % at the end |

`desktop/node_modules` and `.venv` already existed, so nothing was installed.

Launch (from `desktop/`; no `cargo` or `rustc` was running beforehand):

```
export CARGO_TARGET_DIR=~/orca/workspaces/powercontext/hk-3611/desktop/src-tauri/target CARGO_BUILD_JOBS=4
pnpm tauri dev --config <evidence>/tmp/tauri-hk1899.json   # {"identifier":"com.powercontext.desktop.hk1899evidence"}
```

## Local Server

SQLite in `<evidence>/tmp/home`, loopback only, Access disabled, Dashboard disabled:

```
POWERCONTEXT_HOME="<evidence>/tmp/home"
POWERCONTEXT_SERVER_DATABASE_KIND=sqlite
POWERCONTEXT_SERVER_DATABASE_URL="sqlite+aiosqlite:///<evidence>/tmp/home/powercontext.db"
POWERCONTEXT_SERVER_ACCESS_MODE=disabled
POWERCONTEXT_SERVER_DASHBOARD_ENABLED=false
POWERCONTEXT_SERVER_LOGGING_ACCESS=true
POWERCONTEXT_SERVER_LOGGING_FORMAT=console
.venv/bin/powercontext server run --no-env-file --host 127.0.0.1 --port 55431
```

The first start attempt used an env file with unquoted values. Because the evidence path contains a space, those
assignments failed and the process ran with default settings. It refused to start
(`migration_required: Stop writers and run powercontext server db-migrate apply before startup.`) and never served a
request. I did not check which default database it had opened; it raised before migrating anything. After quoting the
values, the second start came up on the temporary SQLite database. `.venv/bin/powercontext --server-url
http://127.0.0.1:55431 live` → `Status: ok`.

Desktop traffic went through `logproxy.py` (included), a stdlib loopback pass-through proxy on 127.0.0.1:56301 that
forwards to 55431. It appends `<UTC> <METHOD> <path?query> -> <status>` for each request, because the Server's access
log records only operation names. Seeding and readback curls went directly to 55431.

Desktop connection: Home → **Connect an existing service** → name `Evidence local`, address
`http://127.0.0.1:56301`, authentication "Explicitly use an unauthenticated loopback server" → **Confirm and
connect**. Top bar result: `Current service: Evidence local, Connection available`, `Current memory space: Default`.

The UI started in 简体中文 (system locale). I switched it to English under Settings → General → Language before the
English scenarios.

## Seed

The new database contained one Scope, `Default` (`scp_3e5ycq97ftwehqk5n09gxxpr9n`). One Atomic Memory got
revisions 1 to 3 before the app opened Memories. Revision 4 was written after the app had listed the memory at
revision 3, and revision 5 after the app's search result referenced revision 4:

```
S=http://127.0.0.1:55431; SC=scp_3e5ycq97ftwehqk5n09gxxpr9n; A=art_c2a4b292e16a4188b72e81105b0b3d0f
curl -s -i -X POST "$S/v1/scopes/$SC/artifacts" -H 'content-type: application/json' \
  -d '{"family":"atomic-memory","content":{"kind":"fact","text":"Revision 1: The team sync is on Monday at 09:00."}}'
  # 201 Created, etag "revision:1", artifact_id art_c2a4b292e16a4188b72e81105b0b3d0f
curl -s -X PUT "$S/v1/scopes/$SC/artifacts/atomic-memory/$A" -H 'content-type: application/json' -H 'If-Match: "revision:1"' \
  -d '{"content":{"kind":"fact","text":"Revision 2: The team sync moved to Wednesday at 10:00."}}'
curl -s -X PUT "$S/v1/scopes/$SC/artifacts/atomic-memory/$A" -H 'content-type: application/json' -H 'If-Match: "revision:2"' \
  -d '{"content":{"kind":"fact","text":"Revision 3: The team sync is on Friday at 14:00 in room Cedar."}}'
# at 01:21:05Z (UI row still referenced revision 3):
curl -s -X PUT "$S/v1/scopes/$SC/artifacts/atomic-memory/$A" -H 'content-type: application/json' -H 'If-Match: "revision:3"' \
  -d '{"content":{"kind":"fact","text":"Revision 4: The team sync is cancelled until further notice."}}'
# at 01:23:21Z (UI search result referenced revision 4):
curl -s -X PUT "$S/v1/scopes/$SC/artifacts/atomic-memory/$A" -H 'content-type: application/json' -H 'If-Match: "revision:4"' \
  -d '{"content":{"kind":"fact","text":"Revision 5: The team sync resumes on Tuesday at 11:00."}}'
```

Server readback after the runs (summarized with a `python3` filter; full command in "Server readback"):

| Revision | Text | Source | content_digest |
| --- | --- | --- | --- |
| 1 | Revision 1: The team sync is on Monday at 09:00. | src_6f43c5a77e9c4d4eafe192dc5ed12f1f | sha256:04d52117…6165 |
| 2 | Revision 2: The team sync moved to Wednesday at 10:00. | src_647ae6a0297f4bfabe0f39ec14978a44 | sha256:471a0fcf…2333 |
| 3 | Revision 3: The team sync is on Friday at 14:00 in room Cedar. | src_e85301a05c0b47708f263e8a2185a763 | sha256:e18184cb…7ca9d |
| 4 | Revision 4: The team sync is cancelled until further notice. | src_c5a5caf2431a4b54b8135be7b354f449 | sha256:795c0d60…8d89 |
| 5 | Revision 5: The team sync resumes on Tuesday at 11:00. | src_829366d1c3af445db7dd479a365c5d75 | sha256:9dc7cb4f…11bc5 |

## Failure injection and a finding about it

**Stopping the Server (scenario 0).** At 01:14:37Z I stopped the Server with SIGTERM; `curl` to 55431 then failed
with exit 7. I typed `Friday` into **Search memories**. The Desktop first sent its identity check
(`GET /v1/connection/identity -> upstream-unavailable (ConnectionRefusedError)`), and no search request followed.
Memories then showed the connection-level recovery page: heading "The connection was interrupted. Retry to return to
your space." with a **Retry read** button (`00-en-stopped-server-connection-interrupted.png`). This matches the native
code: `desktop/src-tauri/src/connections/session.rs` `identity_unchanged` → `retire_active` retires the active
connection on any identity-check failure. Network, Timeout, Server, Busy, Unauthorized, AuthenticationUnavailable
and RuntimeNotReady mark it as a retryable interruption. So with the Server fully down, the search-level
**Retry search** cannot appear; the pre-dispatch identity check fails first. I restarted the Server (01:17:59Z) and
clicked **Retry read**, which returned to the space with the memory listed.

**Pausing the real Server per request (scenarios 1 to 5).** **Retry search** / **Retry memory read** appear only when
the identity check succeeds and the search or exact read itself fails. `get_connection_identity` is answered from
process memory (`app.state.server_info`), while search and revision reads use SQLite. I first tested holding an
exclusive SQLite lock from another process on a scratch copy of the database. That does not work while the Server
holds its own connections (`BEGIN EXCLUSIVE` → `database is locked`), so I dropped it; the scratch copy was deleted and
the real database was never locked or written by it. The method I used:

- `logproxy.py` gained an optional arm file (`<METHOD> <path-prefix> <seconds>`). While it exists, a matching request
  makes the proxy send **SIGSTOP to the real Server process** (pid 19790), forward the request unchanged, and send
  **SIGCONT** after `<seconds>`. The proxy never answers a request itself, and nothing in the Desktop or its IPC was
  mocked. The proxy logs both signals in `requests.log` as `#` lines.
- 18 s pause (longer than the Desktop's 15 s `REQUEST_TIMEOUT` in `desktop/src-tauri/src/transport/mod.rs`) → the
  Desktop gets a real timeout. The UI showed **"The request timed out."** / **"请求超时。"** in every failure below.
- 6 s pause (shorter than 15 s) → the Server is back by the time the request is answered, so the retry succeeds late.
  That leaves the retry in flight long enough to click the button repeatedly.
- After SIGCONT, the Server still processed requests that the Desktop had already timed out on. They appear in the
  proxy and Server logs with status 200 at the SIGCONT time.

## Scenarios (English)

**1. Search while unavailable, PASS.** Armed `POST /v1/memory/search 18` at 01:18:38Z and typed `Friday`. Requests:
identity 200, then the Server was paused as the search arrived. After about 15 s the tree showed: search field
`Value: Friday`, text `The request timed out.`, text `Review the relevant input, connection or local configuration
before explicitly performing the affected operation. Submitted writes are never replayed automatically.`, and
`button Retry search`. Screenshot `01-en-search-timeout-retry-search.png`.

**2. Retry while still unavailable, PASS.** Still armed; clicked **Retry search** at 01:19:10Z. Immediately after the
click the tree showed `button (disabled) Retrying search…` (`02-en-retry-search-in-progress.png`). The request was
identity 200, then the search was paused. After the timeout the tree again showed `The request timed out.` and
`button Retry search`, the query was still `Friday`, and focus was on the new **Retry search** button
(`03-en-retry-search-fails-again.png`). The retry sent one search: one `SIGSTOP … on arrival of POST
/v1/memory/search` line, one `POST /v1/memory/search` line.

**3. Restored, rapid retries, PASS.**

- 3a, at 01:19:58Z: removed the arm file (Server running normally) and sent 4 concurrent background clicks at the
  button's window position (347, 253). Proxy lines for the burst:

  ```
  2027-01-02T01:19:58Z GET /v1/connection/identity -> 200
  2027-01-02T01:19:58Z POST /v1/memory/search -> 200
  2027-01-02T01:19:58Z GET /v1/connection/identity -> 200
  ```

  Result: `1 results` and the row `Revision 3: The team sync is on Friday at 14:00 in room Cedar.`
  (`04-en-retry-search-burst-results.png`). These were synthetic clicks (`unverified (synthetic_input)`), and the
  unpaused search answers in milliseconds. So 3a alone cannot show that all 4 clicks landed on the button, which is
  why I ran 3b.
- 3b: to get a failed search again, I changed the query to `Friday sync` with the 18 s pause armed (01:20:13Z; this
  edit also caused one `POST /v1/atomic-memory/list`). That search timed out with **Retry search**. I then armed a
  6 s pause and clicked (347, 253) 5 times, reading the tree after each click:

  ```
  click 1 at 01:20:42.791: 294 button (disabled) Retrying search…
  click 2 at 01:20:42.904: 294 button (disabled) Retrying search…
  click 3 at 01:20:43.109: 294 button (disabled) Retrying search…
  click 4 at 01:20:43.220: 294 button (disabled) Retrying search…
  click 5 at 01:20:43.332: 294 button (disabled) Retrying search…
  ```

  Proxy lines for the burst (the full log has nothing else between 01:20:31Z and 01:21:03Z):

  ```
  2027-01-02T01:20:42Z GET /v1/connection/identity -> 200
  # 2027-01-02T01:20:42Z SIGSTOP Server pid 19790 on arrival of POST /v1/memory/search; SIGCONT in 6s
  # 2027-01-02T01:20:48Z SIGCONT Server pid 19790
  2027-01-02T01:20:48Z POST /v1/memory/search -> 200
  2027-01-02T01:20:48Z GET /v1/connection/identity -> 200
  ```

  The Server's own access log agrees: one `operation="search_memory"` at 17:20:48-0800 (= 01:20:48Z). Results:
  `1 results`, search field `Value: Friday sync`, row `Revision 3: …Friday…` (`05-en-retrying-search-disabled.png`
  during the burst, `06-en-retry-search-results.png` after).

**4. Exact revision 3 while unavailable, PASS.** Cleared the search; the list reloaded (`POST
/v1/atomic-memory/list`, 01:21:03Z) and showed `button Revision 3: The team sync is on Friday at 14:00 in room
Cedar.` I then wrote revision 4 straight to the Server (01:21:05Z). The row did not refresh and still referenced
revision 3. I armed `GET /v1/scopes/<scope>/artifacts/atomic-memory/<artifact>/revisions/ 18` and opened the row. The
Server was paused on arrival of `GET …/art_c2a4b292e16a4188b72e81105b0b3d0f/revisions/3`. **Memory details** then
showed `The request timed out.` and `button Retry memory read` (`07-en-revision3-read-timeout-retry-memory-read.png`).

**5. Retry memory read, PASS.** Removed the arm file and clicked **Retry memory read** at 01:21:41Z. Requests:

```
2027-01-02T01:21:41Z GET /v1/connection/identity -> 200
2027-01-02T01:21:41Z GET /v1/scopes/scp_3e5ycq97ftwehqk5n09gxxpr9n/artifacts/atomic-memory/art_c2a4b292e16a4188b72e81105b0b3d0f/revisions/3 -> 200
2027-01-02T01:21:41Z GET /v1/connection/identity -> 200
```

The details pane showed `Revision 3: The team sync is on Friday at 14:00 in room Cedar.` and source
`content · src_e85301a05c0b47708f263e8a2185a763`. Under **Revision details**: Artifact family `atomic-memory`,
Artifact ID `art_c2a4b292e16a4188b72e81105b0b3d0f`, Revision `3`. At that moment the Server head was revision 4
("cancelled"). Screenshots `08-en-retry-memory-read-shows-revision3.png` and `09-en-revision3-details.png`.

## Scenarios (中文)

Settings → 通用 → 语言 → 简体中文, then 记忆. The list reloaded and showed the head, `Revision 4: The team sync is
cancelled until further notice.`

**1-zh, PASS.** Armed the 18 s search pause and typed `cancelled` (01:22:30Z). The tree showed `请求超时。`,
`请检查相关输入、连接或本机配置，再显式执行受影响的操作。不会自动重放已提交写入。` and `button 重试搜索`, with the field
still `cancelled` (`10-zh-search-timeout-retry-search.png`).

**3-zh, PASS.** Armed a 6 s pause and clicked (334, 233) 5 times:

```
click 1 at 01:23:04.657: 427 button (disabled) 正在重试搜索…
click 2 at 01:23:04.760: 427 button (disabled) 正在重试搜索…
click 3 at 01:23:04.973: 427 button (disabled) 正在重试搜索…
click 4 at 01:23:05.096: 427 button (disabled) 正在重试搜索…
click 5 at 01:23:05.214: 427 button (disabled) 正在重试搜索…
```

```
2027-01-02T01:23:04Z GET /v1/connection/identity -> 200
# 2027-01-02T01:23:04Z SIGSTOP Server pid 19790 on arrival of POST /v1/memory/search; SIGCONT in 6s
# 2027-01-02T01:23:10Z SIGCONT Server pid 19790
2027-01-02T01:23:10Z POST /v1/memory/search -> 200
2027-01-02T01:23:10Z GET /v1/connection/identity -> 200
```

Result: `1 条结果`, row `Revision 4: The team sync is cancelled until further notice.`
(`11-zh-retrying-search-disabled.png`, `12-zh-retry-search-results.png`). The Server access log has one
`search_memory` at 17:23:10-0800.

**4-zh, PASS.** Wrote revision 5 straight to the Server (01:23:21Z), so the result row still referenced revision 4.
Armed the 18 s revision pause and opened the row. The Server was paused on arrival of `GET …/revisions/4`, and
记忆详情 showed `请求超时。` and `button 重试读取记忆` (`13-zh-revision4-read-timeout-retry-memory-read.png`).

**5-zh, PASS.** Removed the arm file and clicked **重试读取记忆** (01:23:55Z):

```
2027-01-02T01:23:55Z GET /v1/connection/identity -> 200
2027-01-02T01:23:55Z GET /v1/scopes/scp_3e5ycq97ftwehqk5n09gxxpr9n/artifacts/atomic-memory/art_c2a4b292e16a4188b72e81105b0b3d0f/revisions/4 -> 200
2027-01-02T01:23:55Z GET /v1/connection/identity -> 200
```

The pane showed `Revision 4: The team sync is cancelled until further notice.` and source
`content · src_c5a5caf2431a4b54b8135be7b354f449`; 版本详情: 类型 `atomic-memory`, 记忆标识
`art_c2a4b292e16a4188b72e81105b0b3d0f`, 版本 `4`. The Server head was revision 5 ("Tuesday").
Screenshot `14-zh-retry-memory-read-shows-revision4.png`.

## Server readback

English run (after scenario 5):

```
$ for r in 1 2 3 4; do curl -s http://127.0.0.1:55431/v1/scopes/scp_3e5ycq97ftwehqk5n09gxxpr9n/artifacts/atomic-memory/art_c2a4b292e16a4188b72e81105b0b3d0f/revisions/$r \
    | python3 -c "import json,sys; d=json.load(sys.stdin); print(json.dumps({k:d[k] for k in ['artifact_id','revision']}|{'text':d['content']['text'],'sources':[s['source_id'] for s in d['sources']],'content_digest':d['content_digest']}))"; done
{"artifact_id": "art_c2a4b292e16a4188b72e81105b0b3d0f", "revision": 1, "text": "Revision 1: The team sync is on Monday at 09:00.", "sources": ["src_6f43c5a77e9c4d4eafe192dc5ed12f1f"], "content_digest": "sha256:04d52117a4725b81e2601e97adf7f1bbd5f753f32d2dc916605f6ba1a0dd6165"}
{"artifact_id": "art_c2a4b292e16a4188b72e81105b0b3d0f", "revision": 2, "text": "Revision 2: The team sync moved to Wednesday at 10:00.", "sources": ["src_647ae6a0297f4bfabe0f39ec14978a44"], "content_digest": "sha256:471a0fcf180880caafc49ffabaf7278a2a7b96911d34a85fd9d7fbf0e72c2333"}
{"artifact_id": "art_c2a4b292e16a4188b72e81105b0b3d0f", "revision": 3, "text": "Revision 3: The team sync is on Friday at 14:00 in room Cedar.", "sources": ["src_e85301a05c0b47708f263e8a2185a763"], "content_digest": "sha256:e18184cb352572256c6798298ea6b8da4edfe32d1bf33cb82dd40c8d9ff7ca9d"}
{"artifact_id": "art_c2a4b292e16a4188b72e81105b0b3d0f", "revision": 4, "text": "Revision 4: The team sync is cancelled until further notice.", "sources": ["src_c5a5caf2431a4b54b8135be7b354f449"], "content_digest": "sha256:795c0d604b15252fe5deabe6ee92ca202fa3c2a8af0bd2ffef312eec087b8d89"}
$ curl -s -i http://127.0.0.1:55431/v1/scopes/scp_3e5ycq97ftwehqk5n09gxxpr9n/artifacts/atomic-memory/art_c2a4b292e16a4188b72e81105b0b3d0f   (current head)
etag: "revision:4"
{"revision": 4, "text": "Revision 4: The team sync is cancelled until further notice."}
```

中文 run (after 5-zh):

```
{"artifact_id": "art_c2a4b292e16a4188b72e81105b0b3d0f", "revision": 4, "text": "Revision 4: The team sync is cancelled until further notice.", "sources": ["src_c5a5caf2431a4b54b8135be7b354f449"], "content_digest": "sha256:795c0d604b15252fe5deabe6ee92ca202fa3c2a8af0bd2ffef312eec087b8d89"}
{"artifact_id": "art_c2a4b292e16a4188b72e81105b0b3d0f", "revision": 5, "text": "Revision 5: The team sync resumes on Tuesday at 11:00.", "sources": ["src_829366d1c3af445db7dd479a365c5d75"], "content_digest": "sha256:9dc7cb4fdad5ebcb73220a3cdd22b56b35b11bb1bb18489aa4be3a373a411bc5"}
etag: "revision:5"
{"revision": 5, "text": "Revision 5: The team sync resumes on Tuesday at 11:00."}
```

In both languages the text, source ID and revision number the UI showed after the retry match the older revision
the row referenced (3, then 4), not the head (4, then 5). The proxy log shows every retry read requested
`/revisions/3` or `/revisions/4` explicitly.

## What this run does and does not establish

- Tested against a real local PowerContext Server (SQLite) and the native Tauri app, with no IPC or Server mocks.
  The unavailability was a real SIGTERM (scenario 0) or a real SIGSTOP/SIGCONT of the Server process (scenarios 1 to
  5). The SIGSTOP was triggered by my loopback proxy when a specific request arrived. So the "unavailable" state in
  scenarios 1 to 5 covers the search or read operation, while the preceding identity check had just succeeded.
- Only the **timeout** error class was exercised for **Retry search** / **Retry memory read**. I did not produce
  network, server, busy, runtime_not_ready or authentication_unavailable at the operation level. A full Server stop
  produces a network error at the identity check, and the connection-level **Retry read** page handles it (scenario 0).
- The rapid-click bursts were background synthetic clicks. For 3b and 3-zh, the tree read after each click shows that
  every click landed while the button was disabled with the in-progress label.
- Not tested: a detail retry while a search retry is pending, access-denied responses during a retry, and a
  revision that is unavailable (404).

## Teardown

- At teardown the Desktop process and `pnpm tauri dev` had already exited. The Desktop was last observed running
  when I computed its binary hash, after scenario 5-zh. My window-close click then got `window_not_found`. The Tauri
  log has no panic or error, and there was no crash report for the app in `~/Library/Logs/DiagnosticReports`. I did
  not find out why it exited. All scenarios had completed and been captured before that.
- Stopped the proxy and the Server (SIGTERM) at 01:25:09Z and confirmed ports 55431, 56301 and 1420 were no longer
  listening.
- Deleted `~/Library/Application Support/com.powercontext.desktop.hk1899evidence` (it held `profiles.json` and
  `profiles.lock`). No matching `~/Library/Caches` or `~/Library/WebKit` entries existed. The profile used no
  credential.
- Deleted `<evidence>/tmp` (SQLite database, raw Server/Tauri/proxy logs, pid and arm files, the Tauri config JSON)
  after extracting `requests.log`.
- `git status --porcelain` in the worktree is empty; no tracked file was changed.
