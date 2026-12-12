# 更新说明

本项目的脚本更新说明统一写在 Markdown 里，一个版本一节，倒序排列（最新在最上面）。
 
## 书写约定

- **一节 = 一次发布**：标题为 `## v<版本号> · <YYYY-MM-DD>`，版本号取根目录 `microsoft-rewards.user.js` 的 `@version`。
- **必须写清四件事**：改了什么、为什么改（线上现象/根因）、影响哪些文件、怎么验证改对了。
- **面向"跑的人"**：写的是「下次看日志该看哪一行」，不是代码 diff。
- **文件指纹**用 `md5sum`（前 8 位即可）+ 行数，方便上传后核对是不是同一份。
- 只影响 `zy.py` / `sc_deploy.py`、没动脚本本体时，用 `## v<版本号> · <日期>（仅 zy.py / sc_deploy.py）`。
- **四个文件独立发版**：只升真正改过的文件，没动的保持原样。标题括号里写清动了谁（如「脚本本体」「仅 zy.py」）。
  版本号在不同文件之间可能撞号（脚本 1.2.0 与 zy.py 1.2.0 是两次无关的发布），
  认版本时永远带上文件名，别只说「v1.2.0」。当前各文件版本见仓库根目录 `README.md` 顶部（自动生成，勿手改）。

---

## v1.3.35 · 2026-12-12（脚本本体：分钟解析换成双锚点 + 失败原因写清「标签几个、数有没有」）

> `microsoft-rewards.user.js` 1.3.34 → **1.3.35**，13187 行 / `4a910064`。zy.py 不动（仍是 1.2.43）。

### 一、现象（12:51:24 dehongliu）

修好 1.3.34 之后，那行诊断终于打出来了，但只说了半句：

```
🟡 Edge 连签：读不到服务端分钟数，继续用估算 ——
真实cookie: 页面里没有分钟数据（345281 字符，有标签无数值，落地 https://rewards.bing.com/earn?section=streaks）；
手拼cookie: 页面里没有分钟数据（345281 字符，有标签无数值，落地 …）
```

能确定的是：**页面落在 rewards 连签页（没被踢去登录），会话是好的**；拿不到的是页内的分钟数据。
分不出的正是关键那一半 ——「服务端压根没给这条连签的数据」还是「数据在，只是位置变了」。

### 二、查出来的两个解析缺陷

1. **新分支永远走不到**：1.3.35 早先那版把「去掉 `{"streak":{` 前缀、以标签为圆心找数」写在
   `open < 0` 的 `continue` 之后 —— 结构变体的页面恰恰没有这个前缀，于是整个循环直接跳过。打桩才发现。
2. **能抢到隔壁那条连签的数**：老窗口是 `lastIndexOf('{"streak":{')` 之后 1200 字符。
   实测把另一条连签（搜索 9/10）放在 900 字符外，`Minutes_ProgressLabel` 会被解析成 `9/10` ——
   这是 1.3.32 起就存在的隐患，只是真机上没撞上。

### 三、改了什么

| 位置 | 改动 |
|---|---|
| `parseMinutes` | 双锚点：① 标签在它自己那条 `{"streak":{` 里且距离 ≤300 字符 → 用 `open…label+150`；② 否则以标签为圆心取「前 300 / 后 150」（实测 completed 在前、total 在后） |
| `_pickMinutes`（新增） | 两条锚点共用同一套取值 + 数值校验（`max>0`、`0≤cur≤1440`），不合规就返回 null，宁可估算也不给错数 |
| 失败原因 | 多写三个计数：`标签×N completed×N total×N`。标签有、completed 为 0 = 服务端没给（账号侧没这个活动块，正则怎么写都拿不到）；两个都有 = 只是位置变了 |

### 四、怎么验证

1. dehongliu 下一轮那行 🟡 应变成 `…，有标签无数值，标签×1 completed×0 total×0，落地 …`（或对应计数）。
   - `completed×0` → 认了：这台账号的连签页没有 Edge 分钟块，只能按估算走，别再动正则；
   - `completed×N`（N>0）→ 位置变了，1.3.35 的第二锚点就该直接读出来，日志会变 `📄 读到服务端分钟 x/30`。
2. 打桩 8 组：老结构 25/30、结构变体 12/30、只有标签 null、邻居 900 与 350 都不抢、超范围 1441 null、
   文本兜底 25/30、真值 0/30。

---

## v1.3.34 · 2026-12-12（脚本本体：修 `API.cookieAudit is not a function` —— 它让 dehongliu 的 Edge 整天一次都没上报）

> `microsoft-rewards.user.js` 1.3.33 → **1.3.34**，13162 行 / `dcf38d84`。zy.py 不动（仍是 1.2.43）。

### 一、现象

dehongliu 12:46 那一轮，Edge 只有一行就没了，后面既不读分钟也不上报：

```
12:46:04 🟡 Edge 浏览连签异常: API.cookieAudit is not a function
（之后全天没有一次「Edge 浏览连签：第 N/6 次上报」）
```

long 那台完全正常（11:49 就 `📄 读到服务端分钟 0/30`，12:37 做满 30/30），所以这条只在「第一遍读页面就失败」的账号上炸。

### 二、根因

1.3.32 给 Edge 加了「读不到真值就热身一次、顺手查 cookie 清单」的诊断，两处调用写的是 `API.cookieAudit()`，
而这个方法实际定义在 **`Utils`** 对象里（`const Utils = {... async cookieAudit() ...}`），`API` 上没有。
于是：
- 诊断那处包了 try/catch → 静默失败，**「登录cookie：…」这行从来没打出来过**；
- 热身那处（`_warmOnce`）没包 → TypeError 一路冒到 `EdgeStreak.run()` 的 catch，
  整个 Edge 任务当轮直接返回 null，一次上报都不做。

再加一刀：`_warmOnce` 一进门就写 `Config.edgeWarmDate = today`，崩了也算「今天热过了」，
于是当天再也不会重试，等于把这条链锁死到明天。

### 三、改了什么

| 位置 | 改动 |
|---|---|
| `readServerMinutes` 诊断 | `API.cookieAudit()` → `Utils.cookieAudit()`；失败时也往 `why` 里写一行，不再静默 |
| `_warmOnce` | 整段包 try/catch：热身只是辅助动作，挂了就打一行「热身失败，本轮继续用估算」，绝不带走 Edge 任务；调用改成 `Utils.cookieAudit()` |
| `_warmOnce` 守卫 | `Config.edgeWarmDate` 改成**真跑完才写**，崩了不记，下一轮还能再试 |

### 四、怎么验证

1. dehongliu 下一轮不该再出现 `API.cookieAudit is not a function`；Edge 那段应恢复成
   `📄 Edge 连签：连签页面读到服务端分钟 x/30` 或 `🟡 Edge 连签：读不到服务端分钟数…登录cookie：…（共 N 个）`
   —— 后者会把「到底是脚本读不到 cookie，还是有 cookie 但服务端不给数据」写清楚。
2. 打桩（`_warmOnce` 三组）：cookieAudit 缺失 → 不抛、不写日期；正常 → 记账并写日期；同日再进 → 直接 false。

---

## v1.3.33 · 2026-12-12（脚本本体：修「不涨分」首轮误报 + Edge 已完成还说没推进）

> `microsoft-rewards.user.js` 1.3.32 → **1.3.33**，13145 行 / `41c9f742`。zy.py 不动（仍是 1.2.43）。

### 一、现象（12-12 long 的正常跑，12:20 / 12:38 两处）

1. 明明涨了，报「没涨分」：

```
12:01:43 📊 面板查询(cn.bing.com): PC 6/60        ← 本轮开始时
12:16:01 📊 面板查询(cn.bing.com): PC 18/60
12:20:04 🟠 搜索本轮没涨分（18/60），已连续 1/2 轮   ← 本轮 +12 分
12:20:04 🟠 阅读本轮没涨分（9/30），已连续 1/3 轮    ← 本轮 +6 分（3/30 → 9/30）
```

2. 刚做完就说没做：

```
12:37:37 🌐 Edge 浏览连签任务已完成！（今日 30 分钟浏览已记账）
12:38:01 🌐 检查 Edge 浏览连签进度...
12:38:01    Edge 浏览连签：本轮没有推进（间隔未到 / 未授权 / 出口未通过，详见上面的说明）
```

### 二、根因

- **第 1 条是基线自己比自己**：`_watchNoGain` 当「今天还没有记录」时，直接拿**本轮结束时**的读数
  `it.prog` 填 `rec.prog`，紧接着走 `it.prog > rec.prog` 必定为假 → 白记一次「连续 1/N 轮没涨分」。
  12-12 正好命中：当天第 1 轮被后台上下文丢失截断（没走到判定），第 2 轮就是「新建记录」，
  于是搜索、阅读各误报一次。搜索的阈值只有 2 轮，这一条误报离真通知只差一轮。
- **第 2 条是「null 只有一个解释」**：`maybeReport()` 在 `now < nextAt`（节流中）、出口未过、
  异常时都返回 `null`，调用方一律解释成「本轮没有推进」。而 Edge 做满 6 次上报那天，
  `nextAt` 直接被推到 30 分钟后，于是「已完成」之后每次检查都落在这一支。

### 三、改了什么

| 位置 | 改动 |
|---|---|
| `_watchNoGain` 建基线分支 | 新建记录时只写基线 + `continue`，**本轮不判**（没有基线就没有「涨没涨」这回事）。代价：当天首个完成轮不判，比误报一条通知划算 |
| Edge 收尾检查 | 返回 `null` 时先看 `EdgeStreak.state().complete`：已完成就报「今日已达标（x/y 分钟），本轮不再上报」；没完成才说「没有推进」，并补一句「距下次上报还有约 N 分钟」 |

### 四、怎么验证

1. 当天第一次跑完一轮，**不应**出现 `🟠 搜索本轮没涨分` / `🟠 阅读本轮没涨分`；
   真没涨的话从第二轮起才计（搜索连续 2 轮、阅读连续 3 轮才推通知）。
2. Edge 做满之后每轮收尾那行变成 `Edge 浏览连签：今日已达标（30/30 分钟），本轮不再上报`。
3. 打桩（`_watchNoGain` 6 组）：新建基线不报 → 真没涨记 1 → 搜索第 2 轮推通知并重置 →
   有进展清零 → 份额 0 不计不清 → 做满清零。

---

## v1.2.43 · 2026-12-12（仅 zy.py：修 1.2.42 自己造出来的三处「日志自相矛盾」+ 假红）

> `tools/zy.py` 1.2.42 → **1.2.43**，7933 行 / `d16ebbb3`。脚本本体不动（仍是 1.3.32）。

### 一、现象（12-12 11:19 那次初始化的日志）

1. **同一台 profile、同一个域，两行结论打架**：

```
✅ Rewards 积分页     已有 _RwBf
❌ Rewards 会话（Edge 分钟） 缺 _C_Auth / RwBf 🤖可自动补
```

2. **说「要人工」，下一秒又自己静默补 1 分钟**：11:21:09「仍有 1 个要人工」→ 同秒又开始「静默补会话」，
   到 11:22:11 才真正停下来让人操作（前排 62 秒纯白等）。
3. **说「浏览器保持运行」，进程一退全没了**：11:23:52 打完「浏览器先留着」「浏览器保持运行」，
   紧接着 `🎉 进程已清理完毕` / `exited with code 1`，noVNC 立刻是空的。
4. **同一个向导里两个等待上限**：抬头写「每个页面最多 5分」，下一页写「本站最多等 1分30秒」。

### 二、根因

- **第 1 条是判据写错名字**：容器里 profile 落的是 `_RwBf`（带下划线），`RwBf` / `_C_Auth` 现在都不再下发
  （本次实测：rewards.bing.com 的 cookie 从 26 涨到 32 个，始终没有 `_C_Auth`）。1.2.42 把这一项写成
  `("_C_Auth", "RwBf")`，于是**永远红**：真机上把页面开了、人登了、cookie 涨了，结论还是「缺」。
- **第 2 条是切换桌面后没有把「已经补过」传下去**，`run_login_tour` 一律先跑一轮静默补。
- **第 3 条是把「不主动关」当成了「活着」**：入口 finally 跳过清理只是不主动 `close_browser`，
  但 chromium / labwc / wayvnc / websockify 都是本进程的子进程，`main()` 返回、python 一退，
  面板就把整组子进程收走。
- **第 4 条是文案写死 `LOGIN_SITE_WAIT`**（全局 300 秒），没看每站预算；dapi 的预算是 90 秒。

### 三、改了什么

| 位置 | 改动 |
|---|---|
| `LOGIN_SITES` 的 `dapi` | 判据改成 `("_RwBf", "_C_Auth", "RwBf")` —— 与「Rewards 积分页」同一套真名字，不再假红 |
| `_init_keepalive()`（新增） | 有站点没过时**把进程挂住**：每 30 秒查一次受管浏览器还在不在，10 分钟打一条 `💤 常驻中`；`SIGTERM` 直接退出 |
| `run_account_init` 收尾 | 保留分支不再 `return` 就走，先挂住进程再返回退出码 |
| `run_login_tour(..., hydrate=False)` | 初始化模式切桌面后不再重跑静默补会话（那一步前面已经补过两轮并明确说过「要人工」） |
| `_log_site_plan(..., hydrated=True)` | 补过又没补齐时，清单不再承诺「不用你操作，脚本无头自动补完」，改成「自动补没成功，要你登」 |
| 向导抬头 | 「每个页面最多 X」按这批实际缺的站点算（dapi=1分30秒），不再一律 5分 |
| 关无头实例 | 补一句「马上用同一 profile 在桌面重开，cookie 不会掉登录」 |
| 新环境变量 | `BING_INIT_KEEPALIVE_MIN`：`0`（默认）=一直挂到面板停任务；`N`=挂 N 分钟后退出 |

### 四、怎么验证

1. `BING_INIT_ACCOUNTS=dehongliu` 重跑，dehongliu 这一台应当**一开始就 5/5 全绿**，
   不再拉 noVNC 桌面、不再有 `❌ Rewards 会话`，直接 `🧹 BING_INIT_CLOSE=1 且全部过了` + 退出码 0。
2. 故意留一个没过（比如 `BING_INIT_ACCOUNTS` 里换一个没登过的账号），最后应看到：

```
♾️ 本进程保持挂起（不设上限，直到你在面板停任务）：日志不再滚动是正常的
[任务持续运行中]  ← 不再出现 exited with code 1，noVNC 里浏览器还在
```

3. 补完后删掉 `BING_INIT_ACCOUNTS` 跑正常任务，脚本日志应从 `🟡 读不到服务端分钟数` 变成
   `📄 连签页面读到服务端分钟 x/30`（这一条 1.2.42 就期望有，但被假红挡着一直没验上）。

---

## v1.2.42 · 2026-12-12（仅 zy.py：Rewards 会话那一项改打开 rewards 页，修「永远补不上 + Edge 分钟读不到」）

> `tools/zy.py` 1.2.41 → **1.2.42**。脚本本体不动（仍是 1.3.32）。

### 一、现象

`BING_INIT_ACCOUNTS=dehongliu` 跑一次初始化，固定这么收场：

```
❌ Rewards 接口域    缺 RPSSecAuth / _C_Auth / RwBf 🤖可自动补
🤖 第 1 轮「Rewards 接口域」还没拿到（host=prod.rewardsplatform.microsoft.com，2 个 cookie）
🤖 第 2 轮「Rewards 接口域」还没拿到（同上）
▶️ 打开「Rewards 接口域」→ https://prod.rewardsplatform.microsoft.com/
⏭ 「Rewards 接口域」超时未通过（当前 host=prod.rewardsplatform.microsoft.com，cookie 2 个）   ← 卡满 5 分钟
📋 站点 ❌ 缺 Rewards 接口域
⚠️ 还有账号/站点没过，浏览器先留着
[MAIN] Process exited with code 1
```

三个连带后果：**退出码 1**（面板标红）、`BING_INIT_CLOSE=1` 不生效（浏览器 + noVNC 桌面一直开着）、
整个初始化**每次白等 5 分钟**。同一时间脚本侧一直报 `🟡 Edge 连签：读不到服务端分钟数，继续用估算`。

### 二、根因

清单里这一项（`LOGIN_SITES` 的 `dapi`）打开的是 `https://prod.rewardsplatform.microsoft.com/` 的**根路径**，
那是 **404**，页面上没有任何前端 JS 去调 dapi 接口，服务端自然不会 `Set-Cookie` 下发 `_C_Auth` / `RwBf`。
所以静默补两轮、人工等 5 分钟，结果都一样：永远只有 2 个 cookie。

而真正下发这几个 cookie 的是 **`rewards.bing.com/earn`** 本身——页面跑起来、前端调一次接口才有。
偏偏这一页在清单里叫 `rewards`，判据只要 `_RwBf`（弱标识），一贯判 ✅，于是**从来没被真正打开过一次**。

**判据本身没错，地址写错了。** 缺 `_C_Auth`/`RwBf` 的后果是实打实的：连签页 SSR 只给未登录版本，
`"activitiesLabel":"Minutes_ProgressLabel"` 的 `activitiesCompleted` 读不到，Edge 分钟只能按「次数×5」估算，
报满 30/30 也不结算（脚本 1.3.30 那条「服务端只认到 N/30」就是它）。

### 三、改了什么

| 位置 | 改前 | 改后 |
|---|---|---|
| `dapi` 项的 url | `https://prod.rewardsplatform.microsoft.com/` | **`https://rewards.bing.com/earn?section=streaks`**（和脚本读 Edge 分钟同一页） |
| 名称 | Rewards 接口域 | **Rewards 会话（Edge 分钟）**——一眼看出红了会怎样 |
| 判据 | `RPSSecAuth` / `_C_Auth` / `RwBf` / `ESTSAUTH` | **`_C_Auth` / `RwBf`**（`RPSSecAuth` 在 prod 域，打开 rewards 页永远读不到，留着只会误导） |
| 人工提示 | 「看到 JSON 或空白页就算过」 | 「等到页面出来积分余额和『Edge』连签卡（不是 404 / 空白页）」 |
| 静默等待 | 统一 15 秒 | 该站 **30 秒**（页面加载 5~10s + 接口往返），其余仍 15 秒 |
| 人工等待 | 统一 300 秒 | 该站 **90 秒**（出得来就有，出不来就是真没登录，别让人干等 5 分钟） |

实现上是新增 `LOGIN_SITE_BUDGET = {key: (静默秒数, 人工秒数)}` + `_wait_span()`，
`_hydrate_one()` 与 `run_login_tour()` 各自取自己那一格，其余站点行为不变；
两个新变量 `LOGIN_DAPI_HYDRATE_WAIT`（30）、`LOGIN_DAPI_TOUR_WAIT`（90）可覆盖。
静默补的日志从「每站等 15秒」改成区间「每站等 15秒~30秒」。

**语义变正确了**：补上 → 通过；真补不上 → 就是真缺，该红该让人登。不再是「永远红的假警报」。

### 四、影响文件

| 文件 | 版本 | 行数 | MD5 前 8 位 |
|---|---|---|---|
| `tools/zy.py` | 1.2.42 | 7854 | `5564fce0` |
| `README.md` | — | 888 | `6ecc1f82` |

脚本本体（1.3.32，13127 行 `a6861467`）未改动。

### 五、怎么验证

下一次初始化，`dehongliu` 这种情况应该看到：

```
❌ Rewards 会话（Edge 分钟）    缺 _C_Auth / RwBf 🤖可自动补
🤖 dehongliu 静默补会话：1 个页面由服务端自己下发 cookie（每站等 30秒，最多 2 轮）
✅ 「Rewards 会话（Edge 分钟）」自动补齐（命中 _C_Auth，共 N 个 cookie）
```

- 补上了 → `📋 站点 ✅ 5/5 个站点`，`🧹 BING_INIT_CLOSE=1 且全部过了：关闭浏览器`，**退出码 0**；
- 没补上（profile 在 rewards 站确实没登录）→ 向导只等 **90 秒**，然后 `📋 站点 ❌ 缺 Rewards 会话（Edge 分钟）`，
  去 `rewards.bing.com/earn` 登录一次即可；这时红是**对的**。

签到跑起来后，Edge 那段应从 `🟡 读不到服务端分钟数，继续用估算` 变成
`📄 Edge 连签：连签页面读到服务端分钟 x/30`。

---

## v1.2.41 · 2026-12-11（仅 zy.py：初始化模式「人工最多只登 1 页」）

> `tools/zy.py` 1.2.40 → **1.2.41**。脚本本体不动（仍是 1.3.32）。

### 一、背景

1.2.40 的登录向导会让人**把 5 个页面全点一遍**。实际上只有第一页真的需要人：

- `login.live.com` 是密码 / 短信码 / 验证器，**只能由人来**（本项目不存密码）；
- `www.bing.com`、`rewards.bing.com`、`prod.rewardsplatform.microsoft.com`、`account.live.com`
  的 cookie 是**服务端在 302 链上自己 `Set-Cookie` 下发的** —— MSA 一旦有会话，访问一次就有。

也就是说「自动登录」能覆盖的边界是：**自动补 4 页，人工只登 1 页**；
profile 里连 MSA 会话都没有时，第一步无论如何都要人（这也解释了为什么不能做到「全自动」）。

### 二、改了什么

- 新增 `_hydrate_one()` / `_hydrate_sites()`：无头按顺序访问缺会话的站点，等 cookie 落地；
  判据与人工向导**同一套**（命中判据 cookie **且** 页面不在登录域），所以「命中但还停在登录页」不算过。
  每站 `LOGIN_HYDRATE_WAIT`（默认 15s）× `LOGIN_HYDRATE_ROUNDS`（默认 2 轮），补不齐才交回人工。
  MSA 没会话时直接跳过（否则每个域都只会被弹回登录页，纯浪费请求）。
- 初始化流程新增 ②b：站点判定之后**先无头补会话**，补完重算站点，再决定要不要切桌面。
  于是「MSA 已在、别的域缺」的账号**连桌面都不切**，全程无头完成。
- `run_login_tour()` 里 msa 一页通过后，紧接着把剩下几页自动补掉，人不用再点；
- `_log_site_plan()` 给每个缺的页面标 `🤖可自动补` / `👤需要你登`，并直说「你要登的只有：…」
  或「不用你操作，脚本无头自动补完」；
- 登录通过后顺带检查 `ESTSAUTHPERSISTENT`：没勾「保持登录」就提醒一次（否则浏览器重建又得登）。
- 新开关：`BING_INIT_HYDRATE`（默认 1）、`LOGIN_HYDRATE_WAIT`（默认 15）、`LOGIN_HYDRATE_ROUNDS`（默认 2）。

### 三、验证

- `/tmp/zy_hydrate_1241_test.py` **45 项全绿**：开关解析、自动补齐、MSA 缺则跳过、开关关闭交回人工、
  第二轮才下发、「命中但停在登录页不算过」、耗时上界、向导只问 1 页 / 自动补剩余 / 保持登录提醒、
  清单标注、流程接线顺序（②b 在 pend 之前）。
- 旧的 `/tmp/zy_login_tour_test.py` **49 项全绿**（无回退）；`py_compile` 通过；`version_sync.py --check` 通过。

---

## v1.2.40 · 2026-12-11（仅 zy.py：初始化模式改成「逐站点登录向导」）

> `tools/zy.py` 1.2.39 → **1.2.40**。脚本本体不动（仍是 1.3.32）。

### 一、背景

「rewards 站读不到分钟真值」这条链已经查到根上：不是解析，是**那个 profile 在某个域没有会话**。
但初始化模式以前只判断一件事 —— `rewards.bing.com/dashboard` 能不能打开：

- dashboard 打开了就打印「✅ 已登录，账号匹配」，**后面每个域缺不缺会话完全不看**；
- 于是出现「日志显示已登录，Edge 分钟却永远不涨」：分钟数是脚本按 DAPI 上报的，
  但连签页 SSR 需要 `rewards.bing.com` 的会话才给真值，缺了就一直是「（估）」。

用户要的也很直白：**先告诉我要登录哪些页面，然后一页一页打开让我登，全登完再关浏览器。**

### 二、改了什么

1. **站点清单** `LOGIN_SITES`（5 个）：`login.live.com` / `www.bing.com` /
   `rewards.bing.com/earn` / `prod.rewardsplatform.microsoft.com` / `account.live.com`，
   每站带一组「判据 cookie 名」和一句「人工通过标准」。
   `MUID` 不当判据（没登录也有），只看它会把未登录误判成已登录。
2. **先判后登**：浏览器一起来就按当前 cookie 出清单，日志直接告诉你哪几页已有会话、哪几页缺。
   在线优先（CDP `Network.getCookies`，含 HttpOnly / 未落盘的），连不上 CDP 才回落读 profile。
3. **逐页向导** `run_login_tour`：只开缺的那些页面，**过完一页再开下一页**；
   每页最多等 `LOGIN_SITE_WAIT`（默认 300 秒），超时就跳下一页，最后用真实 cookie 统一复核
   （把「超时但其实已登上」补记为通过）。
4. **通过条件**：该页判据 cookie 命中 **且** 页面不在 `login.live.com` 这类登录页。
   光有 cookie 但还停在登录页不算过。
5. **账号串行**：多账号都缺会话时，先把第一个账号的页面全过完再轮到下一个
   （两个窗口同时等只会互相抢操作）。
6. **收尾**：新增 `BING_INIT_CLOSE`（默认 1）= 全部站点都过了才关浏览器 + 拆桌面；
   有账号/站点没过时**一律不关**，方便继续补。`CLOSE_AFTER` 那行日志标注为历史项（不参与判断）。

### 三、影响文件

- `tools/zy.py`：新增 `LOGIN_SITES` / `LOGIN_SITE_WAIT` / `LOGIN_SITES_HINT` /
  `INIT_CLOSE_BROWSER`、`_read_profile_cookies` / `_online_site_plan` / `_site_plan_with` /
  `_site_plan_best` / `_log_site_plan` / `_site_probe` / `run_login_tour`；
  改写 `run_account_init` 的 ③ 段与汇总表；`wait_login_done` 保留（正常模式仍在用）。
- `README.md`：环境变量表加 `BING_INIT_CLOSE` / `LOGIN_SITE_WAIT`，初始化模式小节整段重写。
- `tools/release-notes/v1.2.40-zy.md`。

### 四、怎么验证

- 回归 `zy_login_tour_test.py` **49 项全绿**（清单结构、按 url 判定、profile cookie 只读、
  离线回落、在线优先、四类向导结局、收尾条件）。
- 容器里跑一次：`BING_INIT_ACCOUNTS=all`，日志应先出「🧭 … 登录清单」再逐页 `▶️ [i/n]`；
  全过之后看到 `🧹 BING_INIT_CLOSE=1 且全部过了`。

---

## v1.3.32 · 2026-12-11（脚本本体：自动取一次 rewards 登录态 + 失败原因说清「缺什么」）

> `microsoft-rewards.user.js` 1.3.31 → **1.3.32**。zy.py 不动（仍是 1.2.39）。

### 一、背景

1.3.30 修好了「302 被当成页面」，dehongliu 能拿到 347KB 的连签页了，但页里**有标签无数值** ——
`Minutes_ProgressLabel` 在，`activitiesCompleted` 不在。同时 long 用同一份代码能读到 `0/30`。
差异只能出在「登录态」，而 1.3.30 的日志只能说「像未登录页」，分不清是跳去登录页了、还是
落地 rewards 但服务端给了未登录版本。

### 二、如实回答「能不能自动获取 cookie」

**能自动的部分（本来就有）**

- `GM_cookie.list` 已经是全量读（`{}` + `{domain:bing.com}` + `{url:rewards.bing.com}` 合并去重），
  HttpOnly 也拿得到；
- `getCookieHeader()` 把它拼成 `Cookie` 头给后台请求；`cookie:false` 时直接用浏览器 jar，更完整。

**这次补上的部分**

| 位置 | 改动 |
| --- | --- |
| 新增 `API.cookieAudit()` | 只回答一件事：这些 cookie 里有没有 rewards 登录态。按语义挑（`auth/msa/msp/rpsec/wlssc/anon`），不写死名单 |
| 新增 `EdgeStreak._warmOnce()` | 两条路都读不到页内分钟时，用 `cookie:false` 走 `rewards.bing.com/` → `/earn` 的 302 链，让服务端把 `_C_Auth` 之类 Set-Cookie 落进 jar；然后强制刷新 cookie 缓存、再读一次页面。**一天一次** |
| `readServerMinutes()` | 拆出 `_fetchMinutes()`，改用 `xhrFull` 拿 `finalUrl`：「被跳到登录页」与「落地 rewards 但未登录」分开写；失败原因追加 `登录cookie：…（共 N 个）` |
| `getCookieHeader()` | 会话判据从 4 个老名字（`MSPAuth/MSPProf/WLSSC/NAP`）改成同一条语义正则，不漏 `_C_Auth` |

**不能自动的部分（必须说清）**

refresh_token（`Config.token`）只能换 DAPI 的 `Bearer`，**换不出页面 cookie**；
MSA 登录态只存在浏览器 profile 里。所以「热身」只有在 jar 里本来就存着 MSA 登录时才有效，
否则任何脚本都变不出登录态 —— 只能人工在容器里登录一次（zy.py 的「已登录，账号匹配」
是它自己导航校验的结果，不代表 rewards 站 cookie 完整）。

### 三、下次看哪几行

```
🔑 Edge 连签：自动取 rewards 登录态（落地 https://rewards.bing.com/earn?section=streaks）—— cookie 38 → 41 个，登录 cookie：_C_Auth,RPSSecAuth,MSPAuth（本次新增 _C_Auth）
📄 Edge 连签：连签页面读到服务端分钟 5/30（热身登录态后）（此后汇总按真值显示）
```

或（说明再热也没用，得人工登录）：

```
🟡 Edge 连签：自动取 rewards 登录态（落地 …）—— cookie 12 → 12 个，没有任何登录 cookie（这个 profile 在 rewards 站未登录，需人工登录一次）
🟡 Edge 连签：读不到服务端分钟数，继续用估算 —— 真实cookie: 页面里没有分钟数据（347517 字符，有标签无数值，落地 https://rewards.bing.com/earn?section=streaks）；登录cookie：无（共 12 个）
```

### 四、验证

- `/tmp/cookie_1332_test.js` **17 项**：cookieAudit 域名/语义过滤、GM_cookie 不可用不炸、
  热身只 2 个请求且点名新增 `_C_Auth`、同一天只热一次、无登录 cookie 时 🟡 提示人工登录、
  跳登录页与空响应区分、热身成功后 📄 带「热身登录态后」
- `/tmp/edge_1331_test.js` 14 项、`/tmp/session_1331_test.js` 12 项仍全绿；`node --check` 通过

---


> `microsoft-rewards.user.js` 1.3.30 → **1.3.31**。zy.py 不动（仍是 1.2.39）。

### 一、现象（12-11 容器日志）

**① dehongliu 11:30:00 被判成新会话，把正在跑的那一轮清成了孤儿**

```
11:18:08  ▶️ 本轮进入执行流程（后台上下文）        ← 11:15:59 唤醒的那一轮
11:25:11  🟢 Edge 浏览连签：第 1/6 次上报已记账
11:27:28  ⏳ 等待 170 秒
11:30:00  ♻️ 检测到新的会话（离开超过 90 分钟（脚本停用过 / 电脑睡眠过）），已清除…
11:30:00  🗓️ 轮间判定：开跑（今天第一轮不休息） · 今日已跑 否
11:32:24  ▶️ 本轮进入执行流程                      ← 又从头开了一轮
11:39:07  🟢 Edge 浏览连签：第 1/6 次上报已记账      ← 计数从 1 重新开始
```

11:18 那一轮**从头到尾没有「本轮结果」**（被清了锁、任务链被弃），11:32 那轮又重复签到一次
（`📱 App签入已确认，无新增积分`）。日志说「离开超过 90 分钟」，可 11:27 才刚有心跳 —— 只有 2.5 分钟。

**② long 的汇总分钟永远比上报日志落后一档**

```
11:47:18  🟢 Edge 浏览连签：第 2/6 次上报已记账（…累计约 10/30 分钟）
11:47:36  🌐 Edge 浏览连签 · ⏳ 5/30 分钟
12:07:34  🟢 第 4/6 次上报已记账（累计约 20/30 分钟）
12:12:56  🌐 Edge 浏览连签 · ⏳ 15/30 分钟
12:31:04  🟢 第 5/6 次上报已记账（累计约 25/30 分钟）
12:31:16  🌐 Edge 浏览连签 · ⏳ 20/30 分钟
```

**③ 「读不到服务端分钟」一天刷 5 条**（dehongliu）：11:18 / 11:25 / 11:32 / 11:39 / 11:46，
内容一样，只有页面字符数不同（347517 / 348016 / …）。

### 二、根因

**① 心跳标记「写完就被删」**：`Config.heartbeatAt` 在 `RUNTIME_KEYS` 清理名单里，而 `runOnce()`
的写入顺序是「新会话清理 → **写 heartbeatAt** → 跨天清理」。跨天的第一次唤醒必然连写带删，
于是**下一次**唤醒 `prevAt = max(heartbeatAt=0, cronLastRun)` 只剩昨天的收工时间，
间隔一夜 → 妥妥超过 `resumeGapMs()`（90 分钟），每一轮都被判「离开很久」。
12-11 正是「跨天那一次唤醒（11:15）」之后的第二次唤醒（11:30）踩中，而当时 11:18 那轮还活着。

**② 真值是在上报之前读的**：`step()` 的读取顺序是「`syncFromPromo` → `readServerMinutes` →
时间门槛判定 → `reportEdgeActivity`」。所以真值永远等于「上一次上报之后」的状态，
而 1.3.29 的 `refreshEstimate()` 在 `serverEst === false`（手里是真值）时**故意不动**，
于是汇总一直显示上一档。这不是延迟，是口径错位。

**③ 去重比的是原文**：`_minutesDiag` 用 `prev.why === why` 判重，而 `why` 里带页面字符数，
每读一次都不一样 → 永不命中，同一天能刷十几条。

### 三、改法

| 位置 | 改动 |
| --- | --- |
| `RUNTIME_KEYS` | 移出 `Config.heartbeatAt`（它是「上次唤醒时刻」的唯一凭据，不是运行缓存） |
| `runOnce()` | 心跳写入改到**跨天清理之后**；`offlineLong = gap > resumeGapMs() **&& !ownerAlive**` |
| 新增 `liveOwner()` | `deadOwner` 的反向判据：`phase=running` 且 `at/aliveAt` 90 秒内刷过 → 活着，不许判「离开很久」 |
| `step()` 上报成功处 | `code=0 且非判重` 时给真值 +1 档（`serverMin += intervalMin`，封顶 `serverMax`），并续 `serverAt` |
| `summary().text` | `curMin >= maxMin && !done` 时一律标「（待服务端确认）」（估算模式写「（估，待服务端确认）」） |
| `_minutesDiag()` | 去重键把数字抹成 `#`，同因只记一条 |

### 四、怎么验证

下次看这几行：

```
📄 Edge 连签：连签页面读到服务端分钟 5/30（此后汇总按真值显示）
🟢 Edge 浏览连签：第 3/6 次上报已记账（…累计约 15/30 分钟）
🌐 Edge 浏览连签 · ⏳ 15/30 分钟                      ← 两行数字必须一致（以前是 10/30）
```

- 正常轮换**不该**再出现「检测到新的会话」；跨天后的第一次唤醒出现一条（跨天）是正常的。
- `读不到服务端分钟数` 一天最多 1 条（原因变了才补第 2 条）。
- 回归：`/tmp/edge_1331_test.js` 14 项、`/tmp/session_1331_test.js` 12 项，合计 26 项全绿；
  `node --check` 通过。

---


> `microsoft-rewards.user.js` 1.3.29 → **1.3.30**。zy.py 不动（仍是 1.2.39）。

### 一、现象

汇总里的分钟数**永远带「（估）」**：从 1.3.25 上线到 1.3.29，容器里一次都没读到过服务端真值，
而日志里连一条失败记录都没有 —— 只能从「（估）」这个后缀倒推 `readServerMinutes()` 没成功。

### 二、根因（本机实测）

`rewards.bing.com/earn?section=streaks` 是**登录后才有**的页面。未登录访问会
**302 到 `login.live.com/oauth20_authorize.srf?client_id=9c941f7c…`**（本机用全新 profile 实测确认）。
而 `Utils.xhr()` 对 301/302 的处理是把 **Location 当结果 resolve 回来**：

```js
} else if ([301, 302, 307, 308].includes(res.status)) {
    const match = res.responseHeaders?.match(/Location:\s*(.*?)\s*\r?\n/i);
    finish(resolve, match ? match[1] : false);   // ← 返回的是一串 URL，不是页面
}
```

于是 `readServerMinutes()` 拿到 `https://login.live.com/…`：`if (!html)` 不成立（字符串是真值），
正则不命中，`return null` —— 和「页面里真的没有这个字段」完全无法区分，所以静默了整整 6 版。

触发条件：`Utils.xhr` 在没显式给 `cookie` 时会自动补一份**手拼的** cookie 头（`_ckReady()`），
而那份只有部分 cookie，**显式设置会整体覆盖浏览器真实登录态** → 服务端 302 要求重放登录。
`activateEdgeBrowsing()` 更惨：它把那串 URL 当成页面 → 找不到 `edge_flight` → 结论 `absent`
→ 当天 `giveUp` 跳过。

### 三、改了什么

- `readServerMinutes()` 改成**两种取法**：先用 `cookie: false`（交给 GM_xhr 用浏览器自己的
  cookie jar，完整登录态），失败再退回手拼 cookie；`timeout` 显式 20 秒。
- **认出重定向**：返回值以 `http` 开头 ⇒ 记「被重定向（URL）」，不再当页面。
- **失败可见**：新增 `_minutesDiag()`，按天记录原因（重定向 / 空响应 / 请求失败 /
  有标签无数值 / 像未登录页），同一天同一原因只打一条，原因变了再补一条；
  读到则打一条 `📄 Edge 连签：连签页面读到服务端分钟 N/M`（每天一条）。
- **解析与键序解耦**：新增 `parseMinutes()`，以 `activitiesLabel: Minutes_ProgressLabel`
  为锚，回到它所在的 streak 段落里取 `activitiesCompleted` / `activitiesTotal`。
  老正则把三个键写成固定顺序（completed→label→total），服务端一换键序就静默失效。
  页内有 4 条连签（搜索 / 每日活动 / Edge 分钟 / App 签到 = 1/1、3/3、30/30、1/1），
  必须挑 Minutes 那条；i18n 词条里的同名标签（`分钟: {complete}/{total}`）会被段落锚点排除。
- `activateEdgeBrowsing()` 同样改成「真实 cookie 优先 + 排除重定向」，不再把 Location 当页面。

### 四、验证

- `/tmp/edge_page_1330_test.js` **24/24**：用本机 12-10 抓下来的真实连签页（360KB）当 fixture，
  覆盖 30/30 解析、4 条连签选对、转义反斜杠引号、键序倒置、cur>max 夹取、文本兜底，
  以及 readServerMinutes 的五种结局（真实 cookie 一次成 / 双 302 / 403 回落 / 空响应 / 登录页）。
- 回归全绿：1.3.29 估算 19、1.3.28 休息槽 20、1.3.27 预掷 12、1.3.26 车道 10、
  1.3.25 分钟真值 6、1.3.24 通知去重 6、zy 1.2.39 校准 14、zy 1.2.38 踢 10 —— 合计 **121 项**。
- 本机另做两组对照（12-10 16:20）：已登录 profile 抓同一页 → 原始 HTML / 渲染 DOM 里
  都有 `{"streak":{"activitiesCompleted":30,…"Minutes_ProgressLabel"…}}`；
  全新未登录 profile → 落地 `login.live.com/oauth20_authorize.srf`，页面里没有该字段。

### 五、下次看日志该看哪一行

```
📄 Edge 连签：连签页面读到服务端分钟 25/30（此后汇总按真值显示）      ← 修好了
🟡 Edge 连签：读不到服务端分钟数，继续用估算 —— 真实cookie: 被重定向（https://login.live.com/…）  ← 还没修好，但原因清楚了
```

---

## v1.3.29 · 2026-12-10（脚本本体：Edge 上报后当场刷新估算分钟）
 
> `microsoft-rewards.user.js` 1.3.28 → **1.3.29**。zy.py 不动（仍是 1.2.39）。

### 一、现象

12-10 16:02 dehongliu 同一轮里，上报日志与汇总自相矛盾：

```
16:02:24  🟢 Edge 浏览连签：第 1/6 次上报已记账（累计约 5/30 分钟）
16:02:26  🌐 Edge 浏览连签 · ⏳ 0/30 分钟（估）
```

### 二、根因

`serverMin` 只在 `syncFromPromo()` / `readServerMinutes()` 里刷新，而这两处都在
**上报之前**跑：只读检查那一刻 `count=0` → `serverMin=0`；随后上报把 `count` 改成 1，
但没人同步 `serverMin`。上报后虽然还有一次 profile 回读会重算，但那一步带 2~4 秒
随机延时，汇总作为独立快照经常先跑完。

### 三、改了什么

- 新增 `refreshEstimate(st)`：按 `count × intervalMin`（封顶 30）当场折算；
  `serverEst=false` 时不动（真值优先）。
- 三个 count 变化点调用：上报成功 / 「服务端未确认完成，重来一轮」/ 「本地完成但服务端未确认」。
- `serverMin` 加 `serverAt`：上报后那次 `syncFromPromo`（DAPI 无分钟字段）不再把
  15 分钟内刚读到的真值盖成估算。

### 四、验证

`/tmp/edge_est_1329_test.js` 19/19（执行源码里的方法体，不复制实现）。
回归：1.3.28 休息槽 20/20、1.3.27 预掷 12/12、1.3.26 车道 10/10、
1.3.25 分钟真值 6/6、1.3.24 通知去重 6/6 全部未回退。

---

## v1.2.39 · 2026-12-10（仅 zy.py：踢脚本后 25 秒内不许校准去连它）

> `tools/zy.py` 1.2.38 → **1.2.39**。脚本本体不动（仍是 1.3.28）。

### 一、现象

同一份日志里 `[long]` 正常起跑，`[dehongliu]` 只有一条 `install success` 就再无声息，
之后 30 多分钟零脚本日志（12-10 15:12 与 14:41 两次都一样）。

### 二、根因（推断，两条现场证据一致）

```
15:12:25.880  账号 dehongliu 已主动触发脚本运行（部署完成）
15:12:26.106  开跑前校准：…            ← 0.23 秒后
15:12:27.871  账号 dehongliu 已主动触发脚本运行（校准后补踢）
```

校准第一件事是 `resolve_ext_id()`，要连扩展页面；此时刚被 `runScript` 叫醒的账号
正在建后台上下文，两次 CDP 会话撞在同一个 target 上。

两次「零日志」都是**最后部署完的那个账号** —— 也就是唯一会和校准撞上的账号；
同批里 long 的踢与校准隔了 19 秒，一直正常。

### 三、改动

- 新增 `_calib_wait_sec(name)`：按 `_KICK_TS`（1.2.38 起就在记）算「还要等几秒」；
- `_calibrate_one` 开头先等这段，再去 `resolve_ext_id`；
- `CALIB_AFTER_KICK_SEC` 默认 25 秒，`SC_CALIB_AFTER_KICK` 可调。

最坏影响：校准整体最多晚 25 秒（每账号一次），不影响任务本身。

### 四、验证

`/tmp/zy_1239_calib_test.py` 14/14：从没踢过→0、踢后 0.23 秒→24.77、19 秒→6、
25 秒→0、时钟回拨退化为等满、跨账号互不影响、`_calibrate_one` 里「先等再连」的顺序。

---

## v1.3.28 · 2026-12-10（脚本本体 + zy.py：休息槽同槽不重复扣 / 踢脚本 90 秒内不重复）

> `microsoft-rewards.user.js` 1.3.27 → **1.3.28**；`tools/zy.py` 1.2.37 → **1.2.38**。
> 任务内容、Edge 节奏、错开车道、搜索节拍都没动。

### 一、现象

15:11 重启后，同一个 15:00 唤醒槽里出现了自相矛盾的两次判定：

```
[15:12:07] 🗓️ 轮间判定：跳过本轮（休息槽未用完） · 休息槽剩 1 · 今日已跑 是
[15:12:07] 💤 轮间休息中（这是最后一个休息槽）：下一次唤醒 15:30 正常开跑
[15:12:27] 🗓️ 轮间判定：开跑（休息结束，开跑） · 休息槽剩 0 · 今日已跑 是
[15:12:27] ⏳ 定时唤醒：错开 27 秒后开跑（车道 1/3，错开整点）
```

### 二、根因

`RoundPlan.decide()` 本身是纯判定（返回 `rest = left - 1`），但**调用方在 `skip` 分支里
`RoundPlan.setRest(sd.rest)` 落盘了** —— 只读判定被写成了「消耗」。

于是同一槽内只要再判一次（zy.py 部署后踢 + 校准后补踢、浏览器重启、会话重置、扩展 reload），
读到的已经是扣过的 0 → 直接放行。1.3.27 修的是「轮末异步写丢失」，这一半没修。

### 三、改动

脚本 1.3.28：

- 新增 `Config.restSkipSlot` = `floor(now / 30min)`，记「本槽已判定休息」；
- `decide()` 先查槽号，命中就返回 `{skip:true, spend:false}`（继续休息、不再扣），
  返回值补 `slot` / `spend` 两个字段；
- 调用方 `skip` 分支同时写 `setRest` 与 `setRestSkipSlot`。

zy.py 1.2.38：

- `_kick_script` 加 `KICK_MIN_GAP`（默认 90 秒，`SC_KICK_MIN_GAP` 可调），同一账号 90 秒内只踢一脚；
- 只有成功的触发才记时刻，失败不占额度；被拦时打一行「N 秒前刚触发过，本次不重复触发」。

### 四、验证

- `/tmp/rest_slot_1328_test.js` 20/20（同槽复判仍跳过、剩余 0 也不放行、跨槽才放行、4 次判定只扣 1 次）
- `/tmp/zy_1238_kick_test.py` 10/10（20 秒内被拦、跨账号独立、90 秒后恢复、失败不记时）
- 1.3.27 / 1.3.26 / 1.3.25 / 1.3.24 的回归测试全部未回退

### 五、下次看日志

```
🗓️ 轮间判定：跳过本轮（本槽已判定休息（同槽重建，不重复扣）） · 休息槽剩 0 · …
```

出现这行说明「同一槽里的第二次判定」被正确拦住了 —— 旧版这里会是「开跑」。

---

## v1.3.27 · 2026-12-10（脚本本体：休息槽改成开跑时掷好，轮末只报不写）

> `microsoft-rewards.user.js` 1.3.26 → **1.3.27**。任务内容、Edge 节奏、错开车道都没动。

### 一、现象

14:59:05 报「休息 1 个唤醒槽：约 31 分钟后（15:30）开下一轮」，15:00:00 却直接开跑，
既没有 `💤 轮间休息中`，也没有任何报错。

### 二、根因

`Config.restSlots` 原来在**轮末 finally** 里掷 + 写，写完几百毫秒上下文就销毁；
ScriptCat 的 `GM_setValue` 异步落盘，写丢了就等于没写（`heartbeatAt` 记过同一个坑）。
丢了之后下次醒来读到 0，`decide()` 走「休息结束，开跑」分支 —— 那条分支**不打日志**，
所以看着像「说要休息却跑了」。13:45 那次运气好写成功了（14:00 真的跳过），所以是概率性偶发。

### 三、改法

- 开跑时（`markWork()` 之后）预掷 `rollRest()` + `setRest()` 落盘 —— 这个上下文还活十几分钟，必落盘；
- 轮末 finally 改为**只读** `preRestSlots`（缺失则读存储现值），只负责报「几点开跑」；
- 每次唤醒多打一行 `🗓️ 轮间判定：…（原因）· 休息槽剩 N · 今日已跑 是/否 · 收尾时段 是/否`。

### 四、验证

`/tmp/rest_preroll_1327_test.js` **12/12**：直接执行源码里的 `decide()`（休息槽 1→跳过剩 0、
3→跳过剩 2、0→开跑、首轮/收尾放行）；`rollRest()` 源码里只剩 1 处、`setRest()` 剩 2 处；
轮末已无 `rollRest()`；判定日志断言通过。`node --check` / `version_sync --check` 全绿。

### 五、下次看日志

先看 `🗓️ 轮间判定：…`：`跳过本轮` 之后又冒出 `⏳ 定时唤醒：错开…` 才说明还会丢；
`开跑（今天第一轮不休息）` 但今天跑过 = `Config.lastWorkDay` 丢了（同类问题）。

### 六、没动的

14:41 那两条 `⏳ 定时唤醒` 是 zy.py 连踢两次各起一个上下文，前一个被后一个掐掉，只是日志重复；
dehongliu 14:41→15:00 零脚本日志，需要下一段日志确认。

---

## v1.3.26 · 2026-12-10（脚本本体：定时唤醒的「错开整点」改成账号车道）

> `microsoft-rewards.user.js` 1.3.25 → **1.3.26**。任务内容与 Edge 上报节奏未动，只改「唤醒后多久开跑」。

### 一、现象

12-10 日志里，首次启动都错开了（`179 秒后开跑` / `78 秒后开跑`），但 14:00:00 那次是：

```
[14:00:00] [dehongliu] ⏰ 定时唤醒：开始本轮任务（后台上下文）
[14:00:00] [dehongliu] ⏳ 4.4 秒后启动...
```

没有 `⏳ 定时唤醒：N 秒后开跑` 这一行 —— 准点开跑，等于没错开。

### 二、根因

```js
const waitMs = Utils.randomRange(0, CRON_JITTER);   // 0 ~ 300000
if (waitMs > 5000) { 打日志 + await }
```

① 下界是 0，掷到 0~5 秒（概率 1/60）时连日志都不打，看着就像「错开没生效」；
② 每轮重掷且与账号无关，两台账号可能落同一分钟（13:30 那次 long 161 秒 / dehongliu 106 秒，
只差 55 秒，两轮完全重叠）。

### 三、改法

纯随机 → **账号车道 + 车道内抖动**：

- `CRON_LANES=3`、`CRON_LANE_MS=90 秒`、抖动 `20~50 秒`；
- 车道 = `(Config.cdpPort - 9222) % 3` —— 端口由 zy.py 按 MUID 固定分配，同账号跨轮跨天不变；
  端口还没认领到就随机摇一条并存 `Config.cronLane`，之后固定；
- `waitMs = lane × 90s + random(20s~50s)`：最小 20 秒（不再准点），最大 230 秒（不跨槽）；
- 日志带车道号：`⏳ 定时唤醒：错开 N 秒后开跑（车道 2/3，错开整点）`。

### 四、验证

`/tmp/cron_lane_1326_test.js` **10/10**（一万次抽样）：车道取模回绕正确、最小偏移 ≥20 秒、
最大 ≤230 秒、两账号最坏间隔 ≥60 秒、同账号车道恒定、旧 `CRON_JITTER` 已不存在。
`node --check` / `version_sync --check` 全绿，v1.3.24 / v1.3.25 测试未回退。

### 五、下次看日志

同一账号的车道号每天都该一样；变了说明端口认领失败。两台账号「错开 N 秒」差值应 ≥60 秒。

---

## v1.3.25 · 2026-12-10（脚本本体：Edge 分钟数改读服务端真值）

> `microsoft-rewards.user.js` 1.3.24 → **1.3.25**。上报节奏一行未改。

### 一、现象

dehongliu 14:08 的轮末汇总：`🌐 Edge 浏览连签 · ⏳ 30/30 分钟` —— 满格却是未完成。
这个「30/30」不是服务端给的，是 `syncFromPromo()` 的兜底折算 `count × intervalMin = 6 × 5`。
**脚本从来没读到过服务端分钟**，一直在自己算自己。

### 二、真值在哪

`rewards.bing.com/earn?section=streaks` 的 SSR 数据（12-10 本机实抓）：

```html
<div ...>分钟: 30/30</div>
"streak":{"activitiesCompleted":30,"activitiesLabel":"Minutes_ProgressLabel","activitiesTotal":30,...
```

DAPI 的 promotions 不回这个字段（那里只有积分口径的 `progress=0/120`）。

### 三、改法

- 新增 `EdgeStreak.readServerMinutes()`：GET 连签页面，先精确匹配 `activitiesCompleted/activitiesTotal`，
  再退回 `分钟: N/M` 文本；读不到返回 null。
- `step()` 拿完 promo 后读一次（仅未完成时），覆盖估算、置 `serverEst=false`；
  真值 < 本地声称时打 🟡「服务端只认到 25/30 分钟（本地已记 6 次 ≈ 30 分钟，差 5 分钟）」。
- `summary()`：估算时显示 `（估）`，估算且满格显示 `（估，待服务端确认）`，不再出现「满格 ⏳」误导。
- `st.serverEst` 新字段随 `Config.edge` 持久化，老状态缺省按估算处理。

### 四、验证

`/tmp/edge_minutes_read_1325_test.js` **6/6**（真实页面样本 30/30、改成 25/30、纯文本、
i18n 占位符不误判、无数据降级）＋ v1.3.24 通知测试 6/6 未回退。`node --check` 全绿。

### 五、下次看日志

`🟡 Edge 连签：服务端只认到 X/30 分钟（…差 Y 分钟）` 出现 = 服务端确实少认，差多少直接可读。

### 六、暂不处理

「报满 6 档仍未完成 → 整轮重置」的策略保留：先拿到真实差距，再决定改「补 1 档」还是查服务端口径。

---

> `microsoft-rewards.user.js` 1.3.23 → **1.3.24**。没动 `zy.py` / `sc_deploy.py` / 镜像。
> 上报节奏一行未改（仍是 v1.3.23 的 5~7 分钟随机、6 档）。

### 一、现象

12-10 实跑里 long 账号推了两遍同一件事：

```
[13:07:49] 🌐 Edge 浏览连签任务已完成！（今日 30 分钟浏览已记账）
[13:33:12] 🌐 Edge 浏览连签任务已完成！（今日 30 分钟浏览已记账）
```

### 二、根因（不是标志位写错，是状态块被旧副本覆盖）

`notified` 存在 `Config.edge` 这一整块 JSON 里，而这块是**多上下文读-改-写**的：
轮内心跳（`EdgePacer.maybeReport`）和任务顺序最后的「Edge」步骤各调一次 `state()`，
`state()` 每次从 `GM_getValue` 拼一个**新对象**（不是引用）。于是：

1. A 拿到 `notified=false` 的副本，命中 `profile.complete=true` 分支；
2. B 同时也拿到 `notified=false` 的副本；
3. A 整块写回 `notified=true`；
4. B 把它手里那份**旧副本**整块写回，`true` 被覆盖成 `false`；
5. 下一轮读回 `false`、`complete` 仍是 true → 再推一遍。

只有 `complete` 早已为 true 的账号才看得出来（long）；dehongliu 是 0/30 起步走上报路径，推一次就收工。

### 三、改法

| 位置 | 改动 |
|---|---|
| `EdgeStreak.notifyDone` | 判重改看独立键 `Config.edgeNotifiedDate`（值 = 今日 `getTodayNum()`） |
| 同上 | 「今天已通知」时**不早退**，仍补写 `st.notified = true` 并 save，免得别的路径又读出 false |
| `step()` 的「本地完成但服务端未确认」分支 | 重置时一并清 `Config.edgeNotifiedDate`，重报一轮后再通知 |
| `DAILY_KEYS` | 加 `Config.edgeNotifiedDate`，搜索冷却软重置时随今日进度一起清 |

`st.notified` 保留（老状态兼容 + 汇总用），但不再是唯一判据。

### 四、验证

`/tmp/edge_notify_1324_test.js`（从真实源码抠 `notifyDone` 方法体执行）**6/6**：

- 同日连调两次 → 只打 1 条；
- 把 `Config.edge` 整块删掉再调 → 同日仍不重复；
- 跨天 → 恢复通知，且当天仍只 1 次；
- 清 `edgeNotifiedDate`（完成被否决重来）→ 可再通知。

`node --check` / `version_sync --check` 全绿。

### 五、下次看日志该看哪一行

同一天里 `🌐 Edge 浏览连签任务已完成！` 只应出现**一次**；出现两次就是回归。

---

> `microsoft-rewards.user.js` 1.3.22 → **1.3.23**。没动 `zy.py` / `sc_deploy.py` / 镜像。

### 一、为什么加随机

v1.3.22 把节奏钉成「每 5 分 00 秒一次、6 档」——不虚报是对的，但**全天 6 次都落在整 5 分钟刻度上**，
比抖动还像机器。这次只把这个节奏打散，其余不动。

### 二、随机怎么加（只往晚里抖）

```
实际间隔 = 窗口(5 分钟) + 随机(窗口的 2% ~ 40%) = 5 分 06 秒 ~ 7 分 00 秒
```

- 新增 `EDGE.JITTER_MIN_RATIO = 0.02` / `EDGE.JITTER_MAX_RATIO = 0.40`；
- 新增 `rollJitter(winMs)`（掷一档）与 `jitterCap(winMs)`（上限，常量缺失时退回 40%，**绝不返回 NaN**——
  NaN 会让时间门槛整体失效变成永不拦截，比不抖动危险得多）；
- 新状态字段 `st.jitterMs`，随 `Config.edge` 持久化；老状态缺它按 0 处理；
- 门槛改成 `byLast = last + 窗口 + 抖动`；**首档（count=0）额外把抖动并入锚点**，
  否则一天里第一次永远精确 5:00；
- 每次上报成功后重掷下一档；两条落锚点分支也都掷（`total` 已知的那条最常见，漏了就一直精确 5 分钟）；
- 重试轮 / 重置完成标记时抖动一起重置。

**不设负抖动**是硬约束：`已报分钟 = 次数 × 5` 必须 ≤ 真实流逝分钟，否则就是虚报，v1.3.22 的门槛白做。

### 三、验证（本地狂调 45 分钟）

```
  #1 T+6.0    #2 T+11.5(间隔 5.5)  #3 T+18.0(6.5)  #4 T+24.0(6.0)  #5 T+30.0(6.0)  #6 T+36.0(6.0)
  声称浏览 30 分钟 vs 真实流逝 36.0 分钟 → 未虚报
```

线上日志新增「距上次 x 分 x 秒」「下次约 x.x 分钟后」，可直接核对是不是真的散开了。
回归：`edge_1322_test.js` 8/8（门槛本身）、`edge_1323_test.js` 12/12（抖动范围/分散/不虚报/30 次蒙特卡洛）。

## v1.3.22 · 2026-12-10（脚本本体：Edge 连签不再挂搜索；30 分钟必须真跑满 30 分钟）

> `microsoft-rewards.user.js` 1.3.21 → **1.3.22**。没动 `zy.py` / `sc_deploy.py` / 镜像。

### 一、现象：6 分钟报了两次

v1.3.21 把 `amount` 修对了（1 次 = 5 分钟），但触发点还是两个：

```
搜索任务收尾  → quickFinish()             → 报一次
任务顺序「Edge」→ EdgePacer.maybeReport()  → 紧接着又报一次
```

两个任务前后加起来才 6 分钟，却发了两笔上报；v1.3.19/20 更夸张，两笔各认 25 分钟，
6 分钟就把 30 分钟「做完」了。本质是**上报跟着任务触发走，而不是跟着真实流逝的时间走**。

### 二、改法

1. **删掉 `quickFinish`**，搜索任务不再碰 Edge —— Edge 只剩两个触发点：
   轮内心跳（20 秒检查一次，到点才报）和任务顺序里独立的「Edge」这一步。
2. **节流两条同时满足才允许上报**（`step()`）：

   ```
   ① 距「开始累计」锚点 ≥ (已报次数 + 1) × 5 分钟    ← 不许预支没过去的时间
   ② 距上一次上报       ≥ 5 分钟                    ← 不许连发
   ```

   任一不满足就 `return { waitMs: dueAt - now }`，什么都不发，也不「补发」。
   于是 30 分钟就是真的 30 分钟，任务跑得多快都只能 5 分钟一档。
3. 上报日志打出**真实间隔**：`第 3/6 次上报已记账（距上次 6 分钟，累计约 15/30 分钟）`，
   直接看日志就能核对节奏。
4. `MAX_EXTRA_ROUNDS` 3 → 1：报满 6 次仍未 `complete` 时最多再补一个 30 分钟
   （`daily_minutes_max` 只有 75，补 3 轮会刷到 2 小时）。

### 三、验证

- `/tmp/edge_1322_test.js` 8 条全过（直接抠真实 `step()` 跑）：全新状态等 5 分钟、
  开始 3 分钟不报、隔 6 分钟才报 1 次（`amount=1`）、上次才 2 分钟不报、已满 6 次不刷、
  服务端 complete 直接 done、`amount` 恒为 1、`quickFinish` 已删；
- `node --check`、`version_sync --check` 全绿。

---

## v1.3.21 · 2026-12-10（脚本本体：Edge 连签改回 `amount=1`，一次 5 分钟、一天 6 次）

> `microsoft-rewards.user.js` 1.3.20 → **1.3.21**。没动 `zy.py` / `sc_deploy.py` / 镜像。

### 一、`amount` 是「计费窗口个数」，不是分钟数

12-10 那份实测（0/30 → `amount=5` 一次 → 25/30）换个读法就通了：

```
记进服务端的分钟 = amount × report_per_minutes(5)
amount=1 → 5 分钟      amount=5 → 25 分钟
```

所以「每次浏览 5 分钟」本来就该是 `amount: 1`、一天 6 次 —— 也就是 **v1.3.18 及更早的写法**。
v1.3.19 为了「一次报完」把它改成 `amount: intervalMin(=5)`，一次就顶 25 分钟，
等于 5 分钟的浏览时间报了 25 分钟。v1.3.20 虽然把「一次判完成」撤掉了，
但 `amount` 仍传 5，两三次就把 30 分钟刷满，节奏和真实浏览完全不对。

**本版改动**：`step()` 里 `amount: st.intervalMin` → `amount: 1`。

### 二、真正让「永远 0/30」的不是 `amount`，是那段止损

旧代码上报后回读 DAPI，发现 `progress` 没涨就判「活动不认账，今日放弃」。
可 `progress` 是**积分口径**，中途恒为 0 —— 于是每天都是第 1 次上报后就自我放弃，
永远停在 5/30。本版：

- 删掉这段「进度没涨就放弃」的止损，只认服务端的 `complete`；
  报满 6 次仍未完成时交给原有的 `MAX_EXTRA_ROUNDS` 重试轮，不再提前判死；
- `syncFromPromo()` 在服务端**根本没有分钟字段**时，按「已上报次数 × 每窗分钟数」
  折算一份本地分钟进度 —— 汇总不再永远显示 0/30（面板其实已经涨了）；
- 上报日志补一句累计分钟：`第 3/6 次上报已记账（累计约 15/30 分钟）`。

### 三、验证

- 单测 8/8（`/tmp/edge_1320_test.js`：已完成 / 已放弃 / 开关关 / 1 次 / 4 次 / 攒满 / 未到点 / 不会被一次记满）；
- `node --check`、`version_sync --check` 全绿；
- 真机复核要等面板重置（12-10 那次 30/30 之后 6 小时重置）：
  `python3 tools/edge_minutes_test.py --report --count 1` 应看到面板 **+5 分钟**、
  `complete` 仍 False；连报 6 次到 30/30 才翻 True。

---

## v1.3.20 · 2026-12-10（脚本本体：Edge 连签改走 run() 统一节流；口径按实测更正）

> ⚠️ 本版把 `amount` 传成 `intervalMin(5)`，一次记 25 分钟，已由 **v1.3.21** 改回 `amount=1`。

> `microsoft-rewards.user.js` 1.3.19 → **1.3.20**。没动 `zy.py` / `sc_deploy.py` / 镜像。

### 一、12-10 实测：一次 `amount=5` 记的是 25 分钟

同一账号，当天重置后的全新状态，本机用 profile 副本走完整上报链：

| 时间 | 动作 | 面板分钟 | DAPI `progress` | `complete` | activity | 积分 |
|---|---|---|---|---|---|---|
| 08:54 | 起点 | **0/30** | 0 | False | — | 3801 |
| 08:55 | `amount=5` ×1 | **25/30** | 0 | False | `q:5, p:0` | 3801 |
| 09:13 | `amount=5` ×1 | **30/30** | **5** | **True** | `q:5, p:5` | 3806 (+5) |

三条确定结论：

1. 记的分钟 = `amount × report_per_minutes`：`amount=5` → **25 分钟**，不是 5 分钟；
2. `complete` 要攒满 30 分钟才翻：25/30 时还是 False，到 30/30 当场 True 并结算 +5 积分；
3. DAPI 的 `progress / max` **不是分钟**：中途永远是 0，只在完成那一刻跳（0→5）。
   拿它当「今天浏览了几分钟」会天天误判成 0/30 —— 这才是日志里「永远 0/30」的真正来源。

### 二、所以 1.3.19 的毛病不在「金额填错」

它的 `quickFinish()` 其实只认服务端返回的 `complete`（没瞎判完成）。真正的问题是
**绕开了 `run()`**：没有 `Config.edgeLock` 互斥（心跳上的 `EdgePacer` 和搜索收尾可能同时上报）、
没有 5 分钟窗口节流、没有判重、没有跨轮累计，一搜完就拍一次。

### 三、改法：`quickFinish` 转调 `run()`

```js
// 旧：自己拿 token / 取 profile / 上报 / 回读，一套私有逻辑
// 新：await this.run();   // 自带 锁 + 节流 + 判重 + 跨轮累计 + complete 回读
```

搜索收尾只是**多给一个触发时机**：没到 5 分钟窗口安静返回，到点才报一次。
同时把三处「6 次 × 5 分钟」的硬说法改成实际口径（每 5 分钟上报一次、最多 6 次、
服务端累计满 30 分钟即完成），免得分档数和真实记账对不上。

### 四、验证

- 单测 `/tmp/edge_1320_test.js`（直接抠脚本里真实的 `quickFinish` 跑）8 条全过；
- 真机：`0/30 → 25/30 → 30/30 + complete=True`，见上表；
- `node --check`、`version_sync --check` 全绿。

### 五、还没验证的一点

`amount=1` 在**全新 0/30** 上记几分钟（5 分钟还是 0）。12-09 那次是 30/30 封顶状态，
区分不出来。若明天早晨实测 `amount=1` 记 5 分钟，就可以切成「6 次 × 5 分钟」的诚实节奏；
在那之前保持 `amount=intervalMin(5)`（两次做完，不会卡住）。

---

## v1.3.19 · 2026-12-09（脚本本体 + 仅 zy.py 1.2.37：Edge 连签真正能记账了；任务开关搬到面板）

> ⚠️ 本版对 Edge 分钟口径的结论（「`amount` = 分钟数，1 就是 1 分钟」）**有误**：
> 12-10 实测一次 `amount=5` 记的是 **25 分钟**（= `amount × report_per_minutes`）。
> 完整数据与改法见 **v1.3.20**。

> `microsoft-rewards.user.js` 1.3.18 → **1.3.19**；`tools/zy.py` 1.2.36 → **1.2.37**（新增 `BING_TASKS`）。
> 没动 `sc_deploy.py` / `sc_sync.py` / 镜像。

### 一、Edge 浏览连签长期 0/30：当时判断是「单位搞错了」

> 📌 12-10 更正：下面「服务端把 `amount` 当分钟数，发 1 就等于 1 分钟」的说法不对。
> `amount=5` 实测记 25 分钟，即 **记的分钟 = `amount × report_per_minutes`**。
> 真正「永远 0/30」的原因是 DAPI 的 `progress` 中途恒为 0（只在完成时跳），
> 脚本拿它当分钟进度 → 每轮都判定「不认账」。详见 v1.3.20。

现象（12-09 整场日志）：

```
🌐 Edge 浏览连签：第 1/6 次上报已记账
🟡 Edge 浏览连签：上报已被接受，但服务端进度未推进（0/30 分钟）—— 判定活动不认账，今日放弃
```

每天都是这样：接口 `code=0`、activity 也生成了，但 `edge_browsing_streak` 永远 0/30。
v1.3.8 干脆把这个任务一次性关掉了。

12-09 在本机用 `tools/edge_local_test.py` 对同一账号连打几组 payload，才看清：

| payload | 服务端返回 | 回读活动属性 |
| --- | --- | --- |
| `amount: 1, type: "29"` | `200 / code:0`，activity `q:1, p:0` | `complete` 仍 `False`，progress 0 |
| `amount: 5, type: "29"` | `200 / code:0`，activity `q:5` | **`complete` `False→True`**，`lastcompletedate` 写当天 |

活动属性里写着 `report_per_minutes: 5` —— 服务端把 `amount` 当**分钟数**记账，
脚本发 1 就等于「这次浏览了 1 分钟」，永远攒不到门槛。

改动：
1. `reportEdgeActivity` 收 `amount`，调用处传 `st.intervalMin`（= `report_per_minutes`）；
2. 止损条件加 `st.count >= total` —— 这个活动服务端只回 `complete`、不推进 `minutesProgress`，
   单次没变就放弃会把自己憋死；
3. `Tasks.edge` 默认改回 `true`，并把 v1.3.8 那次「写死 false」的策略换成 `Config.policyApplied.v1319`
   （老 profile 的 GM 里已经是 false，光改 default 不生效）。

### 二、Edge 不再单开一步：搜索收尾顺手做掉

一次 `amount=5` 就够，实在没必要为它单独等一个 5 分钟窗口。新增 `EdgeStreak.quickFinish()`，
挂在「搜索」任务的收尾处（这时 token / 出口 / 浏览器都是热的）：

```
🎲 本轮任务顺序（端口 9222）：签到 → … → 搜索 → … → 领分 → 二次扫描 → Edge
🌐 Edge 浏览连签：搜索收尾时顺带完成（一次上报 5 分钟，服务端已确认）
```

末尾那条独立的 `Edge` 步骤保留做兜底：`quickFinish` 没做成（没 token / 没活动 / 接口失败）时它照旧重试。

### 三、任务开关全部搬到面板：一个 `BING_TASKS` 环境变量

```
BING_TASKS={"sign":true,"read":true,"search":true,"edge":true,"intlDaily":false}
```

`zy.py` 解析后写进端口表（`/zy-ports.json` 的 `tasks` 字段），脚本认领端口时把它落成 `Tasks.*`。
只认 10 个已知键、值没变不重写、非法 JSON 不干预（不会因为写错一个字把所有任务关掉）。
老 profile 的 UserConfig `default` 之所以靠不住，就是因为它只在「从没存过值」时生效。

### 怎么验证改对了

1. 面板加 `BING_TASKS={"edge":true}`，重启任务；日志里应出现
   `任务开关（BING_TASKS）= 面板下发…；开：Edge 连签`；
2. 脚本日志里应出现 `🎛️ 面板下发任务开关：Edge 连签=开`（只在真变了时打一次）；
3. 跑完搜索那一项后应出现 `🌐 Edge 浏览连签：搜索收尾时顺带完成`；
4. 回读：`python tools/edge_local_test.py`，`complete` 应为 `True`、`lastcompletedate` 是当天。

> 12-09 本机实测这条链路已经打通：一次 `amount=5` 上报后 `complete` 变 `True`，
> 次日 `lastcompletedate` 归零后由搜索收尾再次完成。

---

## v1.2.36 · 2026-12-09（sc_deploy.py 1.1.9 + zy.py 1.2.36：别再把脚本猫的 offscreen 当僵尸页关掉）

> `tools/sc_deploy.py` 1.1.8 → **1.1.9**；`tools/zy.py` 1.2.35 → **1.2.36**（只改了触发调用的一行）。
> 没动 `sc_sync.py` / 脚本本体 / 镜像。

### 线上现象（12-09 16:22 那次跑，v1.2.35 首次上线）

1.2.35 的「部署后主动触发」确实发出了，但两个账号全部超时，而且一卡就是 3 分钟：

```
16:23:36  [!] runScript 失败(1/3): 超时（脚本猫后台没响应，可能 SW 被冻结）
16:24:39  [!] runScript 失败(2/3): 超时
16:25:42  [!] runScript 失败(3/3): 超时
16:25:44  ⚠️ 账号 long 主动触发脚本失败（部署完成）
16:25:44  ℹ️  账号 dehongliu 的浏览器已在运行…    ← 被 long 的 3 分钟拖到这里才开始
```

同时每条部署日志里都有一行：

```
[!] 关掉失效的扩展页面（扩展重载后 storage 已不可用）: chrome-extension://…/src/offscreen.html
```

### 根因：我们自己把定时脚本的执行宿主拆了

脚本猫 MV3 的执行链是 **SW → offscreen → sandbox**：后台脚本、`@crontab` 定时脚本
都跑在 `src/offscreen.html` 这个文档里的沙箱中。

`ext_page_ws()` 找「扩展页面」时只按 `chrome-extension://` 前缀匹配，
于是把 `src/offscreen.html` 也当成了转发 RPC 的候选页；它的 `chrome.storage` 在扩展
reload / 更新后短暂不可用 → 被判成 `zombie` → **被 `close_page()` 关掉**。

宿主一关：

- `@crontab` 到点没有沙箱可跑 → 整场 0 条任务日志（这正是 12-09 白天那两个账号的症状）；
- 「立即运行」`serviceWorker/runtime/runScript` 发出去没人接 → 60 秒超时，重试三次还是超时；
- `reload 扩展` 修不好，因为 reload 之后本工具又把它关了一次。

### 改了什么

- **`sc_deploy.py`**
  - 新增 `EXT_INTERNAL_DOCS = ("offscreen.html", "sandbox.html", "background.html")` 与
    `_is_ext_ui_page()`：`ext_page_ws()` 只认 options / manage 这类**界面页**，
    内部文档既不拿来做 RPC 转发，也不参与「僵尸页」回收；首次遇到时打一行
    `ℹ️ 扩展内部文档不动它（后台/定时脚本宿主）: offscreen.html`，方便核对。
  - `run_script()`：RPC 超时从 60 秒降到 **12 秒**，默认重试 3 次降到 **2 次**，
    并且**超时不再算失败**——这个 RPC 要等脚本整轮跑完才可能返回，签到一轮几十分钟，
    「没返回」是常态。超时即视为「已发出」，打一行
    `· runScript 已发出，12 秒无返回（脚本整轮跑完才会回，属正常）` 后直接返回。
- **`zy.py`**：`_kick_script()` 只试 1 次（配合 12 秒上限），一次触发最坏 12 秒，
  不再出现「一台账号的触发把下一台堵 3 分钟」。

### 怎么验证改对了

下次开跑，部署日志里应该看到：

```
ℹ️ 扩展内部文档不动它（后台/定时脚本宿主）: offscreen.html
```

而**不再**出现 `关掉失效的扩展页面 … offscreen.html`。随后：

```
· runScript 已发出，12 秒无返回（脚本整轮跑完才会回，属正常）
👟 账号 xxx 已主动触发脚本运行（部署完成）
```

再往后 10~60 秒内应出现脚本自己的任务日志（`▶️ 本轮进入执行流程` 等）。
如果仍然一条都没有，才需要怀疑脚本本体或扩展注入，而不是执行宿主。

验证脚本：`/tmp/sc_1119_test.py`（15 条断言全过：内部文档判定、候选页只取 options、
僵尸页只回收 UI 页、超时不重试且 < 3 秒返回、真失败仍重试 2 次、成功只调 1 次）。

---

## v1.2.35 · 2026-12-09（仅 zy.py：修「脚本装好了却一次都没跑」——部署后主动触发 + 止损补触发）

> `tools/zy.py` 1.2.33 → **1.2.35**（7299 行 / `038f7628`，纯 LF）。1.2.34 的「部署后对齐脚本版本」并入本版，不再单独发。
> 没动 `sc_deploy.py` / `sc_sync.py` / 脚本本体 / 镜像。

### 线上现象（12-09 那次跑）

两个账号的浏览器都起来了、扩展正常、Cookie 授权正常，但**整场一次签到都没跑**：

| 账号 | 起浏览器 | 唯一的「脚本名日志」 | 任务日志 |
| --- | --- | --- | --- |
| dehongliu | 11:47:51 | 12:32:09 `silent update script` / `install success` | **0 条** |
| long | 13:44:31 | 13:44:58 `install success` | **0 条** |

关键点：dehongliu 在 12:32 之前已经带 v1.3.16 跑了 44 分钟（这个版本 12-08 正常出分），
那 44 分钟里同样一条日志都没有 —— **不是版本问题、不是扩展问题、不是更新打断**，
是 `@crontab` 从头到尾没敲过门。15:37 / 15:47 / 14:47 三次 `已 reload 扩展` 也没救回来。

### 根因

1. 签到脚本是 `@crontab */30 * * * *` 的后台脚本，**只有后台上下文才发起任务轮**
   （页面上下文那段 `if (inBgCtx)` 之外什么都不做）。cron 不唤醒 = 一行日志都不会有，
   连 `▶️ 本轮进入执行流程` 都打不出来。
2. 止损的 `attempt≥2` 只做 `reload_ext` —— 那只是让后台 SW 重建，**并不会发起执行**。
   所以「reload 后仍然零日志」是必然结果，不是 reload 没生效。
3. 「完全没跑」那条告警（50 分钟零脚印）也被**脚本猫自己的日志**挡住了：
   `install success` / `silent update script` 都带脚本名，进了 `logger` 表就被当成
   「脚本跑过」的脚印，于是只剩 50 分钟后的「跑到一半停摆」误报。

### 改了什么

| 改动 | 位置 | 作用 |
| --- | --- | --- |
| 新增 `_kick_script()` | 部署工具区 | 用 `sc_deploy.run_script()`（= 脚本猫「🚀 立即运行」那条 RPC）让脚本马上跑一轮，失败只记日志 |
| 新增 `SC_KICK`（默认 `1`） | 变量区 | `0` = 回到「只靠 `@crontab` 等」，可一键关掉主动触发 |
| 登录确认后触发 | 主循环 | 在「日志采集已挂载」之后、`result["ok"]` 为真时踢一脚（未登录不踢，避免白跑一轮刷错误通知） |
| 登录后重启的实例也踢 | 桌面登录分支 | 重新拉起无头实例、重新部署完后同样踢一脚 |
| 止损 `attempt≥2` 加触发 | `_stall_repair` | reload 扩展（成功则等 3 秒让 SW 重建）**之后**再 `run_script`，返回 detail 写清两步 |
| 「完全没跑」也触发 | `_no_run_watch ①` | 这条才是 cron 没敲门的对症场景，告警的同时踢一脚 |
| 校准结束后补踢 | `_pre_task_calibrate` 尾部 | 校准可能 reload 扩展把校准前那轮掐断，给「还没出过声」的账号再踢一次 |
| 脚本猫管理日志不再算脚印 | `_sc_reader` | `_SC_OP_MSG` 里的 install/update/enable 类文案不再标记脚印，「完全没跑」能正常触发 |
| 部署后对齐脚本版本（1.2.34） | `_deploy_align_script` | 每台浏览器起来就对齐源站最新，脚本猫没有可自己升的版本，从源头掐掉「运行中静默升级」 |

### 怎么验证

更新后跑一次，启动日志里应该多这两行（顺序固定）：

```
✅ 已登录，账号匹配（xxx@xx）
🐱 已挂载账号 xxx 的脚本猫日志采集（端口 9223）
👟 账号 xxx 已主动触发脚本运行（部署完成）      ← 新增
```

随后 10~60 秒内应出现脚本自己的第一轮日志：

```
[HH:MM:SS] [xxx] [info] ▶️ 本轮进入执行流程（后台上下文）
```

如果只看到 `⚠️ 账号 xxx 主动触发脚本失败…`，说明脚本猫 RPC 不通（扩展页面拿不到），
此时退回 `@crontab` 等待，并在 50 分钟后由「完全没跑」告警兜底（这次会连带再踢一脚）。

最后一台账号起来后还会看到（校准完的补踢，只对「还没出过声」的账号）：

```
🧩 开跑前校准结束（本次运行不再重复检查）
👟 账号 xxx 已主动触发脚本运行（校准后补踢）
```

### 打桩结果

`/tmp/zy_1235_test.py` 用假 `sc_deploy` 跑了 10 组断言，全过：

- `SC_KICK=1` → 调 `run_script(9222, name_hint="微软积分")`；`SC_KICK=0` → 一次 CDP 都不调；
- `run_script` 返回 False → 函数返回 False、不抛；
- 止损第 1 次只有 `ensure_browser`；第 2 次顺序是 `ensure_browser → reload_ext → run_script`；reload 失败也照样触发；
- 源码断言：脚印判定在 `line` 之后、过滤集之后；四个触发点位置（登录确认后、登录后重启、完全没跑、校准后补踢）都在。

---

## v1.3.18 · 2026-12-08（脚本本体：搜索的不涨分阈值从 3 轮收紧到 2 轮）

> `microsoft-rewards.user.js` 1.3.17 → **1.3.18**（12577 行 / `b6f8c8c1`，纯 LF）

### 改了什么

`_watchNoGain` 的阈值由「所有项统一 3 轮」改成**按项分开**：

| 项 | 阈值 | 为什么 |
| --- | --- | --- |
| 搜索 | **2 轮** | 每轮份额 1~4 次、单轮就有 5~10 分钟，两轮不动基本就是没记账，早报早救 |
| 阅读 | 3 轮（不变） | 每轮常常只掷到 0~1 篇，样本太薄，两轮不动可能是运气 |

日志和推送文案跟着变，例如 `🟠 搜索本轮没涨分（6/30），已连续 1/2 轮`、`🟠 搜索连续 2 轮做了没涨分（6/30）`。

### 为什么改

12-08 那次 dehongliu 一整天搜索 30 次、记账 0 次，按 3 轮阈值要到第 3 个空转轮才报，等报出来时已经浪费一上午。
搜索这块单轮产出明确，2 轮就足够定性；阅读反过来，份额经常是 0 或 1，收紧到 2 轮会误伤正常账号。

### 没变的判定规则（防误报的四道闸）

- 本轮份额 0（掷到 0、任务关闭、已做满）→ **不计数**，streak 原样保留；
- 进度比上一轮大 → 清零；
- 已经做满 / 今天这项额度是 0 → 清零；
- 推过一条就重新计数（`notifyAnomaly` 本身还有 6 小时同类节流）。

### 怎么验证

跑一轮后看脚本日志：

```
🟠 搜索本轮没涨分（6/30），已连续 1/2 轮     ← 第 1 轮只记日志
🟠 搜索连续 2 轮做了没涨分（6/30）           ← 第 2 轮同时推钉钉/浏览器通知
```

进度正常涨分的账号看不到这两行（涨分即清零）。

### 打桩结果

把 `_watchNoGain` 原样抽出来在 node 里跑了 10 轮 5 组场景：

- 搜索份额 2、进度不动 → R1 记 1/2，R2 推送「连续 2 轮」；
- 份额 0 → streak 不变、不推送；
- 进度 6 → 9 → 清零；再连续 2 轮又推一次；
- 阅读 12/30 不动 → 要第 3 轮才推（阈值仍 3）；
- 搜索/阅读做满 30/30 → 双双清零。

---

## v1.3.17 · 2026-12-08（脚本本体：搜索/阅读连续 3 轮没涨分就发通知）

> `microsoft-rewards.user.js` 1.3.16 → **1.3.17**（12576 行 / `5a58763d`，纯 LF）

### 改了什么

新增 `_watchNoGain()`：每轮汇总时，对 **PC 搜索** 和 **阅读** 各记一次「本轮做了、但配额没动」，
连续 3 次就推一条通知（同一项 6 小时内只推一次）；进度一涨或做满立刻清零。

```
🟠 搜索本轮没涨分（6/30），已连续 1/3 轮
🟠 搜索本轮没涨分（6/30），已连续 2/3 轮
🟠 搜索连续 3 轮做了没涨分（6/30）        ← 到第 3 次，同时推送
```

配套两个小标记：`RewardsAuto.state.searchShareRound` / `readShareRound`，在 `runAll` 每轮开头清零，
`doSearch` / `doRead` 掷到份额才置数 —— 这样「这轮掷到 0 次、压根没做」不会被算成「做了没涨」。

### 为什么改

搜索和阅读是仅有的两项「上报被受理 ≠ 到账」的任务。12-08 那天 dehongliu 从 14:02 到 19:16
一共 30 次搜索全部 `IsAuthenticated=false`、记账 0 次，配额卡在 6/30 六个小时没动一个数字 ——
日志里每轮都只有一行 🟠，没有任何一处会说「这一项已经连续多久没动了」，人得自己数轮次才看得出。

### 影响哪些文件

| 文件 | 版本 | 行数 | MD5 前 8 位 |
| --- | --- | --- | --- |
| `microsoft-rewards.user.js` | 1.3.17 | 12576 | `5a58763d` |

### 怎么验证

- 正常账号：搜完一轮该看到 `✅ 记账成功 +3`，`Notice.nogain.search` 里的 `streak` 一直是 0；
- 不记账的账号：每轮多一行 `🟠 …本轮没涨分…已连续 N/3 轮`，第 3 轮推一条钉钉/通知；
- 掷到 0 份额的轮（`🎲 本轮搜索份额掷到 0`）不会加计数。

`py_compile` / `node --check` 通过；`_watchNoGain` 用桩跑过 11 轮（连续不涨 → 3 轮推送、
份额 0 不计数、涨分清零、做满清零、阅读独立计数），结果符合预期。

---

## v1.2.33 · 2026-12-08（仅 zy.py：新增 BING_INIT_ACCOUNTS 账号初始化模式）

> `tools/zy.py` 1.2.32 → **1.2.33**（7156 行 / `e3af02e2`，纯 LF）
> 脚本本体另发 1.3.17，见上一节。

### 改了什么

新增环境变量 **`BING_INIT_ACCOUNTS`**。设了它，`zy.py` 只做初始化、不跑签到：

| 值 | 行为 |
| --- | --- |
| 不设（默认） | 原来的完整流程，行为**完全不变** |
| `all`（或 `*`/`1`） | 全部账号只做初始化 |
| `long,dehongliu` | 只处理这几个（目录名或邮箱，大小写不敏感，逗号/空格分隔） |

初始化包含四步，一步不落：

1. 按名单**并发拉起浏览器**（名单外的账号连浏览器都不起，端口仍按账号在 `BING_ACCOUNTS` 里的原始下标算）
2. `_ensure_script_deploy()`：装/检查脚本猫扩展、签到脚本、开启静默更新 + `_ensure_script_latest()` 更新到源站最新
3. Cookie 永久授权（同上，`grant=True`）
4. `check_login()`；**未登录就换 GUI 桌面停下来等人**，登录成功/超时后继续

跑完打印汇总表，然后**不写 `zy-run-plan.json`、不生成搜索词、不进「等待脚本猫跑完」的循环**，
浏览器与桌面**保持运行**：

```
📋 账号初始化结果：
   long         CDP 9222 浏览器✅  扩展/脚本✅  登录 ✅ 287626553@qq.com
   dehongliu    CDP 9223 浏览器✅  扩展/脚本✅  登录 ✅ liudhcc@yeah.net
ℹ️ 浏览器保持运行（本模式不会开始签到）。
ℹ️ 要正式跑任务：删掉环境变量 BING_INIT_ACCOUNTS 后重新启动任务。
```

返回码：全部就绪 0，有账号没就绪 1（面板标红），名单写错 2。

### 为什么改

新账号第一次上机，或者怀疑某台 profile 的扩展/脚本/授权/登录坏了，只能靠「把整轮签到跑起来」
去验证 —— 但正常流程会写计划、生成词、等脚本猫跑几十分钟，验证成本太高。
需要一个「只把准备工作做完就停，浏览器留着我进去看」的入口。

### 影响哪些文件

| 文件 | 版本 | 行数 | MD5 前 8 位 |
| --- | --- | --- | --- |
| `tools/zy.py` | 1.2.33 | 7156 | `e3af02e2` |
| `README.md` | — | 680 | `60659911` |

### 怎么验证

面板环境变量加 `BING_INIT_ACCOUNTS=dehongliu` 跑一次：

- 日志开头应是 `🧪 账号初始化模式（BING_INIT_ACCOUNTS）：只做准备，不跑签到` + `名单 = dehongliu`；
- 只看到 dehongliu 一个浏览器被拉起，**不应出现** `📋 任务计划：开机 …` 和 `⏳ 保持浏览器运行 … 秒`；
- 结尾有 `📋 账号初始化结果：` 表格 + `ℹ️ 浏览器保持运行`，且进程退出后浏览器仍在（`get_running_pid` 非空）；
- 未登录时应看到 `🖥️ 1 个账号未登录，换桌面等待手动登录`，默认等 30 分钟（`DESKTOP_LOGIN_WAIT` 可调）。

打桩验过 6 种组合：单账号（端口对到 9223 而不是被筛成 9222）、邮箱当账号名（大小写不敏感）、
`all`、不存在的账号（rc=2 并列可用账号）、未登录 + 无桌面（rc=1）、未登录 + 有桌面（请求 GUI、
等待参数 1800 秒、登录成功后 rc=0）。

---

## v1.2.32 · 2026-12-08（仅 zy.py：账号开机时刻强制拉开 ≥ 4 分钟，后一台不再被前一台拖晚）

> 改 `tools/zy.py`（1.2.31 → 1.2.32），**没动 sc_deploy.py / 脚本本体 / account_init.py / 镜像**。

**要解决的事**（v1.2.31 残留）：1.2.31 把「账号遍历顺序」改成按开机时刻升序后，
只有**排第一的那台**能拿到自己的计划时刻；两台账号的时刻若挨得比一台账号的处理耗时
（启动 12 秒 + 部署 15~25 秒 + 登录检查 8~37 秒，实测 40~90 秒）还近，后一台仍会被推后。

**改法**（不再往运行时塞线程/分阶段，改在**摇号**这一步保证）：
摇出各账号时刻后，按时间升序逐个保证「不早于前一个 + `ACCOUNT_STAGGER_MIN_GAP_SEC`
（默认 240 秒）」，超出 `hi` 时整段前移（不早于 `lo`）。因为串行流水线最坏 90 秒 < 240 秒，
**每台账号到点都能立刻启动，不会再出现「计划时刻被整段跳过」**。

- 新增 `_plan_stagger_starts(raw, order, lo, hi, gap_sec)`：返回整理后的时刻表、实际间隔、
  被调整过的账号（原时刻 → 新时刻）、窗口是否太窄（tight）。
- 新增环境变量 `ACCOUNT_STAGGER_MIN_GAP_SEC`（默认 `240`；`0` = 关闭强制，回到各账号独立摇号）。
- 时刻表日志补齐到秒，并多一行间隔说明：
  ```
  🕘 dehongliu  12:27:00
  🕘 long       12:31:03
     ⏱ 相邻账号间隔 ≥ 240 秒（4分）（单台启动+部署+查登录实测 40~90 秒，所以不会被前一台拖后）
  ```
  被拉开的账号会标 `← 与上一台撞车，从 12:27:30 拉开`；窗口装不下时打 WARNING 提示可
  调小 `ACCOUNT_STAGGER_SPREAD_MIN` 或加宽 `RUN_WINDOW`。
- `⏰ 账号 xxx 到达独立开机时刻` 的日志改为印到秒，方便核对到底准不准点。

**验证**：`py_compile` / `version_sync --check` 通过；`_plan_stagger_starts` 七组断言全过 ——
今天那两个时刻（12:27:00 / 12:31:03，间隔 243 秒）原样保留不调整；差 30 秒的撞车被拉到
+240 秒；5 台挤在 1 分钟内 → 依次 240 秒且不出窗口；6 分钟窄窗口 → 间隔压到 180 秒并置
tight；整段超出 `hi` → 整体前移且不早于 `lo`；`gap=0` / 单账号 → 原样返回。

**怎么确认生效**：下次开跑看时刻表那两行，相邻账号间隔 ≥ 4 分钟，且
`⏰ 账号 xxx 到达独立开机时刻` 的时刻与表里一致（到秒）。

---

## v1.2.31 · 2026-12-08（仅 zy.py：修「账号独立开机被前面的账号卡住」+ 逐账号端口表发布串号）

> 改 `tools/zy.py`（1.2.30 → 1.2.31），**没动 sc_deploy.py / 脚本本体 / account_init.py / 镜像**。

**线上现象**（11:43 面板拉起那次，2 个账号）：

```
11:43:01 | 🗓️ long 12:31 / dehongliu 12:27
11:43:01 | ⏳ 账号 long 计划 12:31 启动，还有 48分1秒      ← 之后到 12:31 没有任何 dehongliu 的心跳
12:31:03 | ⏰ 账号 long 到达独立开机时刻 12:31
12:31:40 | ⏰ 账号 dehongliu 到达独立开机时刻 12:27       ← 12:27 的计划这个时刻才生效
12:32:02 | 🗺️ 端口表已发布：user-dehongliu → CDP 9222（MUID 084D0959…）  ← 9222/MUID 都是 long 的
```

**根因 1（12:27 不运行）**：主流程 `for i, acc in enumerate(accounts)` 是**串行**的，
每个账号都在循环体里 `_wait_until_dt()` 阻塞等自己的开机时刻，顺序完全按配置文件里的账号顺序。
long 排在前面，从 11:43 一直把主线程卡到 12:31，等它整条流水线（启动 + 部署 + 登录检查）
跑完到 12:31:40，才轮到 dehongliu —— 此时 12:27 已过，`remain <= 0` 立即放行。
**结果：排在前面的账号一到点，后面「更早到点」的账号的计划时刻全部作废**，晚到量 = 前面账号的等待 + 它自己的处理耗时。
注释写的「各账号到点各自启动浏览器，互不影响」在串行等待下做不到。

**根因 2（端口表串号）**：`_prepublish_port_map()` 的端口是 `CDP_BASE_PORT + i`，`i` 是**传入列表**的下标。
账号独立启动时按单个账号调用 `_prepublish_port_map([acc], quiet=True)`，单元素列表 `i` 恒为 0
→ 一律算成 9222，再从这个端口读 MUID → 读到的自然是 9222 那台（long）的 MUID。
脚本猫拿自己的 MUID 查表匹配不上 → 回退 9222 → 串到别的账号。这次靠 12:34:51 登录后
`check_login` 兜底重发纠正（`user-dehongliu → CDP 9223（MUID 263C9B09…）`），错误窗口 2 分 49 秒，
恰好没撞上脚本猫 :20/:40 的敲门点，所以没真串号，但风险确实在。

**改了什么**（三处，都在 zy.py）：

1. 账号循环遍历顺序改为**开机时刻升序**：
   ```python
   _iter_accs = list(enumerate(accounts))
   if acct_starts:
       _iter_accs.sort(key=lambda it: acct_starts.get(it[1]["name"]) or datetime.max)
   for i, acc in _iter_accs:
   ```
   `i` 仍是账号在配置里的**原始下标**，所以端口分配（`CDP_BASE_PORT + i`）、profile 目录、
   端口表键全都不变 —— 只改「谁先被处理」，不改「谁占哪个端口」。`acct_starts` 为空（旧模式）时顺序不变。
2. `_prepublish_port_map()` 新增 `ports={账号名: 端口}` 参数，逐账号调用时由调用方传真实端口
   （`_prepublish_port_map([acc], quiet=True, ports={name: port})`）；不传则保持旧的按下标计算。
3. 日志文案去掉硬编码的「5 个账号」/「五个账号」（账号数不固定，2 个账号也打成 5 个）。

**怎么验证**：`python3 -m py_compile tools/zy.py`、`python3 tools/version_sync.py --check` 通过。
逻辑用真实源码片段做的断言：dehongliu(12:27) 排在 long(12:31) 前且端口下标不变；`ports=9223` 时
发布 9223 并从 9223 读 MUID（不再串 long）；不传 `ports` 时退回旧行为；批量模式仍 long→9222 / dehongliu→9223。
**下一次看日志该看**：先出的是开机时刻最早那行的 `⏰ 账号 dehongliu 到达独立开机时刻 12:27`，
且每账号的 `端口表已发布` 里端口/MUID 与该账号自己的 CDP 端口一致。

**残留限制**（本版未解决，v1.2.32 已补）：串行启动下，两个账号的开机时刻若挨得比前一个账号的处理耗时
（约 40~90 秒）还近，后一个仍会稍晚。v1.2.32 改为在摇号阶段强制拉开间隔（默认 240 秒），见上一节。

---

## v1.2.30 · 2026-12-07（仅 zy.py / sc_deploy.py / sc_sync.py：版本号提到文件第 3 行）

> `tools/zy.py` 1.2.29 → **1.2.30**（6863 行 / `1621559e`，纯 LF）
> `tools/sc_deploy.py` 1.1.7 → **1.1.8**（2770 行 / `e5ee2e90`，纯 LF）
> `tools/sc_sync.py` 1.1.6 → **1.1.7**（200 行 / `2b9f6eb1`，纯 LF）
> 脚本本体没动，仍 **1.3.16**；`version_sync.py` 是工具脚本、没有版本号。

### 改了什么

三个 py 文件的第一屏多了同一行，位置固定在第 3 行（紧跟 shebang / 编码声明）：

```
# @version 1.2.30   ← 与下方 __version__ 同值；本行由 tools/version_sync.py 同步，勿手改
```

`sc_sync.py` 原来连 shebang 都没有，这次一并补齐，三个文件的头部版式现在一致。

**`__version__` 仍是唯一的版本来源**，位置没动（`zy.py` 里还在第 198 行）。第一屏这行只是
「搬到门口」的展示行，由 `tools/version_sync.py` 按 `__version__` 自动对齐 —— 所以不会出现
「文件头写 1.2.30、实际跑的是 1.2.29」这种两处各写一个号的漂移。

`version_sync.py` 相应扩了职责：

- `--write`（默认行为，pre-commit 钩子调的就是它）：README 版本表 + 三个 py 的 `# @version` 一起对齐，
  对齐后自动 `git add` 这几个文件；
- `--check`：任一处不一致就退出码 1，并原话打印差在哪，例如
  ``❌ tools/zy.py：文件头写 9.9.9，__version__ 是 1.2.30``；
- 这一行被手删了也能自己插回第 3 行，不会静默缺失。

README 也跟着改了说人话：版本表「版本号定义在」那列从含糊的「文件头 `__version__`」变成
「第 3 行 `# @version`」（行号是动态算的，不写死），并在下面补了一条一次抓全四个文件的命令。

### 为什么改

`zy.py` 有 6800 多行，`__version__` 原本在第 198 行。上传到容器、核对指纹时打开文件第一屏看不到版本，
得先搜一次才知道传的是哪份。脚本本体（`user.js`）一直是第 4 行 `// @version`，三个 py 不统一，
发版时容易漏改、上传后也难肉眼比对。

### 影响哪些文件

| 文件 | 版本 | 行数 | MD5 前 8 位 |
| --- | --- | --- | --- |
| `tools/zy.py` | 1.2.30 | 6863 | `1621559e` |
| `tools/sc_deploy.py` | 1.1.8 | 2770 | `e5ee2e90` |
| `tools/sc_sync.py` | 1.1.7 | 200 | `2b9f6eb1` |
| `tools/version_sync.py` | —（工具脚本） | 283 | `7145bc07` |
| `README.md` | — | 642 | `caf81fb9` |

### 怎么验证

```
python tools/version_sync.py --check
```

正常输出两行：

```
✅ 各 py 文件头 `# @version` 与 `__version__` 一致：tools/zy.py v1.2.30、tools/sc_deploy.py v1.1.8、tools/sc_sync.py v1.1.7
✅ README 版本表已是最新：脚本 v1.3.16
```

一行抓全四个文件的版本（今后核对上传件就用这个）：

```
grep -m1 -E '@version' microsoft-rewards.user.js tools/*.py
```

容器侧行为完全不变：`python3 zy.py --version` 仍打印 `zy.py 1.2.30`，
日志首行 `🚀 微软积分任务 zy.py v1.2.30 启动` 照旧。

---

## v1.3.16 · 2026-12-07（仅脚本本体：取词彻底只走邮箱，删掉 `?name=` 退路）

> `microsoft-rewards.user.js` 1.3.15 → **1.3.16**（12504 行 / `4a7b88cf`，纯 LF）
> 只动脚本，`zy.py` 仍 1.2.29（接口仍支持 `?name=`，只是脚本不再发）。

### 改了什么

`1.3.15` 把 `name` 归位成目录名，但还留了两条「缺邮箱就静默」的路径。既然邮箱两端
必然一致（`load_accounts()` 只解析一次，词文件与端口表都从它派生），这两条就没有存在意义：

- 取词**只发 `?email=`**，没邮箱就不带参数（拿兜底池），不再退回 `?name=<目录>`；
- 判定只问一句「邮箱相等吗」。相等 = 是我的；不等或缺 = 报 ⚠️，并把原因写进日志：
  `词文件没带邮箱` / `本地没记邮箱，端口表没给` / `a@x.com ≠ b@x.com`；
- 单目录落兜底池仍视为自己的（只有一个目录，兜底池只可能是它）。

**为什么删**：静默的代价是「看起来正常，实际拿错了」。缺邮箱只有两种情况——词文件是旧版
zy.py 生成的、或容器还没换新 zy.py——两种都该被看见，而不是被一句「未比对」糊过去。

### 怎么验证

| 场景 | 日志 |
|---|---|
| 正常 | `目录 long <a@x.com>`，无 ⚠️ |
| 邮箱不等 | `⚠️ 没拿到本目录的（b@x.com ≠ a@x.com），用的是 long <a@x.com> 的兜底池` |
| 今天还在用旧词文件（多目录） | `⚠️ 没拿到本目录的（词文件没带邮箱），…`（明天重生成即消失） |
| 旧词文件 + 单目录 | `目录 long（单账号，兜底池即本目录那份词）`，不报警 |
| 端口表没给 email | `⚠️ …（本地没记邮箱，端口表没给）`（提示换 zy.py） |

---

## v1.3.15 · 2026-12-07（仅脚本本体：`name` 归位为「用户数据目录名」，取词只认邮箱）

> `microsoft-rewards.user.js` 1.3.14 → **1.3.15**（12504 行 / `d9a81da6`，纯 LF）
> 只动脚本，`zy.py` 仍是 1.2.29（接口两套参数都支持，无需同步升级）。

### 改了什么

1.3.14 把取词改成按邮箱了，但判定里还留着一条「容器没给邮箱时退回按名字比」。
**`name` 是用户数据目录名（`long` / `marvin`），它从来不是身份**——拿它比只是把误报
换了个位置。这一版把这条退路去掉：

- 只有**两端都有邮箱**才判「是不是我的」；缺一端（旧词文件没 email / 端口表没给 email）
  → 日志标 `未比对邮箱：…`，**不报警**；
- 单账号落兜底池照旧视为自己的（只有一个目录，兜底池只可能是它）；
- 日志措辞从「账号」改为「**目录**」：`目录 long <xuewuerduo@hotmail.com>`，
  不再暗示 `long` 是账号；
- 目录名与邮箱不一致时以服务端为准对齐本地记录（目录名本来也归容器管）。

### 为什么这条退路必须去掉

盘外例子：容器里 `long` 目录配的是 `a@x.com`，脚本本地却记着 `b@x.com`。
按名字比 → `long === long` → 判「是我的」，**串号悄悄发生，日志还显示正常**。
按邮箱比 → `a@x.com ≠ b@x.com` → 直接报「没拿到本目录的」。
打桩里这一行就是专门验它的：

```
目录名同但邮箱不同 → ⚠️ 没拿到本目录（long <b@x.com>）的，用的是 long <a@x.com> 的兜底池
```

### 怎么验证

| 场景 | 日志应显示 |
|---|---|
| 正常 | `目录 long <a@x.com>`，无 ⚠️ |
| 目录改名、邮箱没变 | `目录 long <a@x.com>`，并把本地目录名对齐成 long |
| 邮箱真的对不上 | `⚠️ 没拿到本目录（… <b@x.com>）的，用的是 long <a@x.com> 的兜底池` |
| 今天还在用旧词文件（无 email） | `目录 long（未比对邮箱：词文件没带）`，不报警 |
| 端口表没给 email | `目录 long <a@x.com>（未比对邮箱：本地没记）`，不报警 |

其余（邮箱大小写、`?email=` 取词、兜底池 fallback 标记）与 1.3.14 一致，未改动。

> 注：本节「缺一端就标未比对、不报警」的两条路径，**已在 1.3.16 改为直接报警并写明原因**。

---

## v1.3.14 · 2026-12-07（脚本本体 + zy.py：取词改用邮箱比对，彻底不再按目录名认账号）

> `microsoft-rewards.user.js` 1.3.13 → **1.3.14**（12503 行 / `950cec13`，纯 LF）
> `tools/zy.py` 1.2.28 → **1.2.29**（6861 行 / `6820872a`，纯 LF）
> 两个文件要一起换：只换脚本，旧 `zy.py` 不支持 `?email=`，会一直落兜底池。

### 线上现象

```
[14:07:59] [long] [info] 🔥 使用容器搜索词：60 条 / 23 组话题链
           （⚠️ 没拿到本账号的，用的是 long 的兜底池，来源 AI 生成）
```

单账号每天都提示一次「没拿到本账号的」。1.3.13 已经做到单账号不报警，
但根还在：**「自己是谁」这件事一直是拿账号名（= 用户目录名 `long` / `marvin`）认的。**

### 根因

账号名 = 浏览器用户目录名。它能变：改目录名、面板重新配 `BING_ACCOUNTS`、
脚本本地 `Config.accountName` 记错，都会让「我请求的名字」和「容器文件的名字」对不上。

- **单账号**：对不上也只是落兜底池，内容恰好就是自己的词，只是日志难看；
- **多账号**：对不上就真的拿到**别人那份词**，两个号同一天搜同一批东西。

这正是 v1.2.26 花一整轮去消灭的「串号」，却从名字这一头又漏了回来。

面板 `BING_ACCOUNTS` 里本来就配了 `email`（登录比对用的那个），端口表也一直在下发它。
**邮箱才是稳定的身份：目录名会改，邮箱不会。**

### 改法

| 端 | 改动 |
|---|---|
| `zy.py` | 词文件 payload 增加 `"email"`；内存里建「邮箱（小写）→ 账号名」索引 `_HOTWORDS_EMAIL` |
| `zy.py` | `/zy-hotwords.json` 支持 `?email=`（优先），`?name=` 保留兼容；都没命中仍给兜底池 |
| `zy.py` | `_load_hotwords_into_memory()` 从磁盘 payload 的 email 重建索引（zy.py 重启后照样命中） |
| `zy.py` | 端口表里的 email 统一转小写；`check_login` 那次兜底发布**改用面板配置的 email**，不再用页面提取的（切换账号时可能是残留） |
| 脚本 | 认领端口时记下 `info.email`（`Config.accountEmail`），取词改发 `?email=` |
| 脚本 | 身份判定：**两端都有邮箱就只认邮箱**，容器没给邮箱（旧文件）才退回按名字比 |
| 脚本 | 确认是自己的就把本地记录对齐服务端（名字改了、邮箱大小写不同都纠正）；端口表没给邮箱时保留旧值，别清掉 |

日志里账号会带上邮箱，一眼能看出取的是谁那份：

```
🔥 使用容器搜索词：30 条 / 9 组话题链（账号 long <xuewuerduo@hotmail.com>，来源 AI 生成）
```

### 怎么验证

1. 容器日志：`✅ long … → /app/data/hotwords/long.json（接口 /zy-hotwords.json?email=xuewuerduo@hotmail.com）`
   —— 这里出现的就是脚本实际请求的键；
2. 脚本日志：`🔥 使用容器搜索词` 那行括号里的 `<邮箱>` 应与面板 `BING_ACCOUNTS` 一致，且**没有 ⚠️**；
3. 想手工验：`curl 'http://127.0.0.1:47831/zy-hotwords.json?email=<你的邮箱>'`，
   返回里 `"name"` 应是你这个账号、`"fallback"` 不存在；换个不存在的邮箱应返回 `"fallback": true`。
4. 旧文件兼容：今天已经生成过的词文件没有 email 字段，脚本会退回按名字比、
   不误报；第二天重新生成后自动带上。

### 边界

- 面板 `BING_ACCOUNTS` 里**必须写 email**（`load_accounts()` 本来就强制校验，缺了会直接报错）；
- 邮箱大小写不敏感，两端都转小写；
- 多账号仍可能出现「跨号词表零星重合」，那是指采/直采的设计，与身份无关。
- 此时若容器没给邮箱，仍会退回按 `name`（目录名）比一次——**这条退路已由 1.3.15 去掉**。

---

## v1.3.13 · 2026-12-07（脚本本体 + zy.py：单账号「兜底池」不再误报）

> `microsoft-rewards.user.js` 1.3.12 → **1.3.13**（12469 行 / `f96297d1`，纯 LF）
> `tools/zy.py` 1.2.27 → **1.2.28**（6814 行 / `125c5bad`，纯 LF）
> 远端 raw 应与本地同指纹。两个文件要一起换：只换一边，日志会退回旧文案。

### 线上现象

```
[14:07:59] [long] [info] 🔥 使用容器搜索词：60 条 / 23 组话题链
           （⚠️ 没拿到本账号的，用的是 long 的兜底池，来源 AI 生成）
```

只有一个账号（`long`），却天天提示「没拿到本账号的」。

### 根因

`zy.py` 的 `_default` 是**直接把第一个账号的文件内容复制过去**，连 JSON 里的 `"name"`
字段都不改。脚本按自己记的账号名请求 `/zy-hotwords.json?name=X`，没命中就退回 `_default`，
于是拿到「名字写着 long 的内容」，一比就报「用的是 long 的兜底池」。

**单账号时这份内容其实就是该账号的 60 条词，实际使用完全正确**——纯粹是日志误导。
真正的问题在另一头：脚本本地记的账号名（`Config.accountName`）和容器里的账号名对不上，
所以请求永远不命中；一旦有第二个账号，这种「名字对不上」就会真的拿到别人的词。

### 改了什么

| 文件 | 改动 |
|---|---|
| `zy.py` | 词文件 payload 新增 `"accounts": 账号总数`；`_default` 写入 `"fallback": true` + `"fallbackFrom": 首个账号名` |
| 脚本 | 读到 `fallback && accounts === 1` 时判定「兜底池即本账号的词」，不再报 ⚠️，并把本地记错的账号名**纠正成服务端名字**（写回 `Config.accountName`） |
| 脚本 | 多账号仍照旧警告，但日志里补上自己的名字：`⚠️ 没拿到本账号（xxx）的，用的是 yyy 的兜底池`，方便排查 |

### 怎么验证

下次启动看那一行：

- 单账号应变成 `（账号 long（单账号，兜底池即本账号的词），来源 AI 生成）`，**没有 ⚠️**；
- 若仍带 ⚠️，说明账号数 > 1，此时日志会显示你自己记的名字，按它去面板核对 `BING_ACCOUNTS` 的 `name`；
- 纠正之后（脚本会把名字写回 GM），再下一轮应该直接命中自己的文件，连「兜底」字样都不出现。

### 兼容

旧版 zy.py 不下发 `fallback` / `accounts`，脚本按原逻辑走（仍然会报那句 ⚠️）；
新版 zy.py 配旧脚本则只是多了两个没人读的字段，无影响。

---

## v1.1.7 · 2026-12-07（仅 sc_deploy.py：修「扩展页面失效导致静默更新/授权失败」）

> `tools/sc_deploy.py` 1.1.6 → **1.1.7**（2768 行 / `210b356e`，纯 LF，远端 raw 应与本地同指纹）。

### 线上现象

部署阶段日志固定两行：

```
INFO |    ❌ 开启「静默更新」失败 — 更新时可能只提示、不自动安装
INFO |    [!] [扩展页面] 授权失败: 页面脚本异常: TypeError: Cannot read properties of undefined (reading 'local')
```

### 根因

扩展被 reload 或更新之后，**旧的扩展页面会变成「僵尸页」**：`chrome` 对象还在、
`chrome.runtime.id` 还能读到（所以旧的有效性校验判它「通过」），但 `chrome.storage`
已经变成 `undefined`。于是：

- `set_silent_update()` 往 `storage.sync` 写 → 返回错误字符串 → 判失败，日志报「开启静默更新失败」；
- `grant_cookie()` 的脚本第 5 行 `chrome.storage.local.get(null)` → 抛 `reading 'local'`。

两行日志是**同一个坏页面**造成的。`_valid_ext_page()` 以前只验 `chrome.runtime.id`，
挡得住 404 错误页，挡不住僵尸页。

### 改了什么

| 位置 | 改动 |
|---|---|
| 新增 `_ext_page_state()` | 返回 `ok` / `zombie` / `bad`：`ok` = runtime.id + storage.local 都有 |
| `_valid_ext_page()` | 改为 `state == "ok"`，僵尸页不再算有效 |
| `ext_page_ws()` | 撞到僵尸页**直接关掉**并打一行提示，然后走「新开页面」路径——不再每一轮都抓到同一个坏页面 |
| `set_silent_update()` | 加 service worker 兜底通道：页面写不进 `storage.sync` 就换 SW 再写一次（同一个 storage 区，等价） |
| `_GRANT_COOKIE_JS` | 开头先探 `chrome.storage`，不可用就返回「当前页面 chrome.storage 不可用（扩展可能刚重载）」，不再抛看不懂的 TypeError |

### 怎么验证

- 真机：下次启动若还有僵尸页，日志会出现 `[!] 关掉失效的扩展页面（扩展重载后 storage 已不可用）`，
  随后「静默更新」与 Cookie 授权都应正常；
- 若页面实在写不进，会出现 `· 静默更新开关经 service worker 写入`；
- 授权那行从 `页面脚本异常: TypeError...` 变成可读的中文原因（或直接成功）。

### 影响

签到本身不受影响（Cookie 授权一直有 SW 兜底通道）。只有「静默更新」这一项会因坏页面永久失败，
表现为脚本有新版本时只提示、不自动装。

---

## v1.2.27 · 2026-12-07（仅 zy.py：词源按账号数线性放大，每号保底够）

> `tools/zy.py` 1.2.26 → **1.2.27**（6802 行 / `c567bfef`，纯 LF，远端 raw 应与本地同指纹）。

### 改了什么

| 位置 | 改动 |
|---|---|
| 新增 `AI_POOL_RATIO` | 词源冗余倍数，默认 **1.4**：`want = 每号配额 × 账号数 × 1.4`（下限仍保 `每号配额+15`） |
| `AI_POOL_WORDS` | 默认 `240` → **`0`**（不再当固定下限，只留作老配置的兼容兜底） |
| `_ai_hotwords()` | 素材条数从固定 `AI_FEED_N` 改成 `max(AI_FEED_N, want)`，受池子长度封顶 |
| `AI_FEED_N` 语义 | 从「固定喂多少条」变成「至少喂多少条」 |

按每号 30 条（AI 24 + 直采 6）算，实际要的词源条数：

| 账号数 | 1 | 2 | 3 | 4 | 6 | 8 |
|---|---|---|---|---|---|---|
| 要 AI 生成的候选 | 39 | 67 | 101 | **134** | 202 | 269 |
| 实际喂的素材 | 120 | 120 | 120 | 134 | 202 | 269 |

### 为什么改

`AI_POOL_WORDS=240` 是个**写死的绝对条数**，跟账号数没关系：1 个号实际只用 24 条 AI 词，
却要求模型写 240 条——prompt 变长、输出变长，更容易 `finish=length` 被截断，然后白发一次
放大预算的重试；而 8 个号时 240 又不够分。两头都不对。

改成按账号数线性放大之后，1 号只要 39 条（省 token、更快、更不容易截断），4 号 134 条，
8 号 269 条，每个号都拿到「自己的配额 + 40% 富余」。

素材同步放大是必须的：要 134 条词却只喂 120 条标题，模型除了编没有别的办法。

### 验证

打桩（每号 30 条、AI 恰好给 `want` 条）跑 1/2/4/6/8 个账号：

- 每号都是 30 条，**组链重复 0，非直采跨号重复 0**；
- `want` 与素材条数如上方表格；8 号时 `max_tokens` 需求 6994，仍在 8192 内；
- 日志 `🤖 AI 生成 N 条 / M 组链（词源目标 K 条…）` 里的 K 应等于上表「要 AI 生成的候选」。

### 配置提醒

`AI_CONFIG` 里若还写着 `"pool_words": 240`，它会**继续生效**并盖过新公式（那是老参数的绝对
下限）。想用新逻辑就把这行删掉，或改成 `"pool_ratio": 1.4`。

---

## v1.2.26 · 2026-12-07（仅 zy.py：除直采外，各号词表完全互斥）

> `tools/zy.py` 1.2.25 → **1.2.26**（6793 行 / `6d112829`，纯 LF，远端 raw 应与本地同指纹）。

### 改了什么

| 位置 | 改动 |
|---|---|
| `_distribute()` | 新增 `disjoint` 开关。热搜兜底分发改成轮转派发（每词只发一个号）；直采仍走原来的「允许重叠」 |
| `_distribute()` 调用 | 兜底模式 `disjoint=True`；直采候选 `disjoint=False`（不变） |
| 收口补齐 | 补齐词跨号互斥：`used_fill` 记已补过的词，另把「别的号已拿走的非直采词」整批排除 |
| 同上 | 直采词从「别的号占用的词」里剔除 —— 直采放行，不能因为它挡住后一个号的补位 |

### 为什么改

v1.2.25 只锁了「链不重复」，但词表里还有两处会跨号重复：
1. **收口补齐**：每个号各自 `random.shuffle(fill)` 再挑，池子里同一个词可能被两个号补到尾部；
2. **热搜兜底**（AI 挂了/没 key）：`_distribute` 本来就是「允许重叠」，只要求集合不完全相同，
   池子够时几个号的词表能重到一半。

用户口径：**直采词放行**（每号从同一批热搜实体词里各抽 20%，同源是设计的一部分），
**其余全部互斥**——链词、热搜补齐词、AI 原始词交叉都不能重复。

### 怎么验证

- 日志没有变化（这一版不新增日志行）；判定靠词表本身：
- 打桩（4 号 / per=30 / 池 320）：AI 给 240 条时跨号重复 6 条、给 60 条时 13 条，
  **全部落在 `meta["direct_words"]` 里，非直采重合 0**；AI 全挂的纯热搜模式跨号重复 **0** 条
- 1 / 2 / 4 个号回归：每号都 30 条，组重复 0，直采 6 条/号
- 纯热榜预演：`✅ 完整：2 个账号 × 30 条 = 60 条，无重复`

> **⚠️** 覆盖顺序未变：`AI_CONFIG` > 环境变量 > 内置默认。容器要替换 `zy.py` 并重启任务。

### 影响文件

- `tools/zy.py` 1.2.25 → 1.2.26（6793 行 / `6d112829`，纯 LF）
- `README.md`（话题链一节补「除直采外跨号完全互斥」）

---

## v1.2.25 · 2026-12-07（仅 zy.py：多账号的话题链绝不重复）

> `tools/zy.py` 1.2.24 → **1.2.25**（6762 行 / `88d15dc0`，纯 LF，远端 raw 应与本地同指纹）。

### 改了什么

| 位置 | 改动 |
|---|---|
| `_distribute_chains()` | 整个函数重写：所有链一次性打乱，逐条发给「当前拿得最少、还放得下」的号，**每条链只发一次** |
| 同上 | 不再用「每个号各自 random 抽 + 只在整表相同时重抽」，也不再按 72%~95% 随机缩量 |

### 为什么改

链是「先搜 A，再搜 A 的追问」的一串连续行为。旧写法里每个号各自 `random.shuffle` 同一批链，
只保证「整张词表不完全相同」——**同一条链被两个号同时抽中是常态**。两个号同一天走出一模一样
的一串搜索，比词表部分重叠显眼得多，等于账号立刻成对。

新分法（轮转派发）：
- 每条链只发给一个号 → 任意两个号的链集合**不相交**；
- 每次挑「已分到词数最少」的号 → 池子不够时也是均分，不会有号一条链都分不到；
- `counts[i] + len(ch) <= per` 放不下就跳过，不硬塞（否则收口要先补再裁）；
- 链总词数不足 `号数×per` 时，各号链少几条，缺口由热搜**单条**词补齐 —— 补的是单条词、
  不是链，所以「链不重复」在任何情况下都成立。

### 怎么验证

- 日志：`🤖 AI 生成 240 条 / 120 组链（词源目标 240 条…）`，每号 `✅ acc 30 条 / 10 组链`
- 打桩（4 号 / per=30 / AI 给 240 条）：每号 30 条，组/号 9~10，**组重复 0、真链重复 0、链词跨号撞词 0**；
  词表两两重复 0~6 条（那部分是直采的单条热搜词，不是链）
- 链不够时（AI 只给 60 条）：组/号 14~17（含热搜单条），组重复仍 0，每号照样 30 条
- 想自己核对：`python tools/hotwords_probe.py` 打印的词表里，两个号出现同一条 `A | B` 就是没生效

> **⚠️** 覆盖顺序未变：`AI_CONFIG` > 环境变量 > 内置默认。容器要替换 `zy.py` 并重启任务。

### 影响文件

- `tools/zy.py` 1.2.24 → 1.2.25（6762 行 / `88d15dc0`，纯 LF）
- `README.md`（话题链一节补「多账号绝不共用同一条链」）

---

## v1.2.24 · 2026-12-07（仅 zy.py：每号 30 条，词源池单独放大到 240）

> `tools/zy.py` 1.2.23 → **1.2.24**（6772 行 / `aab8848b`，纯 LF，远端 raw 应与本地同指纹）。

### 改了什么

| 位置 | 改动 |
|---|---|
| `AI_WORDS_PER_ACCOUNT` 默认值 | 100 → **30**：每号最终拿多少条（＝这个号一天搜几次） |
| 新增 `AI_POOL_WORDS` | **240**：词源池目标条数，**和每号条数彻底分开**；`0` = 按老公式自动、不加下限 |
| `_build_word_mapping()` | `want = max(老公式, AI_POOL_WORDS)`，池子不再跟着 per 缩水 |
| `_build_word_mapping()` | 新增 `total_need = n_ai × 号数`，"AI 给出几条" 的告警/补齐门槛从单号配额改成总需求 |
| 热搜兜底目标 | `per` → `per × 号数 × 1.15`，AI 全挂时不会四个号共用 34 条 |
| 日志 | `🤖 AI 生成 …` 里带上「词源目标 N 条」，`meta["want"]` 可被预演工具读到 |

### 为什么改

上一版把 `want` 写成 `每号 AI 配额 × 账号数 × 0.8`，池子大小跟每号条数绑死。于是
「每号只要 30 条」时，4 个账号的池子只剩 `24×4×0.8 ≈ 76` 条，**四个号从 76 条里各挑 24 条**，
两两重复必然一大片——省下的 token 换来的是一模一样的词表。

现在池子单独定 240 条：AI 一次生成 240 条候选，每个号只从里面挑自己那 24 条（+6 条直采 = 30）。

### 实测（打桩，4 个账号 / per=30 / 池子 240）

| AI 实际给 | 每号 | 两两重复 | 4 号合计不重复 |
|---|---|---|---|
| 240 条（要求量） | 30（AI 24 + 直采 6） | **2~7 条** | 97 / 120 格位 |
| 只给 60 条 | 30（热搜补齐） | 10~12 条 | 70 / 120 |

对比：按老的绑定公式（池子 76 条）两两重复会到 40 条以上。

### 怎么验证

- 启动行：`🔤 每日搜索词：每账号 30 条（AI 24 + 直采 6），共 4 个账号`
- 生成行：`🤖 AI 生成 240 条 / 120 组链（词源目标 240 条，…）` —— 「生成」接近「词源目标」才说明池子够
- 每号收口行：`✅ acc1 30 条 / 12 组链`
- 若出现 `AI 只给了 N 条（4 个账号共需 96 条）`：模型没给够，池子会靠热搜补，重复会上升（仍不会完全相同）
- `⚠️ 有 N 个账号的词表完全相同` 不该再出现

> **⚠️ 覆盖顺序**：`AI_CONFIG` > 单项环境变量 > 内置默认。面板里若还写着 `"words_per_account": 100`，
> 改默认值不生效——改成 30（或删掉这行）；`pool_words` 同理，不写才用默认 240。

### 影响文件

- `tools/zy.py` 1.2.23 → 1.2.24（6772 行 / `aab8848b`，纯 LF）
- `tools/ai-config.example.json`（`words_per_account` 30、新增 `pool_words` 240）
- `README.md`（默认值表新增 `AI_POOL_WORDS` 行、示例 JSON、完整度示例；版本表自动同步）

---

## v1.2.23 · 2026-12-07（仅 zy.py：素材 90→120 条、每号 60→100 条、素材改按平台分层抽样）

> `tools/zy.py` 1.2.22 → **1.2.23**（6758 行 / `33731859`，纯 LF，远端 raw 应与本地同指纹）。

### 改了什么

| 位置 | 改动 |
|---|---|
| `AI_FEED_N` 默认值 | 90 → **120**：喂给 AI 的热榜素材条数 |
| `AI_WORDS_PER_ACCOUNT` 默认值 | 60 → **100**：每账号生成多少条搜索词 |
| `_fetch_hot_pool()` / 新增 `_POOL_PLAT` | 建池时记下每条词的出处：`{词: (平台名, 在该平台热榜的序号)}` |
| 新增 `_stratified_sample()` | 素材不再 `pool[:N]` 切一刀，改为按平台分层抽：每个平台先保头条，再按平台轮转补齐，抽完打散 |
| `_build_word_mapping()` | "够了就停"的门槛由 `n_ai`（每号配额）改成 `want`（本次真正要的量），模型不会给到一半就收工 |
| `_ai_one_provider()` | `max_tokens` 加天花板保护；预算已到上限且思考没开的截断，不再白发一次重试 |

### 为什么改

**现象**：AI 出的词偏成影视/八卦/游戏，技术类（掘金、IT之家）几乎不出现。

**根因是 `pool[:90]`**：池子出门前 `random.shuffle` 过，前缀在「条数」上是随机的，但小平台
一天就几行——实测某天 401 条池子里，B 站 84 条、掘金 28 条、IT之家只有 6 条。随机前缀里
IT之家平均只进 1.8 条，经常一条都没有。不是「筛掉了」，是根本没摆到模型面前。

**为什么加大到 120/100**：60 条/号 分给 2 个账号时 AI 侧配额只有 48、`want=76`，
去重和分链损耗后尾部全靠热搜池补，两号词表容易撞成一片（日志里
`⚠️ 有 N 个账号的词表完全相同` 就是这么来的）。100 条/号 + 120 条素材后 `want=128`，
总需求 160 条，够分。

**还有一个「给到一半就收工」的坑**：`_ai_hotwords(need=n_ai)` 里 `need` 是「够了就别再问
下一个模型」的门槛，取的是**每号配额**（48/80），可两个号实际要 96/160 条。模型给到门槛就
停手，剩下的一半只能拿热搜原句补——词表看着是满的，一半是「XX官方回应XX」这种。
现在门槛改成 `want`（本次真正要的量），不够就把降级链的下一个模型也问一遍，取多的那份。

### 怎么验证

- 启动行：`🔤 每日搜索词：每账号 100 条（AI 80 + 直采 20），共 2 个账号`
- 生成行：`🤖 AI 生成 N 条 / M 组链（…）`，N 在 100~130 属正常（`want=128`，模型给八成上下）
- 完整度：`hotwords_probe.py` 末尾 `✅ 完整：2 个账号 × 100 条 = 200 条，无重复`
- 素材多样性：AI 词里开始出现技术/读书/游戏类话题，不再清一色影视八卦
- 分层抽样实测（15 平台 / 401 条池子抽 120 条）：掘金 9 条、IT之家 3 条、豆瓣电影 7 条，
  每个平台都有份；改前 `pool[:120]` 里 IT之家期望只有 1.8 条

> **⚠️ 覆盖顺序**：`AI_CONFIG` > 单项环境变量 > 内置默认。容器里若 `AI_CONFIG` 里已经写了
> `"words_per_account": 60`，改默认值**不生效**——去面板把那个字段改成 100，或者直接删掉这行
> 用默认。`feed_n` 同理（写死了 90 会继续喂 90 条）。

### 影响文件

- `tools/zy.py` 1.2.22 → 1.2.23（6758 行 / `33731859`，纯 LF）
- `tools/ai-config.example.json`（示例 `words_per_account` 60 → 100，补 `feed_n: 120`）
- `README.md`（默认值表、素材说明段、示例 JSON；版本表由 `tools/version_sync.py` 自动同步）

---

## v1.3.12 · 2026-12-07（脚本本体：彻底移除旧 PC 签入接口，净 -76 行）

> `microsoft-rewards.user.js` 1.3.11 → **1.3.12**（12455 行 / `1ccd9026`，LF 换行，远端 raw 与本地同指纹）。

### 改了什么

删掉不再被受理的旧 PC 签入通道，连带它专用的两个方法：

| 删除项 | 说明 |
|---|---|
| `API.signPC()` | `POST rewards.bing.com/api/reportactivity`，`id=Gamification_DailyCheckIn`，恒回 401 |
| `API.reportActivity()` | 只被 `signPC` 调用 |
| `API.getRequestVerificationToken()` | 也只被 `reportActivity` 调用（从 rewards 页面抓 `__RequestVerificationToken`） |
| `doSign` 里的补发分支（15 行） | 含 `randomDelay(3000,8000)`、`if (appPoint < 0) pcPoint = await API.signPC()`、`💻 PC 签入：跳过…` 那行，压成 4 行注释 |
| `state.pc401` 及其唯一读取点 | 阅读任务里 3 行。该标记只由 `signPC` 置 true，删了就永远不会真，留着是死代码 |

净 -76 行。签入现在只有一条路：`API.signApp()` → `dapi/me/activities`（`type: 103`）。

### 为什么可以整段删（而不是留兜底）

1.3.11 留了「应用通道没分就补发一次」的分支，前提是假设接口以后可能恢复。本轮核实把这个前提否掉了：

`rewards.bing.com/api/reportactivity` **这个端点本身没下线** —— `claimCardWeb()` 的最后兜底至今仍在用它领活动卡（同一 URL、同一套 headers，只是 `id` 换成 `card.offerId`），日志里 `🟢 网页通道领取成功` 就是它的成绩。真正被下线的只是 `Gamification_DailyCheckIn` 这一个 activity id：签到已迁到 DAPI `type=103`，旧端点不再受理它。

所以「接口恢复后补发」是伪需求：`appPoint < 0` 时补发那一发，最好的结果也是 401；最坏是在 App 通道偶发抖动时多打一行看着像故障的日志。删掉不损失任何可得的分。

### 怎么验证

重启后（校准装到 1.3.12）：

- 正常日：`📱 App签入静默成功 +5积分` → `🔵 签入任务完成！总积分 +5`，**两行结束**；不再出现 `💻 PC 签入…` / `PC签入失败: HTTP 401`。
- 当天已签过：`📱 App签入已确认，无新增积分` → `🔵 签入任务完成！总积分 +0`。
- App 通道真失败：`🔴 App签入失败: …` → `🟡 签入失败，稍后重试`（`signTimes` 累加，最多 3 次）。
- `🟡 PC 会话不可用（只影响 PC 通道任务）` 也不会再出现 —— 它依赖 `state.pc401`。

打桩过了三个分支，并在桩里把 `signPC` 换成「一被调用就抛错」：没抛，说明没有任何残留调用点。

### 影响文件

- `microsoft-rewards.user.js` 1.3.11 → 1.3.12（12455 行 / `1ccd9026`，纯 LF）
- `README.md` 版本表（`tools/version_sync.py --write` 自动生成）

---

## v1.3.11 · 2026-12-07（脚本本体：两条常年 401 的话术与省流，功能一分没丢）

> `microsoft-rewards.user.js` 1.3.10 → **1.3.11**（12531 行 / `fdbb3f34`，LF 换行，远端 raw 应与本地同指纹）。

### 现象

每轮（或每天一次）日志里固定两条：

```
🟡 PC签入失败: HTTP 401，用时 1.10 秒
   getuserinfo 已失效（401）：活动卡片改用 earn 页解析，不影响任务
```

看着像两个坏掉的接口，其实是同一种情况。

### 根因（两条都是微软侧接口下线，不是本脚本的鉴权问题）

- `POST rewards.bing.com/api/reportactivity`（旧 PC 签入 `Gamification_DailyCheckIn`）自 2026-11 起
  对已登录账号也回 401。**每日签入这一分现在由应用通道 `dapi/me/activities`（`type: 103`）记账**，
  12-07 那轮 `📱 App签入静默成功 +5积分` 就是它；同一个 401 从来没影响过 `📅 签到 · ✅ 连签 N 天`。
- `GET rewards.bing.com/api/getuserinfo` 同样下线，回的是 HTML 错误页。它原本只是卡片来源之一，
  现在 earn 页的 flight 数据（`self.__next_f.push`）+ `data-offer-id`/`data-hash` 兜底已经完全覆盖。

结论：**这两条都修不了，也不需要修**（服务器端不给了，代码这边没有可改的鉴权参数）；
能改的是「别再发这个注定失败的请求、也别把它写成故障」。

### 改法

1. `doSign()`：应用通道拿到分（`appPoint >= 0`）就不再发 PC 签入，改记一行
   `💻 PC 签入：跳过（签到已由应用通道记账）`；只有应用通道没拿到分才补发一次。
2. `signPC()`：万一补发时还是 401，改记 `💻 PC 签入接口已下线（HTTP 401）：签到分由应用通道记账，这一项无需处理`，
   24 小时最多一行；非 401 的真失败（如 500）仍然报 `🟡 PC签入失败`。
3. `discoverCards()`：删掉整块 `getuserinfo` 调用（64 行）与 `sources.getuserinfo` 标记，
   「今天没卡 / 没读到」的判定改看 `sources.flight`。每轮少一个必然 401 的请求。

### 影响文件

- `microsoft-rewards.user.js` 1.3.10 → 1.3.11（12531 行 / `fdbb3f34`）
- `README.md` 版本表（`tools/version_sync.py --write` 自动生成）

### 验证

下一轮唤醒（或重启后第一轮）看这两处：

```
📱 App签入静默成功 +5积分
💻 PC 签入：跳过（签到已由应用通道记账）      ← 不再出现「PC签入失败: HTTP 401」
🧩 成功获取 N 个可执行卡片                    ← 不再出现「getuserinfo 已失效（401）」
```

一旦哪天微软把 PC 签入接口恢复，`appPoint < 0` 的分支仍然会去发一次，不会漏。

---

## v1.3.10 · 2026-12-07（脚本本体：收尾时段不再报假的「几点开下一轮」）

> `microsoft-rewards.user.js` 1.3.9 → **1.3.10**（12569 行 / 本地 `ccef41df`）。

### 现象

12-07 18:09:20 本轮结束，日志写「休息 1 个唤醒槽：约 51 分钟后（19:00）开下一轮」，实际 18:30 就开跑了。

### 根因

`decide()` 在收尾时段（默认 18 点后）直接返回「不休息」，而本轮结束那句预测是按休息槽算的，两套口径没对齐。代码注释里其实早就写了「18 点后的唤醒由 decide 直接放行，这里的值不会被用上」，但预测文案照旧按槽算，于是报了个到不了的时刻。

### 改了什么

轮末判定一次「下一次唤醒是否已在收尾时段」：是，就报真实那次唤醒（`18:30 那次唤醒直接开跑（不再排休息）`）；否则照旧报「休息 N 槽 / 几点开下一轮」。休息逻辑与 `decide()` 一行未动。

### 怎么验证

- 18 点后结束的轮：`💤 本轮结束，收尾时段：19:30 那次唤醒直接开跑（不再排休息）`
- 18 点前结束的轮：仍是 `💤 本轮结束，休息 1 个唤醒槽：约 48 分钟后（16:00）开下一轮`

---

## v1.3.9 · 2026-12-07（脚本本体：每日活动的 ✅ 改成看当天成绩）

> `microsoft-rewards.user.js` 1.3.8 → **1.3.9**（12563 行 / 本地 `90b0d2eb`）。

### 现象

12-07 的汇总里，`✨ 每日活动` 在 16:03 那轮是 ✅（日志「每日活动已全部完成」），从 17:00 起每轮又变回 ⏳，于是「达标 4/5」一路不变，`还差 1 项` 也一直挂着。

### 根因

每日活动是「当天一次」的，补漏轮不重跑，`dailySetRes` 必然是 `null`；而达标判定写的是 `dailyOk = !!dailySetRes`，只看本轮结果 —— 做完的项因此在下一次汇总里「反悔」。其它项（签到 `signDate`、活动卡片 `promosDate`、阅读/搜索看服务端进度）都是当天持久口径，只有这一项漏了。

**连带后果比显示难看严重**：zy.py 的停滞判定拿这条汇总当读数，19:03 已经数到「连续 2 轮没变化」，19:30 那轮就会以「停滞」关掉浏览器并推一条假的账号止损通知 —— 而那时 PC 60/60、阅读 30/30、每日活动早就做完了。

### 改了什么

1. 达标判定改为三选一：本轮真跑过就以本轮结果为准（`false` 时不被旧标记盖掉）；没跑过则认当天成功标记 `Config.dailySetDay`，或已交卷记录 `RoundPlan.oneshotDone("每日活动")`。后者是为了让**升级当天**也能立刻纠正 —— 今天的成功发生在 1.3.8 里，那时还没有 `dailySetDay`。
2. 跑成功时写一次 `Config.dailySetDay`（按 `Utils.getTodayNum()`）。
3. 补漏轮的展示补一句「今日已完成」，否则只有一个 ✅ 看不出是刚做的还是早就做完的。

`markOneshotDone("每日活动")` 的时机没动（成功失败都标记，保持原有「当天不重试」的重试语义）。

### 怎么验证

补漏轮的汇总应是 `✨ 每日活动 · ✅ 今日已完成`，`达标 5/5`，`今日任务已全部完成！`，随后 zy.py 收到结束报告关掉该账号浏览器 —— 而不是「连续 N 轮进度没变化 → 判定停滞」。

---

## v1.2.22 · 2026-12-06（仅 zy.py：空转轮不再计入停滞判定，脚本本体一个字没动）

> `tools/zy.py` 1.2.21 → **1.2.22**（6679 行 / `0af280e9`，LF 换行，远端 raw 与本地同指纹）。

### 现象

12-06 17:01 打出这行：

```
⏳ 账号 long 连续 2 轮进度没变化（达标 4/6 · 阅读 12/30 · PC 60/60 · 总积分 2773 · 今日 +1482 · 还差 2 项），再连续 1 轮仍无进展就判定停滞
```

再有一轮读数不变，就会走 `_on_account_done(ok=False)` 把浏览器关掉，这个账号当天就结束了。而它其实没卡住：PC 早上就跑满 60/60、Edge 已判定暂停、月度计划本月无任务，唯一能动的「阅读」还剩 6 篇，但**每轮份额 1/3 概率掷到 0**，16:04 和 17:00 那两轮恰好都掷到 0。

### 根因

两套逻辑各自都对，撞在一起才出事：

- zy.py 的停滞判定是早期写的，那时每轮份额固定 ≥1，读数几乎必然变化；
- 脚本 v1.3.2 起改成「每轮随机份额、允许 0」（`searchShare()` / `readShare()`），空转轮从异常变成了常态。

`_waiting_only_gap()` 只把「Edge / 月度计划」当等待型白名单，阅读和搜索都算实质任务，于是空转轮照样累计。

### 改了什么

只加了一个「本轮是不是空转」的标记，判定阈值和关浏览器流程一行没动：

1. 读到 `🎲 本轮阅读份额掷到 0…` / `🎲 本轮搜索份额掷到 0…` 就记一笔（`_RE_IDLE`）；
2. 这轮的汇总行到了，把停滞计数清零，并把比对用的 `sig` 置空 —— 让**下一轮按「第一次见」重新数**，空转轮自己也不占一个计数位。只清零不清 `sig` 的话，下一轮仍会算成「连续第 2 轮」，3 轮阈值变成 4 轮，等于没豁免；
3. 新一轮 `本轮进入执行流程` 时顺手清掉残留标记，防止某轮半路被掐断后标记漏到下一轮；
4. 只有「确实把计数降下来」时才打一行日志，避免每个空转轮都刷屏。

`_RE_IDLE` 只认「份额掷到 0」这个措辞，**不认**其它「本轮跳过」——月读拉取失败、桌面任务拿不到 earn 页、国际版缺 UserId、出口探测未通过、真实浏览没开出标签页，这些是真失败，照旧计数（打桩已验证这 6 种文案不会误命中）。

### 怎么验证

下次再遇到空转轮，日志里会是这两行（不再有「连续 N 轮进度没变化」）：

```
🎲 本轮阅读份额掷到 0（还剩 6 篇，留给后面的轮）；本轮跳过阅读
🌙 账号 long 本轮份额掷到 0（空转轮），停滞计数 1 → 0：这项脚本按设计就没碰，不算没进展
```

真停滞（连续 3 轮都试了但读数不变）依然会关浏览器，提示语和以前一样。

### 打桩结果（7 组，全过）

连续 5 个空转轮 → 计数恒为 0、无提示、不关；无标记的 3 轮不变 → 第 3 轮照旧关；空转夹在中间 → 清 0 后必须重新数满 3 轮；只剩 Edge/月度缺口连续 5 轮 → 无提示；读数真变了 → 归零；空转与失败交替 → 失败轮照旧 3 轮关门。

---

## v1.3.8 · 2026-12-06（脚本本体：关掉「Edge 浏览连签」）

> `microsoft-rewards.user.js` 1.3.7 → **1.3.8**（12546 行 / 本地 CRLF 副本 `5737eda2`）。

### 为什么关

1. **这个账号根本没有这个活动**。日志里长期 `Edge 浏览连签：0/30 分钟`，
   上报请求 `code=0` 被接受、但回读 `minutesProgress` 从不推进 → 脚本自己已判「不认账」，
   每天第一次尝试就 `giveUp`，之后每轮只是空等一个 30 分钟的计费窗口。
2. **它把停滞判定喂满了**。汇总行里它永远是 `⏳ 0/30`，读数因此长期不变；
   zy.py 的 `SC_STUCK_READS`（默认连续 3 轮读数完全一样就关浏览器）会把这个「永远不动的项」
   当成卡死。今天 17:01 已经数到第 2 轮，再一轮就会关浏览器。
3. 关掉之后分母也少一项（`达标 4/6` → `4/5`），读数签名变化会让停滞计数立刻归零。

### 改动

- UserConfig `Tasks.edge.default`：`true` → `false`（只对新 profile 生效）。
- 新增一次性迁移 `Config.policyApplied.v138`：把老 profile 的 `Tasks.edge` 显式写 `false`。
  老 profile 的 GM 存储里已经写死 `true`，**只改 default 是无效的**（1.0.7 踩过这个坑）。
  迁移带版本标记，只跑一次 —— 以后在面板手动勾回来不会被反复覆盖。

### 影响文件

- `microsoft-rewards.user.js` 1.3.7 → 1.3.8（12546 行 / 本地 CRLF 副本 `5737eda2`）
- `README.md` 版本表（`tools/version_sync.py --write` 自动生成）

### 怎么验证

下一轮唤醒的日志里应该出现：

- `⏭️ Edge 浏览连签已在设置里关闭，本轮跳过（Tasks.edge=关闭）`
- 汇总行 `🌐 Edge 浏览连签 · ⏭️ 已关闭`，同时 `达标 4/5`（不再是 4/6）

如果仍显示 `⏳ 0/30`，说明迁移没跑到 —— 检查 `Config.policyApplied.v138` 是否为 `true`，
或者面板里 `Tasks.edge` 是不是又被勾上了。

### 想恢复

面板重新勾选「Edge 浏览连签」即可，迁移已跑过不会再关它。届时当天从 0 重新累计。

---

## v1.3.7 · 2026-12-06（脚本本体：休息文案改成「几点真正开跑」）

> `microsoft-rewards.user.js` 1.3.6 → **1.3.7**（12531 行 / 本地 CRLF 副本 `6e7777d5`）。

### 现象

12-06 16:04 跑完一轮后日志写「空 1 个唤醒槽（约 30 分钟）再开下一轮」，
但实际上 16:30 那次唤醒只打了一行 `🔑 Cookie 权限正常`、不开浏览器，**17:00 才真正开跑**，
从结束到开跑隔了 55 分钟。看着像「说好 30 分钟，怎么快一小时」。

### 根因

不是逻辑错，是**口径错**。`restSlots` 的单位是「跳过几次 cron 唤醒」，不是「停多少分钟」：

- 本轮在 16:04 结束，下一个唤醒刻度是 **16:30**，这才是「1 个槽」；
- 跳过 16:30 → 真正开跑是 16:30 + 30 分钟 = **17:00**；
- 旧文案按 `restSlots × 30` 算，等于只数了「跳过的槽」，没算本轮结束所在那半个槽的剩余。

所以才会有「休 1 槽 = 30 分钟」和「实际 55 分钟」的落差。休 2 槽时同理是 85 分钟，
这也正是之前把中断阈值（`Config.resumeGap`）从 45 提到 90 的原因。

### 改动

- `Sched` 新增 `hm(ts)`：只输出 `HH:MM`，跨天补「次日」，避免整行日期太长。
- 「本轮结束」那行：`空 N 个唤醒槽（约 N×30 分钟）` → `休息 N 个唤醒槽：约 X 分钟后（HH:MM）开下一轮`，
  X 按 `下一次唤醒 + N×30 − 现在` 实算。
- 「轮间休息中」那行：把「后面还有 N 个槽、约 N 分钟」换成「HH:MM 开跑」；
  最后一槽那句从「下一次唤醒正常开跑」改成「下一次唤醒 HH:MM 正常开跑」（不写时刻等于没说）。

### 影响文件

- `microsoft-rewards.user.js` 1.3.6 → 1.3.7（12531 行 / 本地 CRLF 副本 `6e7777d5`）
- `README.md` 版本表（`tools/version_sync.py --write` 自动生成）

### 怎么验证

下一次跑完一轮，日志尾部的 💤 行应该是：

- `本轮结束，休息 1 个唤醒槽：约 55 分钟后（17:00）开下一轮`
- 之后那次唤醒：`轮间休息中（这是最后一个休息槽）：下一次唤醒 17:00 正常开跑，不打开浏览器、不发任何请求`

打桩对照（16:04:36 结束）：

| 场景 | 下次唤醒 | 开跑 | 原文案 | 新文案 |
| --- | --- | --- | --- | --- |
| 休 1 槽 | 16:30 | 17:00 | 约 30 分钟 | 约 55 分钟（17:00） |
| 休 2 槽 | 16:30 | 17:30 | 约 60 分钟 | 约 85 分钟（17:30） |
| 21:47 结束休 1 槽 | 22:00 | 22:30 | 约 30 分钟 | 约 43 分钟（22:30） |

只是文案，休息逻辑一行没动。

---

## v1.3.6 · 2026-12-06（脚本本体：修 UserConfig 里的 YAML 语法错误，v1.3.5 装不上）

> `microsoft-rewards.user.js` 1.3.5 → **1.3.6**（12507 行 / `b9816e63`）。

### 现象

12-06 15:19 重启后，`zy.py` 开跑前校准发现源站 v1.3.5、当前 v1.3.4，连续 3 次更新全部失败，
最后放弃（`⚠️ 账号 long 脚本更新未完成：版本没变`）。两条更新路径都卡住：

```
[!] 直接覆盖安装未生效（installByCode 失败: RPC 错误 -1:
    Plain value cannot start with directive indicator character % at line 22, column 15:
        unit: %
              ^
），回退到静默更新路径…
[!] 静默更新开关未能确认，若版本不变请检查脚本猫设置
```

### 根因

`/* ==UserConfig==` 这段是 YAML，脚本猫装脚本前会先解析它。v1.3.5 新增的
`Config.spanJitter` 把单位写成了裸 `%`：

```yaml
    spanJitter:
        ...
        unit: %        ← 第 22 行（文件第 83 行）
```

YAML 里 `%` 是保留的**指令指示符**（directive indicator），不能出现在裸标量开头，
必须加引号。所以是**解析阶段**就失败，跟网络、静默更新开关都没关系——「静默更新」那条路
同样要解析同一份 metadata，于是也一起失败，日志里那句「静默更新开关未能确认」是误导。

v1.3.4 没有这个字段，所以一直装得上；**只有 1.3.5 装不上**。

### 改动

只有一行：`unit: %` → `unit: "%"`。全文件其余 10 处 `unit` 都是中文（秒/分钟/次/槽/篇/分/点），
`title` / `description` 里也没有冒号加空格的裸值，不存在同类问题。

### 影响文件

- `microsoft-rewards.user.js` 1.3.5 → 1.3.6（12507 行 / 本地 CRLF 副本 `b9816e63`；
  远端 raw 为 LF，指纹 `15cc1731`，两者逐字节仅在换行符上不同）
- `README.md` 版本表（`tools/version_sync.py --write` 自动生成）

### 怎么验证

下次开跑前校准的日志里，这三行必须变成：

- `⬆️  账号 long 脚本 v1.3.4 落后于源站 v1.3.6，开始更新…`
- `· 直接覆盖安装源站代码（installByCode + uuid）…` 之后**不再有** `Plain value cannot start with directive indicator`
- `✅ 账号 long 脚本已就绪 v1.3.6（沿用已装）`

如果 `installByCode` 还失败但换成别的报错，说明 YAML 这关过了，剩下的是另一件事，把新报错原样贴出来。

### 备注：日志里另外两条不是故障

- `❌ 开启「静默更新」失败` / `静默更新开关未能确认`：ScriptCat v1.5.2 的
  `developerPrivate.updateExtensionConfiguration` 不认 `userScriptsAccess` 字段（日志前半段已明确
  「旧版忽略」）。这只是拿不到扩展自带自动更新，`zy.py` 的 `installByCode` 才是主路径。
- `[!] [扩展页面] 授权失败: TypeError: Cannot read properties of undefined (reading 'local')`：
  读扩展页面的 `storage.local` 失败，紧接着 `新授权 0 / 已有 7 / 生效 7 个` 说明沿用旧授权即可，不影响运行。

---

## v1.3.5 · 2026-12-06（脚本本体：份额上限只按份额收手；已搜词跨轮记忆；节拍真随机）

> `microsoft-rewards.user.js` 1.3.4 → **1.3.5**（12507 行 / `7b168c83`）。
> `tools/zy.py` 同时升 **1.2.21**（见下一节）。

### 1. 根因：份额是假的，实际跑两倍

12-06 实跑（1.3.4，11:30 装上后 12:03 起）的账：

| 轮次 | 日志说 | 实际做了 |
| --- | --- | --- |
| 12:03 | 份额 **4** 次 | **7 次** |
| 12:31 | 份额 **3** 次 | **6 次** |
| 13:03 | 掷到 **0** | 0 次（正常） |
| 13:30 | 份额 **1** 次 | **4 次**（四倍） |

代码里是 `attemptCap = Math.min(60, Math.max(4, share * 2))`，`MAX_ATTEMPTS` 是 60，所以等于
`max(4, share×2)`。结果是 **60 次配额在 14:42 就清空**，之后到 23:00（收工时间）全程空转。
现在改成 `attemptCap = share`：日志说几次就做几次。

当天 12 次搜索 12 次记账、成功率 100%，旧版那份额度全浪费了，不必再预留。

### 2. 同一个词被重复搜（跨轮不记事）

`usedQueries` 原来是每轮 `new Set()`，跨轮就忘。实跑里 12:24 搜过 `putfield getfield`，
14:32 又搜同一个词，服务端**不重复记账**（`🟡 本次未记账`），白费一次配额。

现在落盘到 `Config.searchUsedWords = {date, list}`，按天跨轮、跨浏览器重启都记得，跨天自动失效。
取词也只从「今天还没搜过」的词里挑，不再靠 5 次重试硬躲。

池子被搜完时改走**衍生词**（原词 + `是什么/怎么样/最新消息…`），并只喊一次：
`🟡 今日词池 60 条已全部搜过，后面改用衍生词（建议把 AI_CONFIG.words_per_account 调到 120 以上）`

### 3. 话题链标签和实际搜索词对不上

实跑里出现过：

```
🧵 话题链 2/2：putfield getfield → Java 对象传递 怎么回事
🔍 [PC] 第 4 次搜索：历史上的今天          ← 实际搜的是另一个词
```

链首当天已搜过，外层去重把它换成了随机词，日志却照旧打整条链。现在开链时先把已搜词剔掉、
剔空了就放弃这条链（不占用链额度），**打印的链就是真正会搜的词**。

### 4. 关掉的任务一直在「补漏」

`国际版每日活动` 是关闭状态，但没标记完成，于是从第 5 轮起每一轮都打
「本轮做 国际版每日活动」＋「已关闭」，一整天空转。现在 `oneshotOff()` 把关闭项排除出清单，
不再排槽位、不算未完成，也不会让它把 `oneshotForceDay` 永远顶在置位状态。

### 5. 随行改动（本次一并发布，之前只在本地）

- **搜索节拍真随机**：新增 `spanJitter`（默认 45%，0~80）。旧版固定 180±15 秒（实测 22 次等待
  落在 156~197 秒，极差 41 秒，等于没随机）；现在每拍 `基准 × 本轮快慢 × (1±45%)`，
  每轮开局再掷一次「本轮快慢」（0.85~1.20），单拍落在约 99~310 秒。侧任务（阅读/卡片）仍是 ±15 秒。
- **中断阈值可配**：新增 `resumeGap`（默认 90 分钟，45~240），替代写死的 45 分钟。旧值有硬伤：
  掷中 1 个休息槽，两次开跑的正常间隔就是 60 分钟，必然被误判成「脚本停用/电脑睡眠」并清缓存。
  同时在「本轮进入执行流程」补写一次 `heartbeatAt`，避免排程型唤醒时写入丢失。
- **搜索 URL 带 `&pc=CNNDDB&adppc=EDGEESS`**（PC 端三处，手机端不加）。这是 Edge 客户端
  每次搜索自动注入的 partner code（本机真实 Edge 抓包确认），用来试 Edge 那档计分。
  回退很简单：把 `EDGE_SEARCH_QS` 改成空字符串即可。

### 6. 怎么验证

明天（或重启任务后）盯这四行：

```
🔍 单轮搜索 20 分钟，本轮份额 3 次（…），间隔 118~310 秒随机（本轮基准 214 秒 ±45%）…
🔍 [PC] 第 4 次搜索（记账 24/60，本轮基准 214s）：xxx      ← 第几次 不应超过 份额
🧵 话题链 1/2：xxx → yyy                                  ← 链里的词就是接下来真正会搜的词
💤 轮间休息中（本次是最后一个槽，下一次唤醒正常开跑）          ← rest=0 时的说法
```

要点：**「第 N 次」不该超过「本轮份额」**；一整天的搜索应从 12 点前后一直摊到 22 点，
而不是下午两三点就 `✅ PC: 60/60`。

### 7. 还没解决的（本次没动）

- `PC签入 HTTP 401`（App 签入正常 +50）
- `Edge 浏览连签 0/30`：上报被接受但服务端进度不推进，`达标 x/6` 永远缺这一项
- Edge 独有请求头（`sec-ms-gec` 等）**没有补**：实测它每次启动浏览器都重新生成
  （同一 profile 重启两次拿到两个不同值），硬编码必错，所以这一轮不发

---

## v1.2.21 · 2026-12-06（仅 zy.py：删掉早就空转的「暂缓开跑」）

> `tools/zy.py` 1.2.19 → **1.2.21**（6650 行 / `d7893806`）。
> （1.2.20 是 12-05 那次 DeepSeek 改动，已随「不改 zy.py」的改口整体还原，号不能复用。）

- **删掉的东西**：`set_plan_hold()` 整个函数、`PLAN_HOLD_TTL` 常量、`_PLAN_LAST` 全局、
  `write_run_plan()` 的 `hold` 参数、计划体里的 `"hold"` / `"holdUntil"` 两个字段、
  3 处 `set_plan_hold(False)` 调用、2 条日志（`⏸️ 已置「暂缓开跑」` / `🔓 已放行…此行仅作记录`）。
  净 -73 行 / +17 行。
- **为什么删**：这套机制的前提是「脚本会读计划文件」，但 v1.0.0 起脚本按自己的 `@crontab`
  每 30 分钟唤醒、**根本不读计划**。所以 `hold=true` 写了没人看，`hold=false` 解除也没人看，
  日志里那两行就是空动作。校准与开跑的先后早就改由 `_wait_rounds_idle` 看轮次空窗兜住。
- **文案同步**：`🧩 开跑前校准结束，放行任务（本次运行不再重复检查）` →
  `🧩 开跑前校准结束（本次运行不再重复检查）`。「放行」是 hold 语义，机制没了就不该再说。
- **不会变的地方**：计划体其余字段（`startAt` / `runUntil` / `runSeconds` / `window` / `ts`）一个字没动，
  端口表 `runUntil` 下发、47831 只读接口、`_verify_plan_http` 全部照旧。
- **验证**：`py_compile` 通过；实际调一次 `write_run_plan`（写文件/开端口打桩），
  计划体键只剩 `['date','runSeconds','runUntil','startAt','ts','window']`，**没有 hold**。

---

## v1.0.23 · 2026-12-06（仅 hotwords_probe.py：DeepSeek 补充源定案，默认关闭，zy.py 一个字没动）

> `tools/hotwords_probe.py` 1.0.22 → **1.0.23**（1159 行 / `204aab32`）。
> `tools/zy.py` 保持 **1.2.19**，`microsoft-rewards.user.js` 仍 1.3.4。

- **结论：这条路不进主链路，`DS_SEARCH` 默认 `auto` → `0`。** 代码保留，想再看一眼设
  `DS_SEARCH=auto` 即可（成功才计费 0.005 元/次）。
- **实测证据**（11:17 那次预演，`count` 已提到上限 50）：
  1. **接口只回 12 条**（上一轮 9 条）。`count=50` 只是上限，中文泛查询的高相关结果就这么多，
     换检索式只改变「那十来条是什么」，不会变多。
  2. **过 3 天窗口剩 5 条**（今天 1 / 昨天 3 / 前天 1），12 条里 7 条是旧文。
  3. **5 条的成色**：`[4字] 微博正文`（页面壳）、`[18字] 今日热榜|官方通报…`（聚合页标题）、
     `[23字] 人民路一交通事故致一人死亡 警方已排除酒驾毒驾`（灾难新闻，prompt 规则要剔）、
     另外两条勉强可用。**净产出 0~2 条。**
  4. **最致命的是位置**：DS 词 append 在池子末尾（第 292 位起），而
     `zy.py::_ai_hotwords` 是 `sample = pool[:AI_FEED_N]`（只喂前 90 条）——
     **补进去的 5 条一条都进不了 AI 素材**，也不参与直采。
     所以「新增 5 条」只是池子数字变大，产出为 0。
- **另一个顺带确认的误解**：它不是「去搜那些热榜平台」。`tools/search` 搜的是全网网页索引，
  与 `HOTBOARD_SOURCES` 的 44 个平台无关；`site:` 限定过去只会拿到
  `微博正文`、`今日热榜|…` 这类页面壳/聚合页标题——上面第 3 条就是证据。
- **改了什么**：`DS_SEARCH` 默认值 `auto` → `0`；头部环境变量表那行说明改成
  「内置默认 0（已试过、默认关闭）」；代码顶部留了一段注释记录这个结论。
  **取词逻辑、诊断、缓存机制一行没删**，只是默认不跑。
- **怎么验证**：正常预演，多一行 `🔎 DeepSeek 搜索：跳过（DS_SEARCH=0 已关闭）`，
  且**不再产生任何请求和费用**（打桩已断言：关闭时 `urlopen` 调用 0 次）。

---

## v1.0.22 · 2026-12-06（仅 hotwords_probe.py：修缓存把 DeepSeek 整段跳过，zy.py 一个字没动）

> `tools/hotwords_probe.py` 1.0.21 → **1.0.22**（1155 行 / `cef2cd89`）。
> `tools/zy.py` 保持 **1.2.19**，`microsoft-rewards.user.js` 仍 1.3.4。

- **线上现象**：1.0.21 改完检索式后重跑，日志里**根本没有 `🔎 DeepSeek 搜索` 这一行**，
  热榜仍是 291 条——1.0.21 的改动等于没验证到。
- **根因**：`load_pool()` 命中 30 分钟缓存时直接 `return`，把后面整段补充源逻辑一起跳过了；
  而且缓存里的 `pool` 是**并过 DS 词之后**的混合池，于是 291 条里一直混着 10:57 那次的 9 条旧词。
  两个问题叠加：既没跑、又看不出来没跑。
- **改了什么**：
  1. **榜单池与 DS 结果分开记账**：缓存只存原始榜单词，DS 单独存一条
     `{at, q, count, days, keep, words, by, meta}`。
  2. 命中缓存**不再整段跳过**：DS 先判断「参数是否没变」——
     检索式/`count`/窗口/`keep` 全一样且没过期 → 打
     `🔎 DeepSeek 搜索：复用 N 分钟前的结果（12 条，检索式没变、不重复计费）`，不花钱；
     任何一个变了 → 重新请求。**所以改完检索式重跑就会真打一次，不用加 `--refresh`。**
  3. `--refresh` 时榜单和 DS 都强制重跑。
- **怎么验证**：改完 `DS_SEARCH_QUERY`（或用什么都不改、等这次缓存写回新格式）重跑一次，
  必须看到 `🔎 DeepSeek 搜索：接口回 …` 这一行；隔一分钟再跑一次，应变成
  `复用 N 分钟前的结果（… 检索式没变、不重复计费）`。两次之间不产生第二次计费。
- **副作用说明**：这一次旧格式缓存里的 `pool` 已经掺了 9 条旧 DS 词，无法区分、只能等
  30 分钟自然过期后重抓；新写回的缓存是干净的（打桩已验证 `pool` 里不含 DS 词）。

---

## v1.0.21 · 2026-12-06（仅 hotwords_probe.py：检索式换成事件型、count 提到上限，zy.py 一个字没动）

> `tools/hotwords_probe.py` 1.0.20 → **1.0.21**（1123 行 / `bf372a6f`）。
> `tools/zy.py` 保持 **1.2.19**，`microsoft-rewards.user.js` 仍 1.3.4。

- **为什么改**：1.0.20 的诊断只解决「看得见」，但检索式本身选错了方向。
  原来用「今日热搜 热门话题」去搜，DeepSeek 返回的是**关于热搜的报道**，不是热搜条目——
  `tools/search` 搜的是全网网页索引，和 `HOTBOARD_SOURCES` 那 44 个平台毫无关系。
  结论：**不能用它去搜热榜平台**（榜单页是 JS 渲染的，索引里只有外壳；而榜单词条 zy.py
  已经免费直连官方/聚合接口拿到，绕搜索引擎转一手更慢更贵更不准）。
  它的定位只能是**补榜单没收录的当日事件**，所以检索式要往「事件」上打。
- **改了什么**（两处默认值，逻辑一行没动）：
  1. `DS_SEARCH_QUERY` 默认 `今日热搜 热门话题` → **`今天 热点事件 最新进展`**。
  2. `DS_SEARCH_COUNT` 默认 `40` → **`50`**（接口上限）。按次计费、`count` 不影响单价，
     之前要 40 条是白亏——反正召回不足，多要 10 条不加钱。
- **没做的事**：没加 `site:` 限定、没改日期窗口（仍 3 天）、没改配额和去重规则。
- **怎么验证**：跑一次预演，日志第一行应该变成
  `接口回 50 条 → 3 天内 N 条（今天 X / 昨天 Y / 前天 Z）…（查询「今天 热点事件 最新进展 after:…」，count=50）`。
  然后看两件事：**`接口回` 是不是接近 50**（是→召回被 query 卡住，不是接口不给）、
  **逐条 `[N字]` 是不是很长**（是→它给的是文章不是词条，这条路的定位只能是「事件补充」）。
- **想临时换检索式**：不用改代码，`DS_SEARCH_QUERY="你的检索式"` 环境变量即可（仅预演生效）。

---

## v1.0.20 · 2026-12-06（仅 hotwords_probe.py：给 DeepSeek 搜索加诊断，zy.py 一个字没动）

> `tools/hotwords_probe.py` 1.0.19 → **1.0.20**（1123 行 / `8d58d35a`）。
> `tools/zy.py` 保持 **1.2.19**，`microsoft-rewards.user.js` 仍 1.3.4。

- **为什么改**：1.0.19 首次实跑只取回 **9 条**（今天 1 / 昨天 5 / 前天 3），
  `DS_SEARCH_KEEP=30` 只用了三成，而日志只有一句「取回 9 条」——**看不出是服务端回得少，
  还是我们自己按日期/分数筛掉了**，也就没法判断这条路该加深还是该放弃。
- **改了什么**（取词结果一条都没变，只加可观测性）：
  1. `ds_search_words` 多返回一个诊断计数 `meta`：`raw`（接口真正回了多少条）/
     `old`（被 3 天窗口挡掉的旧文）/ `nodate`（没有 `date` 的）/ `inwin`（过了时间筛进候选池的）。
     四个数互斥，`raw = old + nodate + inwin`（减去空标题）。
  2. 日志拆成两行并逐条打印，每条带字数：
     `接口回 40 条 → 3 天内 9 条（今天 1 / 昨天 5 / 前天 3）→ 去重后新增 9 条`
     ＋ `挡旧文 31 条 · 无日期 0 条 · 配额上限 30` ＋ 最多 12 条 `↳ [N字] 标题…`。
  3. 顺手修一个顺序问题：第二轮「配额没用完就补位」时是半路 append，
     会把当天的词挤到末尾（实测 30 条里第 19、20、29 条混着昨天的），
     现在统一按 `今天 → 昨天 → 前天 → 无日期` 重排。**只影响顺序，不影响取哪些词、取几条。**
- **怎么读这两行**：
  - `raw=9 / inwin=9` → 服务端对这个检索式只召回 9 条，问题在 query 或索引，不在筛选；
  - `raw=40 / inwin=9` → `after:` 基本没挡住旧文，该调 `DS_SEARCH_DAYS` 或换检索式；
  - 逐条那一块是 `[46字]` 这种长标题，就说明它是「新闻文章」不是「热搜词条」，
    并进词池价值有限——这才是决定「要不要进主链路」的关键证据。
- **怎么验证**：正常预演一次，看到上面两行＋逐条清单即可；`--diag` 的 `9. DeepSeek 搜索`
  那行后面也多了 `接口回 N / 挡旧 N`。仍是**成功才计费 0.005 元**，`DS_SEARCH=0` 可完全关掉。
- **没动的**：检索式默认值、`count`、`keep`、配额、日期窗口、去重规则全部照旧。

---

## v1.0.19 · 2026-12-06（仅 hotwords_probe.py：预演里试 DeepSeek 官方搜索，zy.py 一个字没动）

> `tools/hotwords_probe.py` 1.0.18 → **1.0.19**（1089 行 / `740a3598`）。
> `tools/zy.py` 保持 **1.2.19**（本轮曾改过一版、已按要求还原），`microsoft-rewards.user.js` 仍 1.3.4。

- **为什么加**：你问「DeepSeek 官方 API 有 web search，能不能直接给我生成搜索词」。
  查了官方文档：独立 Search API 是 `POST /v1/tools/search`，`count` 1~50，
  **按成功请求计费 5 元/1000 次**（≈0.005 元一次，失败/无结果不计费），
  支持 `after:` / `before:` / `site:` / `lang:`。
  按你的要求**只在预演里试**：先看拿回来的标题像不像「今天大家在搜的东西」，
  觉得值再谈要不要进主链路。容器里真跑时完全不会调用它，不产生任何费用。
- **时间窗口径**（你的原话：**尽量今天的热搜，可以夹杂前两天的**）：
  `after:` 只精确到「天」，所以分两步筛——
  1. 请求带 `after:<今天-3>` 粗筛（默认回溯 3 天），服务端顺带把更早的旧文挡在计费之外；
  2. 拿到结果用每条自带的 `date`（RFC3339 UTC）分成「今天 / 昨天 / 前天」，
     按 **60% / 30% / 10%** 配额挑；配额没用完就按日期顺序往下补。
  效果：**今天优先，今天不够才往回补**，不会出现「一条今天的都没有、全是前天的」。
  没有 `date` 的条目只在 `rerank_score ≥ 2` 且还有名额时才收，且排最后。
- **怎么并进去**：榜单词在前、补充词追加在后，去重按前 6 字；**不参与直采**
  （`clean_pool` 仍只收豆瓣电影/微信读书/HelloGitHub 这类实体词平台）。
- **怎么验证**：
  - 正常预演，多一行
    `🔎 DeepSeek 搜索：取回 30 条（今天 18 / 昨天 9 / 前天 3），去重后新增 28 条，0.9s（查询「今日热搜 热门话题 after:2026-12-03」，count=40）`；
    没配官方 key 时是 `🔎 DeepSeek 搜索：跳过（链上没有 DeepSeek 官方 key）`。
  - `--diag` 多一行 `9. DeepSeek 搜索  OK   1.2s  解析出 30 条  [今天 18 / 昨天 9 / 前天 3]  ← 仅预演补充`。
    这一行会真实请求一次（成功才计 0.005 元）。
  - 头部环境变量表多两行 `DS_SEARCH(预演补充源)`、`DS_SEARCH 窗口`。
- **不想花这一分钱**：`DS_SEARCH=0`，一行日志变成「跳过（DS_SEARCH=0 已关闭）」，不请求。
- **新增环境变量**（都只作用于预演）：`DS_SEARCH`(auto/0) · `DS_SEARCH_DAYS`(3) ·
  `DS_SEARCH_COUNT`(40) · `DS_SEARCH_KEEP`(30) · `DS_SEARCH_QUERY` · `DS_SEARCH_URL` · `DS_SEARCH_TIMEOUT`(15)。

---

## v1.3.4 · 2026-12-06（脚本本体：新增「真实浏览掩护」，默认关闭）

> `microsoft-rewards.user.js` 1.3.3 → **1.3.4**（12337 行 / `e501e38f`）。
> 其余文件都没动：`zy.py` 仍 1.2.19、`hotwords_probe.py` 仍 1.0.18、`sc_deploy.py`/`sc_sync.py` 仍 1.1.6。

- **为什么加**：查清了一个容易误解的点 —— **搜索任务全程是纯 HTTP，不开任何页面**：
  `GET /search?q=…` 只是为了取 HTML 里的 `IG` 令牌，然后 `POST ncheader` + `POST reportActivity`，
  完成计分；阅读更彻底，直接 `POST dapi/me/activities`，连文章页都不存在。
  真正会开标签页的只有「带锁 / 应用专属活动卡」（`clickCard` / `realSearch`），与 PC 搜索无关。
  纯请求通道目前记账正常，所以**不改成每次开页**（开页不加分，还会挤占分轮时间、留下更明显的机器痕迹），
  只补一个低频的「掩护」动作，让画像里偶尔出现真实的搜索结果页停留。
- **改了什么**（单轮 √ 一个动作，不参与分轮份额）：
  1. 每轮收尾前掷一次，默认 **25%** 概率（约 4 轮一次），当天硬上限 **3 次**。
  2. 掷中后用 CDP 静默后台打开**本轮某个搜索词**的结果页，`window.scrollBy` 随机滚动 2~4 次，
     停留 8~20 秒，然后只关自己那一个标签页，**不点任何结果链接**。
  3. 三条限制：开关关闭永不触发；本轮没跑搜索（份额掷到 0）不拿旧词凑数；CDP 未连接只写一行 `🟡` 就跳过。
  4. 位置在「CDP 收尾」之前，开的临时页会被紧接着的 `closeOwned()` 一起收掉，不会挂到下一轮。
  5. `CDP` 开页白名单新增 `real-browse` 理由；该通道**不看** `todayDone()` ——
     封盘是「不再为任务开页」，掩护浏览不属于任务，否则这个功能一天都跑不到一次。
- **影响**：日志多一种 `👀` 行；不开开关时行为与 1.3.3 完全一致（零请求、零新标签页）。
- **怎么验证**：
  - 开关关着：一天里**不该出现**任何 `👀` 行。
  - 开关打开：一天 1~3 次 `👀 真实浏览掩护：打开「xxx」的结果页，滚动 3 次、停留 14 秒后关闭（今天第 1 次）`；
    随后应有 `🖱️ 已关闭 N 个本轮临时标签页`，且浏览器的标签页数量不会累积。
  - 打开 `--diag` 面板能看到 `真实浏览掩护：开启（每轮 25% 掷中，今天已 1/3 次）`。
- **想关掉**：`realBrowse` 取消勾选即可（下一次唤醒生效）。想更频繁：`realBrowseRate` 填 0.5、
  `realBrowseMaxDay` 填 5；想彻底不要这个动作就把 `realBrowseMaxDay` 填 0。

---

## v1.3.3 · 2026-12-05（脚本本体：分轮颗粒调细 —— 搜索 4 次/轮、阅读 2 篇/轮、休息 0~1 槽）

> `microsoft-rewards.user.js` 1.3.2 → **1.3.3**（12210 行 / `4c435276`）。
> 其余文件都没动：`zy.py` 仍 1.2.19、`hotwords_probe.py` 仍 1.0.18、`sc_deploy.py`/`sc_sync.py` 仍 1.1.6。

- **为什么改**：1.3.2 把份额随机化做出来了，但默认值给得太大（搜索 2~7 次、阅读 0~4 篇），
  一轮还是能做 4~5 次搜索，轮数只有 5~6 轮。颗粒想再细一档，只需要把份额上限压小，
  **不用改 `@crontab` 周期**——唤醒间隔只决定「最短多久能开一轮」，一轮做多少由份额决定。
  （单独把 cron 改成 20 分钟是无效的：一轮跑 30 分钟，第 20 分钟那次唤醒会撞 `runLock` 直接退出。）
- **改了什么**（只动默认值，逻辑一行没改）：
  1. `searchRoundMax` 7 → **4**（剩余多时每轮仍至少 2 次）
  2. `readRoundMax` 4 → **2**
  3. `restSlotsMin` 1 → **0**、`restSlotsMax` 3 → **1**（跑完 0 或 1 个槽就开下一轮）
  4. 新增一次性迁移 `Config.policyApplied.v133`：老 profile 的 GM 里存着旧默认值时改写，
     用户手动调过的数字不碰；只跑一次。
- **效果**（打桩跑真实 `RoundPlan`，9 项断言全过）：
  - 份额分布均匀：搜索 2/3/4 三档各 1/3，平均 2.99 次；阅读 0/1/2 三档，平均 0.99 篇
  - 12:00 开工：**9 轮**，12:00→18:30，前 8 轮每轮搜 2~4 次，18:00 那轮做满收尾
  - 200 天（配额 30，开工 10:00~14:00 随机）：**轮数中位 9（5~13）**，收工中位 6.5h（P10 5.0 / P90 8.0）
  - 200 天 + 配额 12 的极端：交卷 0 漏、搜索/阅读全做完
- **怎么验证**（跑起来看这几行）：
  - `🔍 单轮搜索 20 分钟，本轮份额 3 次（还差约 24 次，余下留给后面的轮）…` —— 数字在 2~4 之间跳
  - `📖 今日还可阅读 10 篇…，本轮份额 1 篇` 或 `🎲 本轮阅读份额掷到 0（还剩 8 篇，留给后面的轮）`
  - `💤 本轮结束，空 1 个唤醒槽（约 30 分钟）再开下一轮` —— 有时干脆不出现（掷到 0 槽）
  - 一天应当能看到 **9 轮左右**的 `🎬`，而不是 5 轮
- **想再细 / 想回粗**：`searchRoundMax` 3 更细、6 回到 1.3.2 的密度；
  `restSlotsMax` 设 2 会把日程拉长到 8 小时以上。三个数字都在面板 Config 里，改完下一次唤醒生效。
- **注意**：这次只改默认值，**没有改 `@crontab`**。真要改 20 分钟唤醒，必须同时改
  `CRON_WAKE_MS` / `CRON_PERIOD` / `WAKE_GRID_MIN` / `RESUME_GAP` / `CRON_JITTER` /
  `ROUND_BUDGET_MS` 和搜索的 20 分钟窗口，漏改 `WAKE_GRID_MIN` 会让每三次唤醒有一次被误判成
  「非定时唤醒」而清运行缓存。

---

## v1.3.2 · 2026-12-05（脚本本体：搜索/阅读改为「每轮随机份额」，交卷型槽位放宽到 1~4 轮）

> `microsoft-rewards.user.js` 1.3.1 → **1.3.2**（12186 行 / `a6644de7`）。
> 其余文件都没动：`zy.py` 仍 1.2.19、`hotwords_probe.py` 仍 1.0.18、`sc_deploy.py`/`sc_sync.py` 仍 1.1.6。

- **为什么改**：1.3.1 跑起来后，前两轮把交卷型和阅读全做完了，第 3 轮之后只剩搜索，
  而且搜索还是「每轮 20 分钟窗口能塞多少塞多少（约 6 次）」，5 轮必然清空。
  实际观感就是「12 点开工、14 点后一个接一个地搜」—— 分配根本没分散到轮次上。
- **改了什么**：
  1. **搜索改成「每轮随机份额」**：开跑前掷一个本轮上限，剩余多时 `2~7` 次、剩余少于 12 次时 `0~7` 次。
     做完就收手，剩下的留给后面的轮。掷到 0 = 本轮完全不碰搜索（日志 `🎲 本轮搜索份额掷到 0`）。
  2. **阅读同样改成随机份额**：每轮掷 `0~4` 篇，允许一整轮不读。
  3. **交卷型槽位从 1~2 放宽到 1~4 轮**：轮数涨到 5~8 轮后 4 档有充足余量；第 5 轮起仍是补漏轮。
  4. **交卷型改成「到点后每轮可重试 + 做成即标记」**：原来只认 `round === slot` 那一轮，
     那一轮若被本轮预算截断就会一直漏到补漏轮。现在做成一次就写 `Config.oneshotDone`，后面不再进候选，
     既不会漏、也不会每轮白查接口。
  5. 新增旋钮：`searchRoundMax`（默认 7 次/轮）、`readRoundMax`（默认 4 篇/轮）。
- **影响行**：`RoundPlan` 新增 `_share / searchShare / readShare / oneshotDone / markOneshotDone`（约 +55 行），
  `doSearch` / `doRead` 各加份额闸门，6 处交卷型执行点补 `markOneshotDone`，诊断文本加「分轮份额」一行。
- **怎么验证**（跑起来看这几行）：
  - `🔍 单轮搜索 20 分钟，本轮份额 4 次（还差约 26 次，余下留给后面的轮）…`
    —— 每轮的份额数字应当**不一样**，不该每轮都是 6
  - `📖 今日还可阅读 10 篇…，本轮份额 2 篇` / `🎲 本轮阅读份额掷到 0（还剩 7 篇，留给后面的轮）`
  - `🗓️ 交卷型（当天第 2 轮）：本轮做 桌面专属；月度计划→第3轮、领分→第4轮 等槽位；已完成 连签检测、每日活动`
    —— 第 1~4 轮里每轮都能出现 1~2 项，不该全挤在第 1、2 轮
  - 18:00 之后份额应变成「剩余全部」，并且不再出现 `💤 轮间休息中`
- **想调松紧**：`searchRoundMax` 调小（如 4）= 每轮搜得更少、轮数更多、日程更长；
  调大（如 10）= 更接近原来的「一轮塞满」。`readRoundMax` 同理。
- **想回退**：`git checkout` 到 `v1.3.1` 的提交（`0c01351`）即可回到「每轮固定能塞多少塞多少」。

---

## v1.3.1 · 2026-12-05（脚本本体：改回整轮 30 分钟 + 轮间休息槽 + 交卷型独立随机槽位）

> `microsoft-rewards.user.js` 1.3.0 → **1.3.1**（12070 行 / `384223c1`）。
> `tools/` 下三个文件都没动：`zy.py` 仍 1.2.19、`hotwords_probe.py` 仍 1.0.18、`sc_deploy.py`/`sc_sync.py` 仍 1.1.6。

- **改了什么**（把 1.3.0 的「切碎」整个换掉）：
  1. **单轮预算回到满额 30 分钟**，删掉 `roundMin` / `roundMax`。不再出现「一轮只做 12 分钟、
     剩下交给下一轮」，一轮开起来就把该做的连续做完。
  2. **整轮跳过换成「轮间休息槽」**：跑完一轮掷 `restSlotsMin~restSlotsMax`（默认 1~3 槽，1 槽 = 30 分钟），
     接下来每个唤醒轮只打一行 `💤 轮间休息中` 就退出 —— 不开浏览器、不发请求、不认领。
     休息结束的那个唤醒轮直接开跑。`18:00` 后（`skipTailHour`）不再休息。
     删掉 `skipRate` 与「最多连休 1 轮」的强制开跑规则。
  3. **交卷型改为「每项一个独立随机槽位」**：除签到固定第 1 轮，其余 6 项各自独立掷「当天第 1~2 轮做」
     （`ONESHOT_SLOT_MAX=2`，通常各 3 项），
     允许同一轮撞上多项。到槽位那一轮做一次就结束，**不再像 1.3.0 那样到点后每轮都查一遍**。
     兜底：**第 3 轮起自动转补漏轮**（没做的全放开）、18:00 后、距当天首轮超 `oneshotWaitMin` 分钟。
     删掉 `oneshotSpread`、排期表 `oneshotPlan`、每轮 2 项上限、以及「最久没排过」轮转。
  4. 面板（🕒 定时调度状态）的「碎轮节奏」「整轮跳过」「交卷型排期」三行改成
     「单轮预算」「轮间休息」「交卷型槽位」，并显示当前剩余休息槽。
- **为什么改**：1.3.0 上线前复核发现三件事都不对——
  1. 碎轮把活切成一片片，一轮只碰 2~3 件，用户要的是「一轮连续做完再停」，不是「一轮做一点」；
  2. 排期把 6 项分到 **前段 1~2 / 中段 3~5 / 后段 6~9** 轮，但一天实际只跑到第 5 轮，
     排在第 6~9 轮的那两项**当天永远轮不到**，只能靠 5 小时兜底或 18 点后放开才做（等于天天被推迟）；
  3. 「到点后每轮照跑」+ 「每轮最多 2 项轮转」互相打架：前面几轮被名额卡住，后面几轮又全挤在一起，
     结果既没做到随机，又多打了十几轮重复查询。
- **怎么验证**（面板重跑后看这几行）：
  - `🎬 本轮预算 30 分钟满额（不再压碎，节奏由轮间休息控制）` —— 每轮都是 30，不再有 14 分钟
  - `💤 本轮结束，空 2 个唤醒槽（约 60 分钟）再开下一轮` —— 跑完那一刻，槽数随机 1~3
  - `💤 轮间休息中（还剩 1 个唤醒槽，约 30 分钟）：不打开浏览器、不发任何请求` —— 休息轮
  - `🗓️ 交卷型（当天第 1 轮）：本轮做 连签检测、每日活动；月度计划→第2轮、桌面专属→第2轮 等槽位`
    —— 同一项当天只在这里出现一次「本轮做」，第 3 轮起变成全部「本轮做」并标注「补漏轮」
  - 18:00 之后**不应再出现** `💤 轮间休息中`，也不会再空槽
- **独立验证结果**（把脚本里的 `RoundPlan` 整段抽出来、打桩 GM 存储真跑，不是另写一套逻辑）：
  - 12:00 开工样本：第 1 轮做 4 项、第 2 轮做 3 项，第 3~5 轮补漏；搜索 30/30、交卷 7/7、18:30 收工
  - 30 天（开工 10:00~14:00 随机）：收工中位 **5.5h**、P10 5.0h、P90 7.5h，轮数恒为 5，**交卷 0 漏**
  - 极端（搜索配额只有 12 次、约 2 轮做完）：200 天 **0 漏**；同样条件下给 3 档会漏 185 天
    —— 这就是槽位从 1~3 收窄到 1~2 的原因
- **想回退**：
  - 想更密：`restSlotsMin` / `restSlotsMax` 都填 1（跑 30 分休 30 分，约 4.5 小时收工）；
  - 想更稀：都填 3（跑 30 分休 90 分，约 7~10 小时）；
  - 完全不停：都填 0（等于回到 1.2.x 的连续 2 小时）；
  - 交卷型恢复成每轮都查：把 `ONESHOT_SLOT_MAX` 改成 0 即可（第 1 轮即进入补漏轮）。

---

## v1.3.0 · 2026-12-05（脚本本体：碎轮节奏 + 整轮随机跳过 + 交卷型任务随机排期）⚠️ 已被 v1.3.1 取代

> `microsoft-rewards.user.js` 1.2.3 → **1.3.0**（12127 行 / `7aef4b10`）。
> `tools/` 下三个文件都没动：`zy.py` 仍 1.2.19、`hotwords_probe.py` 仍 1.0.18、`sc_deploy.py`/`sc_sync.py` 仍 1.1.6。

- **改了什么**：
  1. **每轮预算从固定 30 分钟改成随机 12~16 分钟**（UserConfig → `roundMin` / `roundMax`）。
     搜索、阅读、活动卡片内部本来就写的是 `Math.min(轮截止时刻, 自己的上限)`，
     所以预算一短，它们会自动只做 2~3 次搜索 / 1~2 篇阅读就「交班」，
     剩下的留给下一轮 —— 一个任务函数都没改，切碎是靠这个 `min` 天然实现的。
  2. **新增整轮随机跳过**（`skipRate` 默认 0.3）：唤醒后掷一次，命中就只写心跳、
     打一行日志退出，不开标签页、不发任何请求。规则是「最多连休 1 轮」，不会出现两小时没动静。
  3. **当天首轮 + 18:00 之后满额 30 分钟、且一律不跳**（`skipTailHour` 默认 18）。
     首轮一次清掉签到 / 月度计划 / 活动卡片 / 桌面专属这些「交卷型」任务（切开容易重复交卷）；
     18 点后正常做到底，保证当天配额收得完。
  4. **交卷型任务随机排期**（`oneshotSpread` 默认开，`oneshotWaitMin` 默认 300 分钟）：
     签到 / 月度计划 / 桌面专属 / 连签检测 / 每日活动 / 国际版 / 领分 这 7 项不跟着碎轮切，
     但也不再每轮都查一遍。当天第一次真正开跑时掷一张排期表 —— 签到落第 1~2 轮，
     其余 6 项打乱后分到**前段 1~2 / 中段 3~5 / 后段 6~9** 轮，段内各随机取一个轮次。
     轮到之前那一轮直接跳过、不查接口；轮到之后按原逻辑每轮照跑（保留「90 分钟复查」「失败重试」）。
     每轮最多做 2 项，按「最久没排过」轮转，其余顺延 —— 不让同时到点的 5 项把搜索时间挤没。
     三条强制开口的兜底：18 点之后、距当天首轮超过 `oneshotWaitMin` 分钟、轮次已越过目标轮。
  5. 诊断面板（🕒 定时调度状态）新增「碎轮节奏」「整轮跳过」「交卷型排期」三行，带当前连休计数与当天轮次。
- **为什么改**：12-05 实测四轮起跑在 12:34 / 13:00 / 13:32 / 14:02，14:06 就达标 6/6 收工。
  瓶颈不是轮预算 30 分钟，而是「一轮就把剩下的活全做完」——
  30 次搜索一轮能吃掉 7 次，纯等待 95 分钟的活被压进 2 小时。
  把每轮切短之后，同一份工作量自然摊到 5 小时左右，节奏变成「做十几分钟、停十几分钟」。
  交卷型排期是补上第二刀：这些任务以前每轮都跑一遍、把碎轮预算吃掉 3~4 分钟，
  排到前/中/后之后既省掉每轮 7~8 个查询请求，又让「本轮出现哪些任务」也不再固定。
- **怎么验证**（面板重跑后看这几行）：
  - `🎬 本轮预算 14 分钟（碎轮随机）` —— 常规轮；首轮与 18 点后显示「满额轮」
  - `🗓️ 交卷型（当天第 3 轮）：本轮做 月度计划、领分；桌面专属→第7轮 等排期` —— 排期生效
    （同一天里这 7 项各出现一次「本轮做」，之后转成复查，不会每轮都挤在开头）
  - `🟡 本轮已到 14 分钟上限，搜索交给下一轮` —— 数字跟着本轮预算变，不再是写死的 30
  - `⏸️ 本轮随机跳过（连续跳过 1 轮，下一个唤醒轮必定开跑）` —— 跳轮生效
  - `🕒 本轮结束（用时 14 分钟）` —— 常规轮用时明显短于 30 分钟
  - 18:00 之后**不应再出现** `⏸️` 行，且预算回到 30 分钟满额
- **想回退**：
  - 全部退回 1.2.3：`roundMin` 和 `roundMax` 都填 30、`skipRate` 填 0、`oneshotSpread` 取消勾选。
  - 只退回「交卷型每轮都跑」：`oneshotSpread` 取消勾选即可，其余碎轮节奏保留。

---

## v1.2.19 · 2026-12-05（仅 zy.py：platforms 写法启动横幅误报「未配 key」）

> `tools/zy.py` 1.2.18 → **1.2.19**（6706 行 / `5f89fb21`）；`tools/hotwords_probe.py` 保持 1.0.18。
> 脚本本体 `microsoft-rewards.user.js` 没动，仍是 1.2.3。

- **改了什么**：修启动横幅和「每日搜索词」那行的 key 判断——原来只看顶层 `AI_API_KEY`，
  platforms 写法把 key 放在各平台块里、顶层为空，于是日志一边说
  `每日搜索词 = 未配 AI_API_KEY（不调 AI）`、一边又打出
  `🤖 AI 生成 134 条（DeepSeek官方·deepseek-chat）`，自相矛盾，看着吓人。
  新增 `_ai_has_key()` / `_ai_first_key()` 走整链判断，横幅正确显示
  「平台名·模型名」和脱敏 key。实际出词逻辑本来就没问题（走的是整链），这次只修显示。
- **为什么改**：12-05 白天真实运行日志里出现了上面那对矛盾行，实际 AI 出词 134 条正常，
  但启动提示会误导人以为 AI 没跑、词表是热搜兜底。
- **影响文件**：`tools/zy.py`（约 +26 行，3 处判断）。
- **怎么验证**：下次启动日志第一行块应显示
  `每日搜索词 = DeepSeek官方·deepseek-chat · 每账号 60 条` 和
  `· 配置来源：AI_CONFIG 整包 … key=sk-xxx…xxxx`，
  不再出现「未配 AI_API_KEY」和那条 WARNING。platforms / 老写法都不受影响。

---

## v1.2.18 · 2026-12-05（仅 zy.py + tools/hotwords_probe.py：AI_CONFIG 带下划线的键读不到 + 预演环境变量报告 + compare 丢 key）

> `tools/zy.py` 1.2.17 → **1.2.18**（6680 行 / `5cb90362`）；`tools/hotwords_probe.py` 1.0.15 → **1.0.18**。
> 脚本本体 `microsoft-rewards.user.js` 没动，仍是 1.2.3。

- **改了什么**：
  1. 修 zy.py：`AI_CONFIG` 里写 **`max_tokens` / `feed_n` / `direct_ratio` / `retry_tokens`**
     这四个带下划线的键之前会被**静默忽略**，永远用默认值（4000 / 90 / 0.2 / 8192）。
     根因：AI_CONFIG 的键在解析时先归一成无下划线（`max_tokens`→`maxtokens`），
     而 `_ai_get` 拿带下划线的原始键去查，查不到也不报错。
     现在归一后的键再兜底查一次，四个键都能生效。写法两种都认：
     `"max_tokens": 5000` 和 `"maxtokens": 5000` 等价。
  2. hotwords_probe.py 头部新增一块**环境变量报告**：AI_CONFIG 从哪来的
     （参数 / 文件 / 环境变量）、每个配置项的生效值和读取来源
     （enable / temperature / timeout / words_per_account / max_tokens / feed_n /
     direct_ratio / direct_len），以及 AI_API_KEY、BING_ACCOUNTS 单项环境变量设没设。
     `--diag` 诊断模式也打这块。环境变量 AI_CONFIG 被更高优先级的配置文件盖住时会提示。
  3. 修预演诊断行：多平台时「模型 xxx @ 地址」之前写死显示全局地址，
     现在显示**实际失败那条**的地址（诊断信息里本来就记了），
     跨平台降级时能一眼看出是哪个平台挂的。
  4. 修预演 `--compare` 第二个模型误报「未配置 AI key」（线上现象：chat 出词 199 条，
     flash 却 0.0s 直接跳过）。根因：compare 跑第二个模型时，查 key 用的是被第一个
     模型截断后的链（里面只剩上一条），搜不到下一轮的模型，key 漏成空；
     platforms 写法顶层又没 key，就被误判未配置。现在查找永远基于**原始链**，
     连续多轮各自继承自己平台块的 key 和地址（已打桩验证三轮）。
- **为什么改**：线上想调 max_tokens / feed_n 调不动——不是没生效的错觉，是真读不到；
  另外面板配置了 platforms 之后没法一眼确认「环境变量读没读到、读到的是不是这份」。
- **影响文件**：`tools/zy.py`（`_ai_get` 多一次归一键兜底查找，约 +4 行）、
  `tools/hotwords_probe.py`（新增 `_source_of` / `env_report`，头部接线，约 +58 行）。
- **怎么验证**：面板重跑预演，头部应出现 `AI_CONFIG 来源：环境变量 AI_CONFIG` 和
  每项的 `← AI_CONFIG.xxx` 标注；把 AI_CONFIG 里 `temperature` 改成 0.8，
  报告应显示 `temperature = 0.8 ← AI_CONFIG.temperature`。
  旧键名不受影响：`words_per_account` / `api_key` / `base_url` 本来就能读到。

---

## v1.2.17 · 2026-12-05（仅 zy.py + tools/hotwords_probe.py：platforms 平台分块 + 平台名称）

> `tools/zy.py` 1.2.16 → **1.2.17**（6675 行 / `f8c88745`）；`tools/hotwords_probe.py` 1.0.14 → **1.0.15**（789 行 / `eb59e636`）。
> 脚本本体 `microsoft-rewards.user.js` 没动，仍是 1.2.3。

- **改了什么**：
  1. `AI_CONFIG` 新增 **`platforms` 平台分块**写法（推荐给多平台场景）：
     ```json
     "platforms": [
       {"name": "聚合站A", "base_url": "https://a.example.com/v1", "api_key": "sk-aaa",
        "models": ["deepseek-chat", "deepseek-flash"]},
       {"name": "DeepSeek官方", "base_url": "https://api.deepseek.com", "api_key": "sk-bbb",
        "models": ["deepseek-chat"]}
     ]
     ```
     一个元素一个平台，顺序即优先级；平台内模型从前往后试；key 失效时该平台每条都会
     401，等于整站跳过，自动落到下一个平台。块内也可只写单个 `model`。
  2. 每条配置支持 **`name` 平台名称**（别名 `platform` / `label` / `备注`），纯展示：
     日志、诊断、预演头部显示「平台名·模型名」，如 `聚合站A·deepseek-chat`；
     没配名字的跨平台条目仍用域名区分。顶层写一个 `name` 可作为平铺字符串项的默认名。
  3. **老写法全部兼容**：平铺 `models`（1.2.16）、`model` 单串、什么都不配（单条）行为不变；
     `platforms` 和 `models` 可以混写，platforms 在前。
  4. 修了一处连锁问题：platforms 把 key 分散在各平台块里、顶层 `AI_API_KEY` 为空，
     主流程会误判「未配置 AI_API_KEY」直接走兜底。现在改成整条链上找 key。
- **为什么改**：1.2.16 的平铺 `models` 写跨平台要每条自带 base_url/api_key，配置重复、
  一眼看不出哪家是哪家；用户实际用的是聚合平台 + 备用官方平台两级结构，需要平台名
  在日志里直接可读。
- **影响文件**：`tools/zy.py`（`_ai_provider_list` 重写、`_p_label`/`AI_MODEL_LABEL` 新增、
  `_ai_one_provider`/`_ai_hotwords`/`_ai_diag_brief` 带 name、三处日志改用 label、
  key 判定改链上查找）；`tools/hotwords_probe.py`（`has_ai_key`/`first_key` 新增，
  `chain_desc` 显示平台名，4 处 key 判断改链上查找）；`tools/ai-config.example.json` 重写；
  README 多模型章节更新。
- **怎么验证**：
  1. `python tools/hotwords_probe.py --cache 0` 头部应显示
     `模型   平台名·模型 → 平台名·模型（…；N 条按顺序降级）`。
  2. 故意把第一个平台的 key 改错，日志诊断应出现
     `换过 N 个模型：聚合站A·xxx（HTTP 401 …）`，并自动落到第二个平台出词。
  3. 没配 platforms/models 的老配置不受影响，日志显示和 1.2.16 一致。

## v1.2.16 · 2026-12-05（仅 zy.py + tools/hotwords_probe.py：AI_CONFIG 支持多模型/多平台按顺序降级）

> `tools/zy.py` 1.2.15 → **1.2.16**（6617 行 / `49768aca`）；`tools/hotwords_probe.py` 1.0.13 → **1.0.14**（760 行 / `354a9bd3`）。
> 脚本本体 `microsoft-rewards.user.js` 没动，仍是 1.2.3。

- **改了什么**：`AI_CONFIG` 新增 `models` 数组，按顺序当**降级链**用。
  ```json
  "models": ["deepseek-chat",
             {"model":"qwen-max","base_url":"https://dashscope.aliyuncs.com/compatible-mode/v1","api_key":"sk-qwen"}]
  ```
  每条只需 `model`，`base_url`/`api_key` 不写就继承顶层；也认 `"models": "a,b"` 一行写法；
  同一 `(base_url, model)` 自动去重。**不配 `models` 就是单条**，老配置一个字不用改。

- **切换时机**：某条出词数 ≥ 该号 AI 配额 → 就停，不问下一条（不白烧额度）；
  出词不够或报错（402/限流/模型名不存在/超时）→ 直接换下一条；
  全都没成 → 抛最后一个错误，词表走热搜兜底，和以前一样不影响签到。

- **为什么改**：用户要「配多个模型按顺序试」，而且要能顺手加别的平台。
  以前 `AI_MODEL` 只能是单个字符串，换平台还得连 `base_url`/`api_key` 一起改，
  一份配置里装不下两家的凭据。

- **改动细节**：`_ai_hotwords` 拆成 `_ai_one_provider`（单条出词+截断重试）和
  `_ai_hotwords`（按链循环、选最优）；`_THINK_OFF_OK` 从全局布尔改成
  `{base_url: bool}`，因为不同平台的 `thinking` 支持情况不一样，不能一个 400 就把全网关了。

- **怎么验证**：
  1. 日志 `🤖 AI 生成 N 条 / M 组链（qwen-max，…）` 括号里是**实际用上的那条**。
  2. 把第一条的 key 改错，应该看到它自动换到第二条且正常出词；
     全部改错则 `换过 2 个模型：deepseek-chat（HTTP 401 …）…`。
  3. 预演头部：`模型 deepseek-chat@api.deepseek.com → qwen-max@dashscope…（2 条按顺序降级）`；
     `--model qwen-max` 会自动带上该条配置里的地址和 key，不会打错平台。

## v1.2.15 · 2026-12-05（仅 zy.py + tools/hotwords_probe.py：AI 写出来的硬负面词也挡掉了）

> `tools/zy.py` 1.2.14 → **1.2.15**（6513 行 / `0b8eb053`）；`tools/hotwords_probe.py` 1.0.12 → **1.0.13**（720 行 / `85d29a3d`）。
> 脚本本体 `microsoft-rewards.user.js` 没动，仍是 1.2.3。

- **改了什么**：新增 `HOTWORD_AI_BAD`，在 AI 出词之后过一遍——
  讣告/去世/殉职/猝死/自杀/猥亵/性侵/获刑/杀人/拐卖/家暴/刺伤/霸凌，
  以及「男子/女子/小伙/大爷…」开头的新闻主角体。**命中就整组丢**（不是只删那个词），
  因为链首没了之后，剩下的追问会变成「红秀 怎么了」这种没头没尾的孤立词。
  日志和预演会显示挡掉几条。

- **为什么只挡这一小撮**：`HOTWORD_NEGATIVE` 里还有 谣言/退保/维权/起诉，那是给直采和兜底用的；
  「保险 退保 划算吗」本身是正常搜索，AI 出词时套全套会误伤真词。
  代价是模型写的「云旗 郝熠然 起诉 红秀」这类饭圈纠纷词仍会留下——那属于词质量问题，
  不是安全边界，要挡得另定规则。

- **为什么改**：规则 6 早就写了「剔除负面事件」，但模型并不总守。实测：
  chat 写过 `提前退保 谣言`，flash 写过 `云旗 郝熠然 起诉 红秀`；
  而此前 AI 出词这条路**一道过滤都没有**，直采和兜底反而有。

- **怎么验证**：
  1. 正常跑一轮，看有没有 `🚫 AI 出词挡掉 N 条（讣告/犯罪/新闻主角体这类硬负面）`；
     多数日子是 0 条，出了就是模型确实写了负面。
  2. `--compare` 里会显示在某一行末尾：`… 出 1237 token · 挡掉 4 条负面`。
  3. 词表条数不会因此明显变少——这条只影响 AI 配额，缺的由热搜兜底补。

## v1.2.14 · 2026-12-05（仅 zy.py + tools/hotwords_probe.py：兜底不再塞负面新闻，预演会提示引擎旧版）

> `tools/zy.py` 1.2.13 → **1.2.14**（6491 行 / `74e80dc2`）；`tools/hotwords_probe.py` 1.0.11 → **1.0.12**（715 行 / `54aaab6b`）。
> 脚本本体 `microsoft-rewards.user.js` 没动，仍是 1.2.3。

- **改了什么**：
  1. 新增 `HOTWORD_NEGATIVE`：讣告/去世/身亡/殉职/猥亵/性侵/获刑/车祸/癌症/谣言/维权…
     这类词**任何档位都不许进词表**（直采、宽松兜底、末位兜底三处都加了判定）。
  2. 兜底第四档不再「什么都不挡」：原来 AI 一挂就把池子原句直接塞进词表，现在这一档
     限 **4~14 字**，并且仍要挡负面词 + 媒体腔 + 帖子体 + 事件体；挡完不够就少几条，
     日志会写 `⚠️ 可用热搜词只有 N 条（目标 M）`。
     实测今天 180 条池子：前三档出 33 条，第四档再出 36 条，凑满 60 条，一条负面都没有
     （改之前同一批池子能带进 5 条讣告/猥亵/去世类）。
  3. 预演多一段「引擎偏旧」检查：面板里那份 `启动浏览器_朱雀.py` 缺新开关时直接列出
     少了哪几项，避免又是「预演新版 + 引擎旧版」白跑一轮。
  4. `🤖 素材` 那行在旧引擎下改说「旧引擎写死 90」——之前显示 `AI_FEED_N=90` 会让人
     以为能调，其实调了没反应。

- **为什么改**：用户跑了 `--ratio 0 --compare`，flash 出 0 条，词表退回热搜兜底，
  结果 60 条里有：
  `那威家属发布讣告`、`男子假扮女童隔空猥亵获刑15年半`、`男子打工感染病菌去世已被认定工亡`、
  `金融监管部门要求提前退保系谣言`、`智力1岁女孩妈妈回应不生二胎`。
  这些是兜底第四档直接取池子原句带进来的——prompt 规则 6 明令剔除负面，但兜底路径
  绕过了所有过滤。签到脚本整天搜这类词，既不像是人搜的，也不该出现。

- **怎么验证**：
  1. 重传 `tools/zy.py` 后跑 `python tools/hotwords_probe.py --no-ai`：
     直采那行的词里不该再出现讣告/获刑/猥亵一类。
  2. 故意把模型名写错（或 `--ratio 0` 配 flash）让 AI 出 0 条，看词表：
     应该只有干净的热搜词，条数可能不足 60，日志有 `⚠️ 可用热搜词只有 N 条`。
  3. 正常有 AI 的天数不受影响——这一档本来只在「筛过的词不够」时才用到。

## v1.2.13 · 2026-12-05（仅 zy.py + tools/hotwords_probe.py：素材条数可调，不再固定 90 条）

> `tools/zy.py` 1.2.12 → **1.2.13**（6460 行 / `ba5df556`）；`tools/hotwords_probe.py` 1.0.10 → **1.0.11**（697 行 / `be958373`）。
> 脚本本体 `microsoft-rewards.user.js` 没动，仍是 1.2.3。

- **改了什么**：
  1. 新增 `AI_FEED_N`（默认 90，可 20–320）：喂给 AI 的素材条数，原来是写死的 `pool[:90]`。
  2. 预演多一行 `🤖 素材 喂给 AI 前 90/180 条（AI_FEED_N=90，调到 180 就是全塞给它）`，
     一眼看到 AI 实际看到多少、池子里还剩多少没用上。

- **为什么改**：用户问「热搜词不筛选直接塞给 AI 让它出」。
  实际是**两件事要分开看**：
  - AI 输入本来就没过直采那五道筛。`_fetch_hot_pool` 给 `pool` 的过滤只有
    `_material_ok`（2–32 字、剔下载站用语/长数字型号），媒体腔、事件句、八卦全在里头；
    `_direct_ok` 那套只作用于「不经 AI 直接进词表」的 12 条。
  - 唯一算「筛」的是 `pool[:90]` 这个截断——但那不是质量筛，是控制 prompt 长度，
    防止长尾垃圾把模型带偏。现在把它做成 `AI_FEED_N`，想全塞就调到池子上限。

- **怎么验证**：
  1. `python tools/hotwords_probe.py` → `🤖 素材 喂给 AI 前 90/181 条`。
  2. `AI_FEED_N=320 python tools/hotwords_probe.py` → 变成 `181/181 条`，AI 的入 token
     会跟着涨一倍左右（这属于正常，不是计费 bug）。
  3. 想让 12 条直采也交给 AI：`--ratio 0`。代价是结果率——AI 词约八成搜不到结果，
     签到只认「搜到东西」，所以默认留 12 条兜底。

---

## v1.2.12 · 2026-12-05（仅 zy.py + tools/hotwords_probe.py：直采放宽到 5–10 字，另加事件体过滤）

> `tools/zy.py` 1.2.11 → **1.2.12**（6456 行 / `faad820a`）；`tools/hotwords_probe.py` 1.0.9 → **1.0.10**（693 行 / `56c87f4f`）。
> 脚本本体 `microsoft-rewards.user.js` 没动，仍是 1.2.3。

- **改了什么**：
  1. **直采词长度 2–6 字 → 5–10 字**。新增 `HOTWORD_DIRECT_MINLEN`（默认 5），
     `HOTWORD_DIRECT_MAXLEN` 默认 6 → 10，两个都能用环境变量改。
  2. **新增「事件体」过滤** `HOTWORD_DIRECT_EVENT`（默认开）：带 `了/已/否认/回应/发布/
     讣告/去世/哪些/火了/刷屏…` 这类事件标记的整条丢掉。可用 `HOTWORD_DIRECT_EVENT=0` 关。
  3. 面板日志那行改成 `已剔媒体腔 / 不在 5~10 字的标题`，预演的直采行同步。

- **为什么改**：用户反馈 2–6 字那一档出来的是「八仙 / 懦夫 / 故土 / 黑球 / 空枪」这种
  片名和常用词撞车的短词，单看像机器硬塞的。放宽到 5–10 字后**立刻暴露新问题**——
  这一档热榜里几乎全是事件标题（白鹿鞋穿反了 / 白小纯青稚已和好 / 那威家属发布讣告），
  比 2 字词更假，还会把讣告、离世这类负面事件带进词表（prompt 规则 6 明令剔除）。
  所以长度放宽必须和事件体过滤一起上，不能只改长度。

- **实测（2026-12-05 00:14，180 条热榜）**：
  - 只改长度：候选 22 条，含「白鹿鞋穿反了」「白小纯青稚已和好」「那威家属发布讣告」
    「含黄字的古诗词有哪些」「网红脆皮捏捏火了」。
  - 长度 + 事件体：候选 15 条，剩「浙江作业熔断机制」「个人博客搭建过程」「罗小黑战记」
    「加油时不要让一次加满」「燕云十六声」这类。12 条配额够用，不用热搜兜底。
  - 单测：`八仙/懦夫/讣告` 全 False，`浙江作业熔断机制` True，11 字候选 False。

- **怎么验证**：`python tools/hotwords_probe.py --no-ai` 看 `📌 直采` 那一行——
  应显示 `5~10 字`，且清单里不再出现 2 字片名词和「…了」「…回应」式事件句。
  清单短于 12 条时会打 `⚠️ 候选比配额少`，那是当天热榜确实没货，不是筛坏了。

---

## v1.2.11 · 2026-12-05（仅 zy.py + tools/hotwords_probe.py：推理模型能关思考了，预演可换模型对比）

> `tools/zy.py` 1.2.10 → **1.2.11**（6439 行 / `cba95261`）；`tools/hotwords_probe.py` 1.0.7 → **1.0.9**（691 行 / `6bbb8bb8`）。
> 脚本本体 `microsoft-rewards.user.js` 没动，仍是 1.2.3。

- **改了什么**：
  1. **推理模型先试关思考**：模型名里带 `flash` / `reason` / `r1` / `think` / `qwq` / `o1` 这类时，
     请求自动带 `thinking={"type":"disabled"}`。服务商不认这个参数会返 400，脚本立刻去掉它重发
     一次并在本进程内记住"这家不吃这套"，后面不再带——不会因为多一个空参数把整轮搞挂。
  2. **关不掉就一次给足预算**：不思考的模型按 `max_tokens`（4000）起步；关不掉思考的推理模型
     直接按 `retry_tokens`（8192）起步。以前是先撞 4000 再重试，白等一整轮（一次思考十几秒）。
  3. **新增 `AI_THINKING`**：`auto`（默认，按模型名猜）/ `off`（一律带关闭参数）/
     `on`（从不带）。可写进 `AI_CONFIG`，也能用单项环境变量。
  4. **预演支持换模型，两个模型已内置**：`--compare` **不带值就比 `deepseek-chat` 与
     `deepseek-flash`**（`COMPARE_DEFAULT`），也可以 `--compare a,b` 指定别的；
     `--model deepseek-flash` 只换这一轮、不做对比。同池同种子各跑一遍，词表并排打印 +
     一张对照表（条数 / AI 产出 / 链 / 耗时 / 2-6·7-12·13+ 占比 / 含英文 / 重复）。
  5. **对比模式超时放宽到 180s**（只在对比那一轮生效，跑完恢复原值）：推理模型单次思考
     三四十秒，撞上限还要按 8192 再来一次，沿用 60s 会半路超时、白等。
  6. **参数错误提前拦**：`--compare` 只给一个模型、或和 `--no-ai` 同时用，在抓热榜之前
     就报错退出——抓一轮要打十几个接口，先跑完再报错等于白等还容易撞 429。
  7. 诊断行多一项 `已关思考`，能看出这次到底有没有把思考关掉。

- **为什么改**：面板实跑 `deepseek-flash` 的结果不理想，想换模型试，但 v1.2.10 的路径是
  「先按 4000 撞墙 → 再按 8192 重试」，两次都是思考写完、正文 0 字，等于模型白跑两遍。
  根因不是模型笨，是思考开关没试着关、预算也没给在第一次上。

- **怎么验证**：
  1. `python tools/hotwords_probe.py --compare`（不带值就是这两个模型）
     —— 两个模型都该出现「AI 产出」大于 0；某行显示 0 且带 ⚠️，就是这家服务商关不掉思考、
     8192 也不够写正文，那一行不参与分布评比。
  2. 单跑 `--model deepseek-flash`，日志里的诊断应带 `已关思考`，且链里不出现
     「额外N条」「目标长度分布」这类句子（出现即说明又在拿思考当词表）。
  3. 只换模型没换逻辑时，直采那 12 条对两个模型必须逐字相同（固定筛选 + 同一随机种子）。

---

## v1.2.10 · 2026-12-04（仅 zy.py + tools/hotwords_probe.py：推理模型把预算吃光，改重试 + 不再拿思考当词）

> `tools/zy.py` 1.2.9 → **1.2.10**（6397 行 / `b64eaed3`）；`tools/hotwords_probe.py` 1.0.6 → **1.0.7**（500 行 / `67cb903f`）。

- **改了什么**：
  1. **不再把 `reasoning_content` 当词表**。v1.2.9 那个「content 空就读 reasoning」的兼容是错的：
     推理模型在里面写的是思考过程（实测原话「额外4条短；中总28」），直接被当搜索词写进了词表。
     现在 reasoning 只用于诊断，绝不参与解析。
  2. **截断自动重试**：`finish_reason=length` 且词不够时，放大预算重来一次
     （`AI_RETRY_TOKENS`，默认 8192），并在 prompt 末尾追加「不要写任何思考过程」。
     两次取词多的那份，token 用量累加。
  3. **预算可配**：新增 `AI_MAX_TOKENS`（默认 4000）/ `AI_RETRY_TOKENS`（默认 8192），
     都能写进 `AI_CONFIG`。
  4. 诊断行更准：`正文=N字`、`思考=N字`、`已放大到 8192 token 重试过`。

- **为什么改**：面板实跑 `deepseek-flash` 的输出是
  `finish=length，content=2431字，取的是 reasoning_content`
  —— 1638 completion token 全花在思考上，正文一个字没写就撞上限，只捞出 3 条，
  其中「额外4条短；中总28」还是模型的思考碎片。

- **怎么验证**：
  1. 换 `model` 为 `deepseek-chat` 后应看到 `🤖 AI 48 条 / 16 组链`，`⚠️ 未过滤` 那行消失。
  2. 坚持用推理模型：日志应出现 `已放大到 8192 token 重试过`，且链里不再出现
     「额外N条」「目标长度分布」这类句子——出现即说明还在被当词表用，直接报 bug。

---

## v1.2.9 · 2026-12-04（仅 zy.py + tools/hotwords_probe.py：AI 返回 0 条时能自证原因）

> `tools/zy.py` 1.2.8 → **1.2.9**（6359 行 / `1b018713`）；`tools/hotwords_probe.py` 1.0.5 → **1.0.6**（494 行 / `384cf476`）。

- **改了什么**：
  1. **AI 诊断**：`_ai_hotwords` 新增 `diag`，记录 HTTP 状态、`model`、`finish_reason`、
     `content` 字数、`reasoning_content` 字数、返回开头 240 字。`_build_word_mapping`
     把它拼到「AI 只给了 N 条」后面；probe 再单独打两行「模型 / 返回」。
  2. **推理型模型兼容**：`content` 为空而 `reasoning_content` 有内容时，直接用后者解析，
     不再当成 0 条。
  3. **输出预算放宽**：`max_tokens` 从 `max(900, want*14)` 改成 `max(1500, want*26)`。
     中文 48 条词约 20 行 × 25~30 字，900 的旧上限在多账号时会把输出从中间截断。
  4. **解析加固**（`_parse_chains`）：剥 ``` 代码块与「好的，以下是」开场白；
     全角 `｜`、箭头 `→ / -> / => / ＞` 一律当 `|`；模型直接吐 JSON 数组也能拆；
     **只写「一行一词」没写 `|` 时一行一组**——旧逻辑会把整段塞进一组，一组最多 3 条，
     等于白丢几十条。
  5. probe 头部打印自带版本 `预演 v1.0.6`，换没换文件一眼能看出。

- **为什么改**：面板实跑 `v1.2.8` 出现 `⚠️ AI 只给了 0 条（要 48 条）`，
  但日志里没有任何线索——是模型名不存在、输出被截断、content 为空，还是格式全被
  `_word_ok` 过滤掉，四种原因长得一模一样。结果词表退化成 43 条热搜原词
  （`⚠️ 37 条是未过滤的热搜词`），看起来像「AI 就这水平」，其实一条 AI 词都没有。

- **怎么验证**：
  1. 面板再跑一次预演，若 AI 仍 0 条，会多出这几行：
     ```
     ⚠️  AI 只给了 0 条（要 48 条）（HTTP 200，model=deepseek-flash，content=0字）
        模型    deepseek-flash @ https://api.deepseek.com
        响应体  {"choices": [{"message": {"content": ""}}], ...}
        ↳ 模型返回空内容：多半是 model 名在这个服务商不存在…
     ```
     `content=0字` + `finish=stop` = 模型真的回了空串，换模型名；
     `finish=length` = 被截断，本次已把上限提到 1500 起。
  2. 正常时应看到 `🤖 AI 48 条 / 16 组链`，且 `⚠️ 未过滤` 那行消失。

---

## v1.2.8 · 2026-12-04（仅 zy.py + tools/hotwords_probe.py：掘金热搜词接入 + 必抓平台）

> `tools/zy.py` 1.2.7 → **1.2.8**；`tools/hotwords_probe.py` 1.0.4 → **1.0.5**。

- **改了什么**：
  1. **掘金改成必抓平台**：`HOTBOARD_MUST_PLATFORMS` = 豆瓣电影 / 微信读书 / HelloGitHub / 掘金，
     不参与「每轮只抓 16 个」的随机截断。以前 uapis 正常时也可能刚好把掘金摇掉，当天就没技术词。
  2. **新增掘金直连源（第 5 位）**：掘金的搜索热词接口要客户端签名，拿不到；
     改抓 `recommend_cate_feed` 的**分类推荐流**——后端 / 前端 / 人工智能 / 开发工具各取一页，
     等价于「今天技术圈在聊什么」。uapis 和 60s 都限流时，掘金词照样有。
  3. **多请求单平台**：源支持 `tasks`（同一平台按参数发多次），也支持 `method` / `body`（POST）。
     抓取结果按平台累加而不是覆盖。
  4. **素材宽度放宽**：新增 `_material_ok`（2~32 字），只用于「给 AI 当素材」。
     掘金/IT之家的技术标题普遍 20~30 字，原来按 20 字上限**整条丢掉**，
     AI 根本看不到技术话题。实测启用后技术类素材从 11 条涨到 23 条。
  5. **兜底仍然只取短词**：`tier4` 先取 20 字以内，不够才放宽——否则 AI 一挂，
     词表里会冒出「金正恩结束访华乘专列离开天津此次访华对朝鲜有哪些重要意义」这种整句。
  6. 掘金没取到时日志写一行 `↳ 今天没取到稀土掘金…`，不静默。

- **为什么改**：用户明确要「稀土掘金的热搜词」；此前掘金只是 44 个平台之一，
  既可能被随机截断，又因为同一条链路 uapis 限流就一起没了。

- **影响哪些文件**：
  - `tools/zy.py` —— 6267 行，MD5 前 8 位 `fa228fd5`
  - `tools/hotwords_probe.py` —— 476 行，MD5 前 8 位 `32d113fa`

- **怎么验证**：
  1. `python tools/hotwords_probe.py --diag`：应有一行 `5. 掘金 OK … 解析出 20 条 [juejin]`。
  2. 正式任务日志里 `🔥 热搜池：` 那段应出现 `掘金 4 请求 81 条`；
     uapis 正常时则表现为 `uapis 16/16 平台 …`（掘金已包含在内）。
  3. 词表应出现技术类词（如 `spring boot`、`前端`、`rust` 相关的短词），
     且每号仍是 60 条、最长不超过 20 字。

---

## v1.2.7 · 2026-12-04（仅 zy.py + tools/hotwords_probe.py：热榜改多源，一个接口挂了自动换）

> `tools/zy.py` 1.2.6 → **1.2.7**；`tools/hotwords_probe.py` 1.0.3 → **1.0.4**。
> 只改「热榜从哪抓」，词表生成、直采比例、签到流程一行未动。

- **改了什么**：
  1. **热榜改成多源**：原来只认 `uapis.cn` 一个接口，现在按优先级排了一张源表
     （`HOTBOARD_SOURCES`），一个源整体不可用就换下一个：
     `uapis` → `60s` → `codelife` → 豆瓣热门 → 百度热搜 → IT之家热榜 → B站热门。
     后 4 个是单平台源，只在前面都没给出「实体词」时补位（直采种子不能断）。
  2. **撞 429 只熔断当前源**，不再全局停手：直接换下一个源继续抓，词不会因为某个接口
     限流就当天断供。
  3. **换源会写在日志里**：`🔥 热搜池：codelife 3/3 平台 132 条 → 豆瓣热门 1/1 平台 20 条`，
     下一行 `↳ 换源记录：uapis 失效（HTTP 429×3）、60s 失效（HTTP 429×3）`。
  4. **解析改成通用挖标题**（`_hb_walk`）：各源返回结构差太多（`list` / `data` /
     `subjects` / `Result` / `cards.content.content.word`），递归找标题字段，
     对方改版也不容易整个挂掉。
  5. **自己的接口也能加**：`HOTBOARD_APIS='https://你的/api?type={p};https://另一个/hot'`
     （`;` 或换行分隔），自动排到最低优先级兜底；不带 `{p}` 的整条只请求一次。
  6. `--diag` 改成**逐个源**列状态并显示「解析出 N 条」，一眼看出哪个源还活着。

- **为什么改**：上一版把「不撞 429」做成了节流 + 熔断，但**只有一个接口**——
  一旦这个接口对出口 IP 限流，当天就没词可用，只能靠历史词池（旧热点，不像人）。
  多个源各自独立计数，一个挂了换一个才是真正的兜底。

- **影响哪些文件**：
  - `tools/zy.py` —— 6214 行，MD5 前 8 位 `46405631`
  - `tools/hotwords_probe.py` —— 478 行，MD5 前 8 位 `1994242d`

- **怎么验证**：
  1. `python tools/hotwords_probe.py --diag`：应看到每个源一行，
     uapis 可能是 `HTTP 429`，但只要后面有任意几行 `HTTP 200 … 解析出 N 条` 就没事；
     末行会写 `可用源：codelife、豆瓣热门、百度热搜…`。
  2. 正式任务日志看 `🔥 热搜池：` 后面跟的是哪个源的名字——不再是固定的 uapis。
     如果第一行是 `↳ uapis 没拿到词（HTTP 429…），换下一个源`，说明换源生效了。
  3. 词表依旧应满 `每号 60 条`；`📌 直采 N 条通过筛选` 里 N 应 ≥ 12。

---

## v1.2.6 · 2026-12-04（仅 zy.py + tools/hotwords_probe.py：热榜抓取节流与兜底）

> `tools/zy.py` 1.2.5 → **1.2.6**；`tools/hotwords_probe.py` 1.0.2 → **1.0.3**。
> 只改「热榜怎么抓、抓不到怎么办」，词表逻辑与签到流程一行未动。

- **改了什么**：
  1. **抓取节流**：原来是 12 并发把 44 个平台一次打过去，现在 3 并发、16 个平台
     （白名单 3 个必须抓，其余随机），每个 worker 发请求前随机等 0.5~1.1 秒，
     折算约 3 个/秒。可用 `HOTBOARD_MAX_PLATFORMS` / `HOTBOARD_WORKERS` 调。
  2. **429 熔断**：一旦某个平台返回 429，立刻停止抓剩下的（这是出口 IP 级限流，
     继续打只会拉长冷却），日志写「撞 429 后跳过 N 个」。
  3. **词池落盘兜底**：成功抓到的词池存 `HOTWORDS_DIR/pool.json`；全部平台都没返回时，
     自动改用最近 2 天内抓到的池子（热点不新，但搜索仍有结果），不再当天无词可用。
  4. **诊断模式**：`python tools/hotwords_probe.py --diag` 只测连通性——DNS、代理、
     三个代表平台的 HTTP 状态、AI 端口；池子为空时也会自动打一遍。
  5. 日志从「N 个平台有返回」升级为带失败原因：「未返回：HTTP 429×12」。

- **为什么改**：面板调试时热榜 0 条，本机复现同样是 `HTTP 429 请求过于频繁`——
  不是容器网络问题，是当天反复测试把出口 IP 的配额打满了；而 44 个请求瞬间并发这个
  设计本身也容易踩线，每天正式跑一次都可能撞。

- **影响哪些文件**：
  - `tools/zy.py` —— 6086 行，MD5 前 8 位 `f7d80fd5`
  - `tools/hotwords_probe.py` —— 459 行，MD5 前 8 位 `8afef589`

- **怎么验证**：
  1. `python tools/hotwords_probe.py --diag`：正常应三行 `HTTP 200`；
     若是 `HTTP 429`，等十几分钟再试，别连续跑。
  2. 正式任务日志看 `🔥 热搜池：16/16 个平台有返回`；限流时会写
     `未返回：HTTP 429×N`，并紧跟一行 `↳ 改用 X 日抓到的词池`。
  3. 首次成功后 `ls /app/data/hotwords/pool.json` 应存在（下次限流靠它兜底）。

---

## v1.2.5 · 2026-12-04（仅 zy.py + tools/hotwords_probe.py）

> `tools/zy.py` 1.2.4 → **1.2.5**；`tools/hotwords_probe.py` 1.0.0 → **1.0.2**。
> 只动「词表怎么凑满、预演脚本怎么读配置」，签到/上报/配额/预算/唤醒一行未动。

- **改了什么**：
  1. **预演脚本改成和 `zy.py` 同一套读配置**：都落到 `AI_CONFIG`。查找顺序
     `--ai-key` → `--ai-config` / `--ai-config-file` → `tools/ai-config.json` → 环境变量。
     新增 `--ai-key sk-xxx`，只给密钥即可跑，不用在 Windows 上拼 JSON 引号。
  2. **每号词表收口到正好 `per` 条**。链是整组拿的（放不下就跳过），直采又要剔掉和 AI
     同名的词，两边合计会缺 2~6 条；现在统一补齐并裁齐，日志打一行
     `✅ 完整：2 个账号 × 60 条 = 120 条，无重复`。
  3. **兜底模式补满 `per` 而不是 `n_ai`**。AI 挂了/没配 key 时，旧逻辑只补到 48 条就分发，
     词表平白少 12 条；现在按整表补，并多留 15% 余量给多账号各抽各的。
  4. **单账号不再少拿一成**。`_distribute` 里 0.9 折扣本意是防多账号词表完全相同，
     单账号时纯属白丢条数，已加 `n_accounts > 1` 条件。
  5. **`.gitignore` 加 `tools/ai-config.json` 和 `.wrjf/`**，本机密钥不会误提交。
  6. **预演脚本在容器/面板里也能跑**。面板里没有 `zy.py`，只有改名后的
     `启动浏览器_朱雀.py`（调试时还会被复制成 `.__debug_<uuid>.py`），
     现在按文件名加载同目录那一份；加载到旧版（缺 `_pick_direct` 等）会提示
     「先把面板脚本换成 1.2.5」，不再报 `ModuleNotFoundError: No module named 'zy'`。
     不带参数时直接用面板的 `AI_CONFIG` / `BING_ACCOUNTS`。

- **为什么改**：预演脚本原来只能靠 `--ai-config` 手动塞 JSON，本机没配就静默降级成热搜兜底，
  打出来的不是完整词表；而完整词表实测每号只有 56~58 条（2 号里 long 58、marvin 56），
  和「每号 60 条」对不上。根因不在 AI，在分发：整组链 + 直采去重 + 兜底按 `n_ai` 三处各留缺口。

- **影响哪些文件**：
  - `tools/zy.py` —— 6005 行，MD5 前 8 位 `d48ee26c`
  - `tools/hotwords_probe.py` —— 378 行，MD5 前 8 位 `91f499d0`
  - `.gitignore`、`README.md`（用法段）

- **怎么验证**：
  1. 本机跑 `python tools/hotwords_probe.py --ai-key sk-xxx`（或先建 `tools/ai-config.json`），
     末尾应出现 `✅ 完整：N 个账号 × 60 条 = M 条，无重复`。
  2. 看 `📌 实际直采 12 条/号` —— 直采配额已能抽满，不再被 AI 同名词打到 8 条。
  3. 不配 key 直接跑，应看到三种配法提示并以退出码 3 结束（不再静默出兜底词）。
  4. 容器里跑真实任务，日志 `🔤 每日搜索词` 段后应看到 `source=ai` 且每号条数 = 60。
  5. 面板「调试」里直接执行预演脚本：头部应显示
     `引擎 启动浏览器_朱雀.py v1.2.5`；若显示 1.2.3/1.2.4，说明面板那份还没换，
     脚本会直接报「太旧、缺哪些函数」，不会抛 `No module named 'zy'`。

---

## v1.2.4 · 2026-12-04（zy.py + 脚本本体：搜索词直采 + 跨天不重复开链）

> 两侧配套发布：`tools/zy.py` 1.2.3 → **1.2.4**，脚本本体 1.2.2 → **1.2.3**。
> 只改「词从哪来、链开过没有」，签到/上报/配额/预算/唤醒一行未动。
> 另新增 `tools/hotwords_probe.py`（1.0.0），只验证词，不启动浏览器。

- **改了什么**：
  1. **zy.py 加直采**。每账号的 N 条里，按 `HOTWORD_DIRECT_RATIO`（默认 0.2 = 12/60）
     直接取热榜里筛过的短实体词，剩下的交给 AI。直采词单独抽、各号不重样，
     并追加到 `data`（不进 `chains`，不占每轮 2 条链的名额）。
  2. **筛子有四档**：直采（2–6 字 / 纯中文 / GB2312 常用字 / 无媒体腔 / 无帖子体）；
     AI 不够时的兜底依次降级——筛过的实体词 → 纯中文 ≤8 字 → 才允许未过滤热搜词，
     走了最后一档会在日志里写明几条。
  3. **白名单收窄到 3 个平台**（豆瓣电影 / 微信读书 / HelloGitHub）。实测 44 个榜单，
     其余标题全是「XX官方回应XX」「临时超短趋势楼交流贴」这类长句，当搜索词一眼假。
  4. **AI 挂掉不再叠直采**。兜底词本身已是热榜词，再叠一遍只会同源重复、
     把 40 多条缩水到 20 出头。
  5. **脚本加跨天链去重**。`chainState` 把当天开过的链按「链首词前 8 字」记指纹，
     归档最近 2 天；`nextChainWord` 跳过近两天开过的链，剩下的才走 55% 开链骰子。
     索引 `used` 只管当天（词表每天换），跨天只能靠词本身认。
  6. **多账号词表不再整池重叠**。词池刚好够一轮时，每号按 72%~90% 取而不是全拿；
     池子富裕时照常凑满 N 条（旧逻辑会让每号固定少 9 条）。
- **为什么改**：
  1. AI 词的可用率约 20%——prompt 要求「话题来自热榜标题」，热榜本身被新闻/游戏/梗占满，
     改写出来还是那些怪词，搜出来没结果；签到判定只认「搜到东西」，结果率必须靠直采兜住。
  2. 话题链只在同一天内去重，第二天换了词表又从同一批主题开链——连续几天都钻「手机 价格」
     「金价 一克」，是最容易被看出机械的模式。
  3. 用户明确要求「怕太假被识别」，所以直采宁可少也不要脏词：`HOTWORD_DIRECT_MAXLEN`
     从 10 收到 6，理由见下条验证。
- **影响文件**：
  - `microsoft-rewards.user.js` 1.2.3 · 11847 行 · `b8fd0c0e`
  - `tools/zy.py` 1.2.4 · 5954 行 · `3aae4f68`
  - `tools/hotwords_probe.py` 1.0.0 · 170 行 · `85dd1398`（新增）
- **怎么验证**：
  1. 不上容器：`python tools/hotwords_probe.py --no-ai` 先看纯热榜能筛出什么词；
     带 `--save tmp/w.json` 存一份。加 `--ai-config '{"api_key":"sk-..."}'` 再看带 AI 的完整词表。
  2. 看直采质量的口径：输出里 `📌 直采` 后面的词应该是「罪与罚」「峡湾」「罗小黑战记」这种
     2–6 字实体词；出现「XX回应」「XX版本更新」「FM27」就是筛子漏了，把词发回来收紧规则。
  3. 上容器后看这四行：
     ```
     🔤 每日搜索词：每账号 60 条（AI 48 + 直采 12），共 N 个账号
     🔥 热搜池：X/44 个平台有返回 → 清洗去重后 N 条（其中实体词平台 M 条可用于直采）
     📌 直采 12 条/号（候选 NN 条，已剔媒体腔 / 超 6 字的长标题）
     ✅ long 60 条 / 14 组链 → /app/data/hotwords/long.json
     ```
  4. 若出现 `⚠️ 其中 N 条是未过滤的热搜词`，说明当天干净词不够（多发生在 AI 报错/没额度时），
     补上 key 后该行应消失。
  5. 跨天链去重看脚本日志 `🧵 话题链 n/2：…`：连着两天不应出现同一条链的首词。

---

## v1.2.3 · 2026-12-04（zy.py + 脚本本体：话题链联动搜索）

> 两侧配套发布：`tools/zy.py` 1.2.2 → **1.2.3**，脚本本体 1.2.1 → **1.2.2**。
> **只改词源与取词顺序，签到/上报/配额/预算/唤醒一行未动。**

- **改了什么**：
  1. **zy.py 生成端保留链结构**。prompt 第 7 条改成「一行一组、组内用 `|` 分隔」，
     新增 `_parse_chains()` 按组解析（没有 `|` 的旧输出仍按空行分组，兼容）；
     文件新增 `chains` 字段，`data` 保持扁平不动。
     用 `|` 而不用空行，是因为模型漏一个空行就会把两组黏成一组、链直接错乱。
  2. **分发不拆组**。新增 `_distribute_chains()`：按整组分给账号，组内顺序不破坏；
     多账号时每号只取 70%~95% 的组，避免「池子刚好够数 → 每个号拿的完全一样」。
  3. **脚本按链消费（模式 A）**。新增 `nextChainWord()`：链内必定连着搜；
     **每轮最多 2 条链**，队列空时还有 55% 概率才开新链（不会一上来就顺着钻）；
     链与链之间、链外的词全部随机，不按文件顺序跑。
  4. **链游标存 GM**（`Config.wordChainState`，按日期+账号），跨轮续接、一天内每条链只走一次。
     一轮到点交班时链断在半路，下一轮从断点接着走。
  5. 链里的词若「今天已经搜过」，直接跳过取下一条，不因为外层去重把链打断。
- **为什么改**：链在三个地方被打散——`random.sample` 分账号时顺序丢了、文件只有平表没链边界、
  脚本每次 `randomRange(0, len-1)` 取词。结果 prompt 辛苦要求的「金价 → 金价今天多少一克 →
  金价还能买吗」实际跑成了三次互不相干的搜索。
- **模式 A 是什么**：每轮走 2 条完整链 + 其余独立词。人就是这样：钻几下、跳出去、再钻。
  全部按链走反而比人还整齐。
- **影响文件**：
  `microsoft-rewards.user.js` **11821 行 / `8a14a431`**（1.2.1 → 1.2.2）；
  `tools/zy.py` **5752 行 / `ebe815db`**（1.2.2 → 1.2.3）。
- **怎么验证**：
  - zy.py 启动日志：`🤖 AI 生成 58 条 / 23 组话题链`，以及
    `✅ long  58 条 / 23 组链 → /app/data/hotwords/long.json`；
  - 文件里能看到 `"chains": [["金价","金价今天多少一克"],...]`；
  - 脚本侧开链时打一行 `🧵 话题链 1/2：金价 → 金价今天多少一克 → 金价还能买吗`，
    紧跟着的 2–3 次搜索就是这条链，中间不插别的词；
  - 走热搜兜底时**不会有** 🧵 那行（`chains` 为空），行为与以前完全一致。

---

## v1.2.2 · 2026-12-04（仅 zy.py：`AI_CONFIG` 键名不再挑写法）

> v1.2.1 的补丁。只补键名归一，行为与配置项都没变。

- **改了什么**：`AI_CONFIG` 的键名先归一化再取值——去 `AI_` 前缀、去掉下划线与横线、转小写，
  再走一张别名表。于是下面五种写法完全等价：

  | 写法 | 能不能用 |
  |---|---|
  | `api_key` / `base_url` / `words_per_account` | ✅ 全小写下划线（推荐） |
  | `API_KEY` / `AI_MODEL` / `TIMEOUT` | ✅ 全大写、带 AI_ 前缀 |
  | `apiKey` / `baseUrl` / `wordsPerAccount` | ✅ 驼峰 |
  | `key` / `url` / `temp` / `words` | ✅ 简写 |
  | `AI_API_KEY` 放进 JSON | ✅ |

- **为什么改**：v1.2.1 只做了「转小写 + 去 `AI_` 前缀」，实测发现写 `apiKey` 会静默失效
  （归一成 `apikey`，取不到 `api_key`），而它当时不会报错——只是「AI 没生效」。
  这类静默失效最难查，干脆把所有写法都认下来。
- **影响文件**：`tools/zy.py` **5671 行 / `22c20a43`**（1.2.1 → 1.2.2）；其余文件未动。
- **怎么验证**：配成任意一种写法后看启动日志那行 `· 配置来源：AI_CONFIG 整包 … key=sk-xx…xxxx`，
  出现这行就说明整包被读到了；不出现说明 JSON 没解析成功或没配 `api_key`。

---

## v1.2.1 · 2026-12-04（仅 zy.py：AI 配置合并成一个 `AI_CONFIG` 变量）

> 与同日的「脚本本体 v1.2.1」是两次无关发布，只是版本号撞了。认版本带文件名。

- **改了什么**：新增环境变量 `AI_CONFIG`，把 AI 那七项配置塞进一段 JSON，面板里只填一个变量即可。

  ```json
  {"api_key":"sk-xxx","base_url":"https://api.deepseek.com","model":"deepseek-chat",
   "temperature":0.95,"timeout":60,"words_per_account":60,"enable":true}
  ```

  - 键名两种写法都认：`model` / `AI_MODEL`、`api_key` / `AI_API_KEY`，大小写不敏感；
  - 取值优先级：**`AI_CONFIG` > 单项环境变量 > 内置默认**。两处都配且值不同，日志打一行
    `⚠️ AI_MODEL=… 与 AI_CONFIG.model=… 冲突，以 AI_CONFIG 为准`，不让它变成「改了没生效」的黑洞；
  - JSON 写坏（少引号、写成单引号）不会让任务崩：打 `⚠️ AI_CONFIG 不是合法 JSON（…），已忽略`
    后回落单项变量；
  - 数值越界自动夹紧（`temperature` 夹到 0–2、`timeout` ≥10、`words_per_account` 20–200），
    不再因为填了 `9999` 直接抛异常。
- **为什么改**：面板里要填 6–7 个变量，漏一个就看不出效果（比如 key 配了但 `AI_HOTWORDS_ENABLE=0`），
  排查成本高。收成一个 JSON 之后，配置本身就是可复制、可贴群里的一段文本。
- **影响文件**：`tools/zy.py` **5659 行 / `8ddef8fa`**（1.2.0 → 1.2.1）；
  新增 `tools/ai-config.example.json`（示例，不含真实 key）；
  脚本本体未动，仍 **11722 行 / `05075be6`**。
- **怎么验证**：启动日志里新增两行（有 key 时）——

  ```
  每日搜索词 = deepseek-chat · 每账号 60 条（失败/额度不足自动退回热搜词）
    · 配置来源：AI_CONFIG 整包   接口 https://api.deepseek.com   temperature=0.95   timeout=60s   key=sk-ab…7890
  ```

  `配置来源` 写 `AI_CONFIG 整包` 说明整包生效；写 `单项环境变量` 说明 JSON 没解析成功或没配。
  key 只显示前后各几位，方便核对「配的是不是那一把」而不泄露。

---

## v1.2.1 · 2026-12-04（脚本本体：优先使用 zy.py 按账号下发的当日搜索词）

> 与同日的 `zy.py v1.2.0` 配套。**只改词源，不碰签到/搜索上报/预算/唤醒**。

- **改了什么**：
  1. `getHotSearchWord` 的词池优先取容器下发：`http://127.0.0.1:47831/zy-hotwords.json?name=<账号>`
     （47832/33、8080/81/82 依次回退，和端口表同一套地址）；
  2. `PortResolver.resolve()` 认领端口时顺手记下账号名（存 `Config.accountName`，跨 `@crontab` 上下文存活），
     新增 `fetchContainerWords()` 按这个名字取词；
  3. 拿到 ≥20 条就用它，直接 `return`——不再打 uapis 那十几个接口；
     一条都拿不到（脱离容器 / zy.py 版本旧 / 当天没生成）就照旧走原来的三级链，行为不变；
  4. 缓存新增 `fromContainer` 标记：容器池每账号只有几十条，不能拿「≥100 条」当复用条件，
     否则每轮都要重新取一遍。
- **为什么改**：搜索词直接决定行为特征。让 zy.py 每天按账号生成不同的词，
  比每个账号各自随机抓同一批热榜更像不同的人；同时也省掉每轮十几个接口请求（原来一天要打上百次）。
- **影响文件**：`microsoft-rewards.user.js`（1.2.0 → 1.2.1）。
- **怎么验证**：任务日志里应出现其中一条——
  - `🔥 使用容器搜索词：60 条（账号 long，来源 AI 生成）` ← 正常路径
  - `🔥 使用容器搜索词：60 条（账号 long，来源 热搜兜底）` ← AI 没额度/超时
  - `🔥 复用今日搜索词：60 条（容器下发，zy-hotwords）` ← 同一轮内第二次取词
  - 什么都没打、仍是 `🔥 中文热搜词已更新：N 条（uapis.cn …）` → 说明没拿到容器词，走的是原链路
- **指纹**：`microsoft-rewards.user.js` **11722 行 / `05075be6`**；`tools/zy.py` **5602 行 / `1a6168af`**。

---

## v1.2.0 · 2026-12-04（仅 zy.py：抓热榜 → DeepSeek 改写 → 按账号分发搜索词）

- **改了什么**：
  1. 启动前并发抓 44 个平台热榜（标准库 `urllib`，不依赖 `requests`），
     去标点 → 剔站点用语/版本号/连续数字 → 按前 6 字去重（同一话题多平台标题只留一条）；
  2. 把洗净的 90 条喂给 DeepSeek（默认 `deepseek-chat`，`temperature 0.95`），
     要求挑话题、压长短、剔梗词与灾难新闻、每 2–3 条拼成一条话题链，输出纯文本一行一条；
  3. 结果按账号分发：**各账号的词允许重叠，但集合不会完全相同**（避免两个号搜出同一批词）；
  4. 每账号写一个文件 `/app/data/hotwords/<账号>.json`（同时双写 `/usr/share/novnc/zy-hotwords-<账号>.json`），
     内容格式与热搜接口一致（`data[].title`），脚本可直接复用解析；
  5. 47831 只读接口新增路由 `/zy-hotwords.json?name=<账号>`，取不到该账号时回落到 `_default`；
  6. 当天生成过就复用（`hotwords/state.json` 记日期），同一天多次拉起不再重复烧 token。
- **为什么改**：热搜词 89% 是 7 字以上的媒体标题，直接拿来搜明显不像人；
  而纯 AI 造词又没有当日性、容易编造。折中办法是「热搜给事实、AI 给说法、失败就退回热搜原词」。
- **兜底（重要）**：没配 `AI_API_KEY` / 额度不足 / 超时 / 网络失败 / 返回不足每账号条数，
  都会自动退回清洗后的热搜词，日志里明确写一行 `↳ 改用热搜词兜底`。**签到流程完全不受影响。**
- **新增环境变量**（面板配置）：

  | 变量 | 默认 | 说明 |
  |---|---|---|
  | `AI_API_KEY` | 空 | DeepSeek 官方 key；不配则直接用热搜词 |
  | `AI_MODEL` | `deepseek-chat` | 模型名 |
  | `AI_BASE_URL` | `https://api.deepseek.com` | 接口地址 |
  | `AI_WORDS_PER_ACCOUNT` | `60` | 每账号生成多少条 |
  | `AI_TEMPERATURE` | `0.95` | 温度，低了词会死板 |
  | `AI_TIMEOUT` | `60` | 生成上百条要十几秒，别设太短 |
  | `AI_HOTWORDS_ENABLE` | `1` | 0 = 整套关掉，脚本走原链路 |
  | `HOTWORDS_REUSE_DAY` | `1` | 当天复用，不重复生成 |
  | `HOTWORDS_DIR` | `/app/data/hotwords` | 词文件目录 |

- **影响文件**：`tools/zy.py`（1.1.9 → 1.2.0）；脚本侧配套改动见同日 `v1.2.1`。
- **怎么验证**：
  - 启动日志应有：`🔥 热搜池：N/44 个平台有返回 → 清洗去重后 M 条`
  - 然后：`🤖 AI 生成 X 条（deepseek-chat，Ns，token 入 A / 出 B）` 或 `⚠️ AI 生成失败：…` + `↳ 改用热搜词兜底`
  - 每个账号一行：`✅ long  60 条 → /app/data/hotwords/long.json（接口 /zy-hotwords.json?name=long）`
  - 手动核对：`curl "http://127.0.0.1:47831/zy-hotwords.json?name=long"` 应返回该账号那份词
- **成本**：一天一次，约 2500 token，DeepSeek 约 **¥0.01/天**。
- **指纹**：`tools/zy.py` **5602 行 / `1a6168af`**；`microsoft-rewards.user.js` **11722 行 / `05075be6`**。

---

## v1.2.0-docs · 2026-12-04（仅文档与工具：说明文件合并、README 版本号自动同步）

> 只动文档与新增工具，**脚本本体仍 1.2.0、`zy.py` 仍 1.1.9，没有任何代码行为变化**，
> 容器侧不需要做任何操作。

- **改了什么**：
  1. 删掉根目录 `VERSION.md`，需要的内容并入 `README.md`——仓库里只留一份说明文件；
  2. 新增 `tools/version_sync.py`：以脚本 `@version` 为**唯一来源**，重写 README 顶部的版本表；
     带 `--check`（不一致时退出码 1）和 `--install-hook`（安装 pre-commit 钩子）；
  3. 装了 `.git/hooks/pre-commit`：每次 `git commit` 自动重写 README 并 `git add`，版本号不会再错位。
- **为什么改**：版本号散在四个文件里，另有一份手写的版本表要人肉同步，改完脚本经常忘记改文档，
  于是出现「文档写 1.2.0、脚本其实 1.1.8」这种要靠翻代码才能确认的情况。现在只保留一处真相源。
- **影响文件**：`README.md`（顶部改为自动生成块 + 重写《版本与更新》一节）、
  `tools/version_sync.py`（新增）、`VERSION.md`（删除）、`tools/CHANGELOG.md`。
- **怎么验证**：
  - `python tools/version_sync.py --check` → 打印「README 版本表已是最新」且退出码 0；
  - 把 README 里的脚本版本改成任意错值再 `git commit`，提交里 README 应已被纠回脚本版本；
  - 改了脚本 `@version` 后不动 README、直接 `git commit`，README 应自动跟着变。
- **指纹**：`README.md` **247 行 / `cf5f4814`**；`tools/version_sync.py` **195 行 / `5b012c33`**；
  `microsoft-rewards.user.js` 未动，仍 **11648 行 / `0d4eae5f`**。

---

## v1.2.0 · 2026-12-04（脚本本体：阅读进度汇总不再误报 0/30）

> 只改 `microsoft-rewards.user.js`（1.1.8 → 1.2.0），**`zy.py` / `sc_deploy.py` / `sc_sync.py` 不动**
> （仍分别 1.1.9 / 1.1.6 / 1.1.6，独立发版）。推送 main 后，容器下次任务启动时
> 由 `zy.py` 自动拉取并覆盖安装，不用手动换文件。

- **改了什么**：汇总行「📋 阅读 x/y」与通知里的阅读进度，改为「面板回读」与「本地当日记录」取较大值。
  阅读进度在三个时点写回 `state`：每轮拿到服务端进度时、每轮阅读循环结束后、读满时
  （原来只在读满时写）；新增 `state.readDay` 记录「这份进度属于哪一天」，跨天不作数。
- **为什么改**：2026-12-04 13:58 那轮汇总打的是

  ```
  📋 阅读 · ⏳ 0/30
  ✅ 达标 5/6 · 还差 1 项
  ```

  但 13:41:54 日志里明明是 `阅读进度 24/30`。根因：汇总前那次 `API.getRewardsInfo()`
  偶尔不返回阅读项（回读到 0），而 0 是「有限数」，原来的 `isFinite` 兜底拦不住；
  唯一的防回退分支 `if (readDone && ...)` 只在**当天已读满**时生效，读到一半（24/30）不保护，
  于是 0 把 24 盖掉了。任务本身没受影响（下一轮重新查询即恢复），但日志/通知会误导，
  `zy.py` 的进度指纹也会被记成 `阅读 0/30`。
- **影响文件**：`microsoft-rewards.user.js`、`tools/CHANGELOG.md`、`VERSION.md`（新增）、`README.md`（新增）。
- **怎么验证**：下次日志里如果阅读没读完（比如 `24/30`），汇总行应显示 `⏳ 24/30`，
  不再出现 `0/30`；读满时仍显示 `✅ 30/30`。达标分母不变，`阅读已执行但未完成（24/30）`
  这行日志的行为也不变。
- **指纹**：`microsoft-rewards.user.js` **11648 行 / `0d4eae5f`**；
  `tools/zy.py` 未动，仍 **5344 行 / `d8799f16`**。

---

## v1.1.9 · 2026-12-02（仅 zy.py：面板通知改走朱雀 notify 通道）

> 只改 `tools/zy.py`（1.1.8 → 1.1.9），**脚本本体不动（`@version` 仍 1.1.8）**。
> 把新版 `zy.py` 同步进容器覆盖即可，无需重建镜像或重发脚本。

- **改了什么**：删掉 v1.1.8 里 zy.py 自带的钉钉 webhook、加签/限流/关键词补齐和面板专用 token；
  `send()` 统一调用面板注入的 `notify.send(title, content)`（渠道在朱雀面板配置），
  面板未注入时降级为仅打印日志。启动日志改为 `通知通道 = 朱雀面板通知（渠道配置在朱雀面板）`。
- **为什么改**：用户要求面板通知直接调用朱雀面板的通知能力，不在脚本里手写 webhook/密钥配置。
  面板「脚本内发送通知」已提供 `from notify import send` 调用方式，截图确认。
- **影响文件**：`tools/zy.py`、`tools/CHANGELOG.md`、release-notes/v1.1.9.md。
- **怎么验证**：`py_compile` 通过；未注入 notify 时只打印日志；注入模拟 notify 模块后，`send()` 正确调用面板 helper。
- **生效方式**：容器里的 `启动浏览器_朱雀.py` 换成新版 zy.py；在朱雀面板的通知渠道里配置钉钉机器人即可。

---

## v1.1.8 · 2026-12-02（脚本本体 + zy.py：钉钉通知，支持三种安全设置）

> `microsoft-rewards.user.js` `@version` 1.1.7 → 1.1.8；`tools/zy.py` 1.1.7 → 1.1.8。
> 脚本本体走 Gitea raw 发布链路；zy.py 同步进容器覆盖即可，无需重建镜像。

- **改了什么**：
  - JS：`Notice.dingding` 除了裸 token / 完整 webhook，还支持 JSON
    `{"token":"...","secret":"SEC...","keyword":"..."}` 和 `token|secret|keyword` 简写；
    加签用纯 JS SHA-256 + HMAC 现算 `timestamp`/`sign`（不依赖 `crypto.subtle`），关键词缺失时自动补一行。
    缺省填入用户提供的**脚本专用** token。
  - zy.py：`send()` 增加钉钉通道，缺省填入用户提供的**面板专用** token；
    支持 `DINGTALK_WEBHOOK` / `DINGTALK_SECRET` / `DINGTALK_KEYWORD` 面板环境变量覆盖，
    加签计算、关键词补齐、每分钟 20 条限流，任何失败只打日志不影响任务。
- **为什么改**：用户希望任务完成/异常（JS）与启动、账号完成、收工（zy.py）都能进钉钉；
  钉钉要求关键词、加签或 IP 白名单三选一，旧代码只支持裸 token，加签机器人会返回 `310000 sign not match`。
- **影响文件**：`microsoft-rewards.user.js`、`tools/zy.py`、CHANGELOG、release-notes/v1.1.8.md。
- **怎么验证**：JS 签名与 Python `hmac` 对同一时间戳结果一致；zy.py 模拟 POST 验证默认 token、
  markdown 正文、关键词补齐、加签 URL 全部通过。
- **安全提示**：两个 token 已写进源码，会随仓库同步；如仓库有他人可读，请在钉钉后台轮换并改用环境变量/菜单覆盖。

---

## v1.1.7 · 2026-12-01（仅 zy.py：任务完成后无条件关闭浏览器）

> 只改 `tools/zy.py`（版本号 1.1.6 → 1.1.7），**脚本本体不动（`@version` 仍 1.1.7）**。
> 把新版 `zy.py` 同步进容器即可生效，不需要重新发布脚本、不需要重建镜像。

- **改了什么**：
  - `_ACCOUNT_BROWSERS` 登记/更新时补上 `user_dir`（3 处），账号完成回调 `close_browser()` 不再拿到 `None`；
    即使登记缺路径，也按账号名兜底拼出 `/data/profiles/user-<账号>`。
  - 关闭后复查 `get_running_pid()`，仍有残留就按 profile 精确清理。
  - `main()` 的 `finally` 改为**无条件**关闭全部浏览器（去重合并 `_ACCOUNT_BROWSERS` + `browsers`），
    不再看 `CLOSE_AFTER`；收工通知文案改为「已全部关闭」。
- **为什么改**：完成回调以前只存了 pid/port，没存 `user_dir`，`close_browser(None, port)` 在 CDP
  连不上时既找不到进程树、`kill_all_for_profile(None)` 又被异常吞掉 —— 用户看到「任务完成了但浏览器还开着」。
- **影响文件**：`tools/zy.py`、`tools/CHANGELOG.md`、`tools/release-notes/v1.1.7-zy.md`。
- **怎么验证**：账号完成日志出现 `✅ 账号 X 任务全部完成 → 关闭它的浏览器`；
  进程退出前出现 `🚪 任务结束，正在关闭全部浏览器（CLOSE_AFTER 不再控制收尾）...`
  和 `🎉 任务结束`，通知为「浏览器已全部关闭」。完成后用 `pgrep -af user-data-dir` 应查不到残留。
- **检查**：`py_compile` 通过；两种登记形态（缺/含 user_dir）的完成回调参数断言通过。

---

## v1.1.7 · 2026-12-01（脚本本体：Edge 连签不认账即当日放弃）

> 只改 `microsoft-rewards.user.js`（`@version` 1.1.5 → 1.1.7），py 工具链不动（仍 1.1.6）。
> 走 Gitea raw 发布链路：push 后 raw 生效，下次 py 部署比对到 1.1.7 自动覆盖安装。

- **改了什么**：Edge 浏览连签上报被服务端接受（`code=0`）后，回读服务端 promo 的分钟进度；
  若进度一点没涨（`afterMin <= beforeMin`），判定「活动对该账号/地区不认账」，
  立即置 `giveUp=true` 当日放弃，明日 `state()` 按日期自然重置后自动重试。
- **为什么改**：旧逻辑是「报满 6 次算一轮、不认账重来、最多 3 轮」，等于最多 18 次无效上报才放弃。
  12-01 日志显示上午报满 6 次、下午又报 4 次，服务端进度始终 `0/30`、complete 一直 false —— 全是白报。
  用户要求：只需上报一次确认，被接受但不认账就当场放弃，不再一轮轮重试。
- **判据边界**：只在确实读到服务端 promo（`afterPromo`）时才判定，避免「服务端没返回数据」被误当成不认账；
  complete=true 的完成分支不受影响，仍优先返回完成。
- **影响文件**：`microsoft-rewards.user.js` 一处上报逻辑（约 8269 / 8295 行附近）。
- **怎么验证**：下次部署看脚本更新到 v1.1.7；Edge 连签首次上报后若服务端进度不动，
  日志出现 `🟡 Edge 浏览连签：上报已被接受，但服务端进度未推进（0/30 分钟）—— 判定活动不认账，今日放弃`，
  汇总行从 `⏳` 变为 `⏭️ 今日已跳过`；不再出现「第 1/3 轮重新累计」这类反复重试。
- **回退说明**：本轮一度加过「连续 3 次停滞计数（`STALL_LIMIT`/`stall`）」，因用户改为「一次即放弃」已全部移除，
  state 结构与常量表恢复原状。

## v1.1.6 · 2026-12-01（仅 py：脚本更新改用覆盖安装，绕开静默更新开关）

> 只改 `tools/sc_deploy.py`（5 个 py 版本号对齐到 1.1.6），**脚本本体不动，`@version` 仍为 1.1.5**。
> 不需要重新发布脚本、不需要重建镜像。把新版 `sc_deploy.py` + `zy.py` 同步进容器即可生效。

- **改了什么**：`update_script()` 更新脚本时，首选 `installByCode` 带 uuid 覆盖重装
  （与首次部署同一条已验证可靠的路径），装完读回 `metadata.version` 验证；
  成功即补回 Gitea raw 更新地址并返回，失败才回退到旧的「检查更新 → 静默安装」路径。
- **为什么改**：12-01 日志显示脚本卡在 v1.0.9、源站已是 v1.1.5，3 次更新全部失败——
  旧路径依赖脚本猫「静默更新」开关，而该开关写 `chrome.storage.sync` 在老版 Chromium /
  无头 profile 下失败（`❌ 开启静默更新失败` / `静默更新开关未能确认`），
  `checkScriptUpdate` 只标记有新版却不安装。结果就是桌面每周任务等新开关一直不生效。
- **影响哪些文件**：`tools/sc_deploy.py`（`update_script`）、5 个 py 版本号、CHANGELOG、release-notes。
- **怎么验证**：下次部署日志出现 `· 直接覆盖安装源站代码（installByCode + uuid）…` →
  `· 覆盖安装成功：v1.0.9 → v1.1.5`，脚本版本追上源站；后续脚本日志里桌面专属任务不再「已关闭」。
- **检查**：`py_compile` 全过；4 种边界（覆盖成功 / 覆盖未变回退 / 覆盖装了版本没变回退 /
  两条路都失败）用模拟对象验证通过。

---

## v1.1.5 · 2026-11-30（脚本本体：重新打开「桌面应用每周专属任务」）

> **改了 `microsoft-rewards.user.js` 本体**，`@version` 1.0.9 → 1.1.5。
> 这是自 1.0.9 以来第一次动脚本本体，需走发布链路：push main 后 Gitea raw 生效；
> 下次 py 部署会比对到新版本并自动更新。py 工具链未改，仍是 1.1.4。

- **改了什么**：把「桌面应用每周专属任务」（`Tasks.desktopWeekly`）从默认关闭改回开启。
  - `UserConfig` 里 `Tasks.desktopWeekly.default`：`false` → `true`（新 profile 生效）
  - 新增一次性迁移 `Config.policyApplied.v115`：把 GM 存储里已写死的 `Tasks.desktopWeekly`
    显式写回 `true`（老 profile 生效）。只动这一个开关，不碰 intlDaily / Notice.bro / span，
    带独立标记只跑一次，之后手动关掉不会被反复覆盖。
- **为什么改**：v1.0.7 的一次性策略迁移曾把老 profile 的该开关写死成 false，
  光改 UserConfig 默认值对已有 profile 不生效，必须补一条写回迁移。
- **影响哪些文件**：`microsoft-rewards.user.js`（`@version`、`Tasks.desktopWeekly` 默认值、v115 迁移）。
- **怎么验证**：脚本猫里脚本版本显示 v1.1.5；任务日志里 `doDesktopWeekly` 不再因开关关闭直接跳过，
  出现桌面每周任务执行记录；面板「桌面应用每周专属任务」勾选为开。
- **检查**：`node --check` 通过；版本/默认值/迁移标记三项断言通过。
- 其余开关维持现状：国际版每日活动、浏览器通知仍默认关；搜索间隔仍 180 秒。

---

## v1.1.4 · 2026-11-30（仅 sc_deploy.py：修正扩展开关自动化字段名）

> 只改 `tools/sc_deploy.py`（5 个 py 版本号对齐到 1.1.4），**脚本本体不动，`@version` 仍为 1.0.9**，
> 不需要重新发布脚本、不需要重建镜像。把新版 `sc_deploy.py` 同步进容器即可生效。

- **改了什么**：`_ALLOW_JS` 里自动开启扩展详情页开关的逻辑。
  - 站点访问（Site access → On all sites）：改用 Chromium 官方字段 `hostAccess: 'ON_ALL_SITES'`
    （枚举字符串，非 bool），当前值读 `permissions.runtimeHostPermissions.hostAccess`。
    v1.1.3 误用了不存在的 `allUrlsAccess:true`，整次 `updateExtensionConfiguration` 抛错。
  - 四项开关改为逐项独立调用 `setCfg(mid, patch, label)`：老版 Chromium 遇到单个不支持字段
    只让该项失败，不再连带 incognito / file URLs / Collect errors 一起失败。
- **为什么改**：v1.1.3 虽加了自动化，但字段名错误导致整次调用抛错，Site access / Incognito /
  file URLs / Collect errors 一直需要人工在 `chrome://extensions` 详情页手动打开。
  字段定义取自 Chromium `tools/typescript/definitions/developer_private.d.ts`：
  `ExtensionConfigurationUpdate` 合法字段为 `fileAccess` / `incognitoAccess` / `userScriptsAccess` /
  `errorCollection` / `hostAccess`（`HostAccess` 枚举 `ON_CLICK` / `ON_SPECIFIC_SITES` / `ON_ALL_SITES`）。
- **影响哪些文件**：`tools/sc_deploy.py`（`_ALLOW_JS` 常量 + 5 个 py 版本号）、CHANGELOG、release-notes。
- **怎么验证**：部署日志出现 `· 扩展开关 ScriptCat: 已开 site,incognito,fileUrls,errors`（老版不支持项
  会单独显示 `不支持/失败 <项>(<原因>)`，不再拖垮其它项）；截图里四项开关无需手动点即为开启态。
- **检查**：`py_compile` 全过；`_ALLOW_JS` 常量字符串断言（hostAccess 枚举写入 / runtimeHostPermissions
  读取 / 逐项 setCfg / 旧字段名已移除 / 三项 flag 保留）全过。

---

## v1.1.3 · 2026-11-30（仅 sc_deploy.py：修复授权返回为空 + 扩展开关自动化）

> 只改 `tools/sc_deploy.py`（5 个 py 版本号对齐到 1.1.3），**脚本本体不动，`@version` 仍为 1.0.9**，
> 不需要重新发布脚本、不需要重建镜像。把新版 `sc_deploy.py` 同步进容器即可生效。

- **改了什么**：三处。
  ① `_CdpSession.evaluate()` 的 `exceptionDetails` 检查层级错了——CDP 返回里它与 `result`
  平级，旧代码去 `inner` 里找，任何 JS 异常都被吞成 `value=None`，表现成「授权返回为空」。
  现改为读外层 `exceptionDetails` 并明确抛出，日志能看到真实异常。
  ② `_GRANT_COOKIE_JS` 的两处 `chrome.runtime.sendMessage`（清标记 / 触发运行）加 2.5 秒
  超时兜底：SW 冻结时不回调，旧版整个 async 卡死、CDP 拿不到值；现在到点即返回，
  授权写入本身走 `storage.local` 不依赖 SW，不受影响。
  ③ `grant_cookie()`：SW 兜底通道复用扩展页面通道拿到的 uuid，不再在 SW 里跑
  `getAllScripts`（SW 冻结报 `message port closed before a response`）；`chrome.storage.session`
  写失败不再判整体失败（local 已落盘即可）。
  ④ `_ALLOW_JS` 增加 Site access=On all sites / Incognito / 文件 URL / 收集错误
  的自动开启（字段不存在或旧版不支持就跳过），日志打 `· 扩展开关 ...`，
  这些以前靠用户在 chrome://extensions 详情页手点。
- **为什么改**：11-30 15:27 日志——v1.1.2 重试已生效、部署走到第⑤步，但
  `[扩展页面] 授权返回为空` + `[service worker] 读不到脚本列表: message port closed`，
  两个通道都没写成授权，脚本 15:28 仍报 `Cookie 读取被拒绝`。根因是上面 ①② ③。
  用户同时指出截图里那些扩展开关一直是手动开的，应由脚本处理，故加 ④。
- **影响文件**：`tools/sc_deploy.py`（四处逻辑 + 版本号），其余 4 个 py（仅版本号），本节。
- **怎么验证**：下次部署应看到 `· 扩展开关 ScriptCat: 已开 ...`，授权阶段
  `· [扩展页面] 新授权 7 / 生效 7 个`（若 SW 真需要兜底则是 `[service worker] ... 生效 N 个`，
  且不再出现 `message port closed`）；脚本唤醒后不再报 `Cookie 读取被拒绝`。
  4 种边界（7 授权 / 0+SW / session 失败 / local 失败）已用模拟对象测过，py_compile 全过。

## v1.1.2 · 2026-11-30（仅 zy.py：部署 Broken pipe 重试 + 登录后重启补授权）

> 只改 `tools/zy.py`（5 个 py 版本号对齐到 1.1.2），**脚本本体不动，`@version` 仍为 1.0.9**，
> 不需要重新发布脚本、不需要重建镜像。把新版 `zy.py` 同步进容器即可生效。

- **改了什么**：两处。
  ① `_ensure_script_deploy()` 对 `sd.ensure_browser()` 增加最多 3 次重试，仅对
  `Broken pipe` / `Connection reset` / `WebSocket` 这类瞬时 CDP 断连重试，每次间隔 2 秒。
  ② 手动登录成功后的「关 GUI → 重启无头浏览器」路径中，补调一次 `_ensure_script_deploy()`，
  让新的浏览器进程重新写 Cookie 授权（旧进程部署失败时尤其关键）。
- **为什么改**：11-30 15:19 线上日志——v1.1.1 已同步，但部署在第 ③ 步拿扩展页面会话时
  `Broken pipe`，**没走到第 ⑤ 步 `grant_cookie()`**，日志里没有任何 `[扩展页面]` 授权通道信息，
  v1.1.1 的修复没有机会生效。随后登录检查返回默认 `检查失败`（8 秒内无 `_RwBf` cookie、
  页面也无登录证据），系统按设计拉起 noVNC 等手动登录。而登录成功后重启浏览器这条路径
  原本不重新部署，新的 SW 上下文里授权仍是 0。
- **影响文件**：`tools/zy.py`（两处逻辑 + 版本号），其余 4 个 py（仅版本号），本节。
- **怎么验证**：下次部署若遇 CDP 抖动，应先看到 `⚠️ ... 部署 CDP 连接断开，重试 1/2`，
  再看到 `✅ 新授权: ...` / `· [扩展页面] ... 生效 N 个`；手动登录成功后，
  关 GUI 转无头的日志后应紧跟 `🧩 检查账号 ... 的脚本猫扩展/脚本` 与授权行；
  脚本下次唤醒不再报 `Cookie 读取被拒绝或超时`。
- **本次运行**：当前已停在等手动登录，改完不会自动作用于这一轮；登录后若脚本仍报 Cookie
  被拒，重跑一次任务让两处新逻辑生效即可。

## v1.1.1 · 2026-11-30（仅 sc_deploy.py：Cookie 授权假成功修复）

> 只改 `tools/sc_deploy.py`（5 个 py 版本号对齐到 1.1.1），**脚本本体不动，`@version` 仍为 1.0.9**，
> 不需要重新发布脚本、不需要重建镜像。把新版 `sc_deploy.py` 同步进容器即可生效。

- **改了什么**：`grant_cookie()` 两处修复。
  ① 旧版返回条件 `not errors and not deny` 漏判 `allow_n` —— 7 个域名一条都没写进去也报
  `✅ Cookie 永久授权`。现在必须至少一个 `allow=true` 的域名才算成功，否则判失败。
  ② 授权写入增加 service worker 通道兜底：扩展页面上下文写不进授权时，用 SW 的 CDP 会话重试。
- **为什么改**：11-30 15:00 线上日志证实——14:30 部署时报了 `✅ Cookie 永久授权` 但
  `authorized 域名 0 个`，脚本 15:00 唤醒就报 `🟡 Cookie 读取被拒绝或超时`。
  查脚本猫 1.5.2 源码：`GM_cookie` 有权限门禁，`@connect` 内的域名用
  `permissionVerify.queryPermission(cookie, host)` 查，查不到 `allow` 记录**直接抛错、不弹框**，
  无头环境根本没机会点授权框。根因是部署写授权没生效却报了成功。
- **影响文件**：`tools/sc_deploy.py`（授权逻辑 + 版本号），其余 4 个 py（仅版本号），本节。
- **怎么验证**：下次部署日志应为
  `✅ 新授权: bing.com, ...` + `· [扩展页面] 新授权 7 / 已有 0 / 生效 7 个`；
  若扩展页面通道 0 授权，应看到 `· [service worker] ... 生效 N 个` 的兜底成功；
  脚本 15:00 唤醒后不再报 `Cookie 读取被拒绝或超时`，而是 `🔑 Cookie 权限正常，已登录：`。
  四种边界（0 授权 / 有授权 / deny / errors）已用模拟对象测过，全部符合预期。

## v1.1.0 · 2026-11-30（仅 zy.py：未装脚本时主动补装，修复空跑一整天）

> 只改 `tools/zy.py`（5 个 py 版本号对齐到 1.1.0），**脚本本体不动，`@version` 仍为 1.0.9**，
> 不需要重新发布脚本、不需要重建镜像。把新版 `zy.py` 同步进容器即可生效。

- **改了什么**：`_ensure_script_latest()` 在读到「已装脚本: （无）」时，不再只打一行 warning 就放行，
  而是调用 `_ensure_script_deploy()` 从 Gitea raw 主动补装一次，装完重新读版本再继续比对。
  区分两种失败：「已装脚本」（扩展页面正常、只是没装目标脚本）→ 补装；
  「拿不到扩展页面 / 读不到脚本列表」属于 CDP 时序问题 → 不补装，交给外层 3 次重试。
- **为什么改**：线上日志（11-30 14:17 那轮）显示脚本猫扩展 v1.5.2 就绪、但 `getAllScripts` 返回空，
  校准连续三次「已装脚本: （无）」后直接放行，浏览器无头空跑 8 小时 42 分、零产出。
  根因：首次无头部署 `installByCode` 传 600KB 脚本撞上 `[Errno 32] Broken pipe` 没装上，
  而校准阶段只读不装、也没有重试安装的环节。补装放在登录完成后的稳定无头环境，成功率更高。
- **影响文件**：`tools/zy.py`（逻辑 + 版本号）、其余 4 个 py（仅版本号）、CHANGELOG 本节。
- **怎么验证**：下次跑任务，日志里应看到
  `📦 账号 xxx 未装签到脚本（已装脚本: （无）），从源站补装…` →
  `✅ 账号 xxx 补装后已识别脚本 v1.0.9` → `🔎 账号 xxx 脚本已是最新 v1.0.9`；
  不再出现「校准结束，放行任务」但脚本列表为空就开跑的情况。
  四种边界（补装成功 / 补装失败 / CDP 故障 / 已装同版）已用模拟对象测过，全部符合预期。

## v1.0.9 · 2026-11-25（仅脚本：搜索与阅读/卡片拆成两套节拍）

- **改了什么**（`microsoft-rewards.user.js`，5 个 py 仅版本号对齐）：
  - 新增配置 `Config.readSpan`：**阅读/卡片间隔**，默认 90、最低 60、可调大。
  - `SEARCH_PACER` 新增 `READ_MIN_MS`（60s）、`readSpanMs()`、`readGap()`。
  - 侧任务（阅读 `doRead`、活动卡片 `doPromos`、每日活动 `doDailySet`、二次扫描、
    国际版卡片 `IntlDaily.run` / `doIntlDaily`）的 `startGap()` / `nextGap()` 全部换成 `readGap()`；
    搜索 `doSearch` 仍走 `startGap()`（180 秒）。
  - 诊断面板「阅读/卡片节拍」一行改为显示独立基准与配置项名。
- **为什么**：v1.0.8 把搜索抬到 3 分钟后，阅读和卡片因为共用同一个 `SEARCH_PACER`
  也被拖成 3 分钟一张 —— 单轮 8 分钟阅读预算只够读 2~3 篇，读满 10 篇要拖好几轮。
  搜索放慢是为了防风控，阅读/卡片本来就是低频操作，不需要跟着慢。
- **影响**：搜索仍 165~195 秒；阅读/卡片回到 75~105 秒，单轮能读完的量恢复。
  两套节拍独立取配置，互不影响。
- **影响文件**：`microsoft-rewards.user.js`、5 个 py（仅版本号）、`tools/CHANGELOG.md`、
  `tools/release-notes/v1.0.9.md`。
- **怎么验证**：
  1. `node --check` 通过；`grep startGap()` 只剩 `doSearch` 一处调用。
  2. 单测：默认 180/90；`span=60` 夹到 180、`span=300` 保持；`readSpan=30` 夹到 60、
     `readSpan=240` 保持且不影响搜索；90 秒抖动实测 75~105；`fits` 余量判定正确。
  3. 诊断面板：搜索间隔 ≈180 秒，阅读/卡片节拍 ≈90 秒。
- **生效步骤**：`git push origin main`；各账号下次 `zy.py` 启动校准拉到 1.0.9。

## v1.0.8 · 2026-11-25（仅脚本：搜索间隔下限 90 秒 → 3 分钟）

- **改了什么**（`microsoft-rewards.user.js`，5 个 py 仅版本号对齐）：
  - `Config.span` 默认 `90 → 180`、`min 90 → 180`（面板里也设不了更小）。
  - `SEARCH_PACER.SPAN_MIN_MS 90s → 180s`；实际节拍 = 基准 ±15 秒 → **165~195 秒**。
  - 新增一次性迁移 `Config.policyApplied.v108`：把已跑过 1.0.7（span 已被抬到 90）的 profile
    再抬到 180。**只动 span**，不碰 `desktopWeekly` / `intlDaily` / `Notice.bro` ——
    避免把用户后来手动打开的通知又关掉。
- **为什么**：90 秒仍然偏快，要求最低 3 分钟，进一步降低搜索风控概率。
- **影响（重要）**：
  - `doSearch` 自带 20 分钟预算，节拍 180+15+5 秒后单轮只能搜 **约 6 次**（原来约 12 次）。
    PC 配额满分需要多次搜索，靠一天多轮累积，不会一轮打完。
  - 阅读、活动卡片、二次扫描都复用 `SEARCH_PACER` 的同一套节拍，**一起变慢**，
    单轮内可能做不完，会留给下一轮（设计上本来就允许跨轮）。
  - 若感觉整体太慢，只想让搜索慢、阅读保持原速，需要把节拍拆成两套（当前是共用）。
- **影响文件**：`microsoft-rewards.user.js`、5 个 py（仅版本号）、`tools/CHANGELOG.md`、
  `tools/release-notes/v1.0.8.md`。
- **怎么验证**：
  1. `node --check microsoft-rewards.user.js` 通过。
  2. 诊断面板显示「间隔来源：Config.span（基准最低 180 秒…）」。
  3. 日志里卡片/搜索间隔约 165~195 秒。
  4. 模拟迁移：span=90 + v107 标记 → 变 180；手动打开的 `Notice.bro` 保持 true；
     二次运行不覆盖；运行时 120 被夹到 180、300 保持。
- **生效步骤**：`git push origin main`；各账号下次 `zy.py` 启动校准拉到 1.0.8，
  首次加载执行 v108 迁移。

## v1.0.7 · 2026-11-25（仅脚本：关闭三项任务 + 搜索间隔调大）

- **改了什么**（`microsoft-rewards.user.js`，其余 5 个 py 仅版本号对齐，无行为变化）：
  - `Tasks.desktopWeekly`（桌面应用每周专属任务）默认值 `true → false`。
  - `Tasks.intlDaily`（国际版每日活动）默认值 `true → false`。
  - `Notice.bro`（浏览器通知（当前脚本））默认值 `true → false` —— 只跳过 `GM_notification`，
    企业微信 / 钉钉 / 飞书 / PushMe / Bark 等 webhook 推送**照常**。
  - 搜索间隔：`Config.span` 默认 `60 → 90` 秒、下限 `60 → 90`；`SEARCH_PACER.SPAN_MIN_MS 60s → 90s`。
    实际节拍为基准 ±15 秒（75~105 秒）。阅读卡片、国际版卡片复用同一套节拍，一起变慢。
- **为什么**：这三项对当前账号没有收益/不需要（桌面专属要切应用 UA、国际版只有额外 25 分、
  容器里没人看浏览器通知）；搜索间隔从 60 秒抬到 90 秒是为了进一步降低风控概率。
- **关键细节**：只改 `UserConfig` 的 `default` 对老 profile 无效 —— 脚本猫首次加载时已把默认值写进
  GM 存储，之后一直读存储里的 `true`。所以在脚本启动处加了一次性迁移（`Config.policyApplied.v107` 标记）：
  首次运行把 `Tasks.desktopWeekly` / `Tasks.intlDaily` / `Notice.bro` 写成 `false`，并把
  `Config.span < 90` 的抬到 90。只跑一次，之后你在面板手动改回来不会被覆盖。
- **影响文件**：`microsoft-rewards.user.js`（+ 5 个 py 的 `__version__`）、`tools/CHANGELOG.md`、
  `tools/release-notes/v1.0.7.md`。
- **怎么验证**：
  1. `node --check microsoft-rewards.user.js` 通过。
  2. 跑起来后日志里不再有「🖥️ 桌面应用每周专属任务」「🌍 国际版每日活动」的执行行，
     完成汇报里这两项显示 `⏭️ 已关闭`。
  3. 搜索节拍日志 / 诊断面板应显示基准 90 秒（75~105 秒浮动）。
  4. 不给浏览器弹通知，但 webhook 渠道仍收到推送。
- **生效步骤**：`git push origin main`（raw 即发布）；各账号下次 `zy.py` 启动校准拉到 1.0.7，
  首次加载时执行迁移把旧配置改成新值。

## v1.0.6 · 2026-11-25（脚本 + sc_deploy + zy.py：安装/更新源改为 Gitea raw）

> 版本号全项目 `1.0.6`：脚本 `@version` + 5 个 py `__version__`。**撤回 v1.0.4 / v1.0.5 的「本地文件直推」方案**，
> 那两版只存在于本地提交，从未发版、未部署，现整体回退。

- **改了什么**：
  - **脚本头部** `microsoft-rewards.user.js`：新增 `@installURL` / `@downloadURL` / `@updateURL`，
    三条全部指向 `https://gitea.zh-cc.top/lilonglong/microsoft_rewards/raw/branch/main/microsoft-rewards.user.js`。
    脚本猫安装或检查更新时以它为准，与商店无关。
  - **`tools/sc_deploy.py`**：
    - 新增 `SCRIPT_SOURCE_URL`（环境变量 `SC_SCRIPT_SOURCE` 可覆盖）。
    - `fetch_store_script()` 改为直接 GET 该 raw 地址，返回 `(code, 版本, 元信息)`；版本用头部 `@version` 自己解析，
      不再相信商店 API 的 version 字段。内容校验从「以 // 开头」收紧到「含 `==UserScript==`」，
      防止反代/登录页被当成脚本灌进浏览器。
    - `store_script_url()` 一律返回 `SCRIPT_SOURCE_URL`（函数名保留，老调用点不动），因此 `--install` 装的和
      `--update` 设的 `checkUpdateUrl` 都是 raw。
  - **`tools/zy.py`**：
    - `_store_script_version()` → `_source_script_version()`，缓存变量 `_STORE_VER/_STORE_LOCK` → `_SRC_VER/_SRC_LOCK`。
      校准逻辑不变：已装 < 源站 → 触发 `checkScriptUpdate`；已装 == 源站 → 跳过；已装 > 源站（本地开发版）→ 不降级。
    - 面向人的文案统一从「商店」改为「源站 / Gitea raw」，免得下次看日志以为还在等商店同步。
  - `tools/README.md` 的「发布链路」「发版方式」两节重写为 raw 链路；新增 `tools/release-notes/v1.0.6.md`。
- **为什么改**：脚本猫商店的 webhook 本质是「仓库 push 触发器」，不接受请求体里直接携带代码（21 种组合试过全部
  `data:null`），线上长期停在旧版；v1.0.5 的本地直推虽然能绕过商店，但要 `zy.py + sc_deploy.py + js` 三份文件同时
  部署，还得处理 `installByCode` 换 uuid 之后的 Cookie 授权重写，链路重、失败点多。改源码最直接：
  **raw 就是唯一真源，push 即发布**。
- **影响文件**：`microsoft-rewards.user.js`、`tools/sc_deploy.py`、`tools/zy.py`、`tools/sc_diag.py`、
  `tools/sc_pub.py`、`tools/sc_sync.py`（后三者仅版本号）、`tools/README.md`、本 CHANGELOG、`tools/release-notes/v1.0.6.md`。
- **怎么验证**：
  1. 匿名拉 raw：`curl -sI https://gitea.zh-cc.top/lilonglong/microsoft_rewards/raw/branch/main/microsoft-rewards.user.js`
     应 `200`（脚本猫的更新检查没有登录态，必须匿名可读）。
  2. `python3 -c "import sys;sys.path.insert(0,'tools');import sc_deploy as sd;print(sd.fetch_store_script()[1])"`
     应打印 raw 当前的 `@version`。
  3. `py_compile` 全过；`python3 zy.py --version` 输出 1.0.6。
- **生效步骤**：① `git push origin main`（这一步就是发布，raw 立刻变新）；② 已装账号下次跑 `zy.py` 时启动校准会
  发现「已装 v旧 < 源站 v1.0.6」并自动更新，想立刻生效就 `python3 zy.py --update-script`。
- **注意**：以后改脚本**必须 bump `@version`**，否则脚本猫认为没新版，zy.py 也会判定「已是最新」。

## v1.0.3 · 2026-11-24（脚本 + zy.py：cron 20→30 分钟，维持产能的完整联动改动）

> ⚠️ 代码已改完并提交推送，但**未发商店、未部署容器**。脚本本体 `@version 1.0.3`（11416 行，md5 `2d967463`），zy.py 5263 行，md5 `47de26ec`。
>
> **版本号已全项目对齐**：脚本 `@version` 与 5 个 py 脚本的 `__version__ = "1.0.3"`、本节版本号三者一致。zy.py 启动日志首行打印版本、`--version/-V` 可查；sc_deploy/sc_diag/sc_sync/sc_pub 均支持 `--version/-V`。`tools/README.md` 的「版本约定」同步更新。

- **改了什么**（这是联动改动，漏改任何一处都会出 bug 或掉产能）：
  - **脚本本体** `microsoft-rewards.user.js`：
    - `@crontab */20 → */30`（真实唤醒节拍）；`CRON_WAKE_MS`/`CRON_PERIOD` 20→30min（下次唤醒时刻、诊断）。
    - `ROUND_BUDGET_MS` 20→30min（单轮预算），**单轮硬上限 `ROUND_HARD_LIMIT` 自动 40→50min**（预算 30 + 收尾 20）。预算=周期，每分钟都在跑，维持原有产能（28 轮 × 30min ≈ 840min，与改前 42 轮 × 20min 持平）。
    - `RESUME_GAP` 30→45min（=1.5×周期）：周期变 30min 后，阈值若还 30min 会因定时器轻微延迟误判"脚本停用"，每轮清运行痕迹。
    - `WAKE_GRID_MIN` 20→30：否则 30min cron 的 `:30` 唤醒落在 `%20` 网格外，被 `wakeIsOffGrid()` 误判"非定时唤醒"→ 每 `:30` 那轮清锁重置。**这是最容易漏的坑。**
    - `CRON_JITTER` 5min、心跳类（20s/5min/15min）不动。
    - 诊断面板两处写死的"20 分钟"改为引用 `ROUND_BUDGET_MS` 动态显示；全部相关注释同步为 30 分钟。
  - **zy.py** `tools/zy.py`：
    - `SCRIPT_ROUND_MIN_SECONDS` 2400→3000（=脚本硬上限 50min，与 JS 对齐）。
    - `NO_RUN_GRACE_MIN`/`STALL_ALERT_MIN` 40→50：这俩是"零脚印/停摆"告警阈值，按 20 分钟节拍定；改 30 分钟后正常轮间静默 25→35min，40 只剩 5min 余量，会误告警甚至误触发 reload 掐断正在跑的轮次（反而掉产能），故抬到 50（留 15min 余量）。
    - 所有"每 20 分钟唤醒"注释同步为 30 分钟。
- **为什么改**（用户诉求）：把 cron 从 20 分钟调到 30 分钟、RESUME_GAP 调 45 分钟；为避免只改这两处引发连锁 bug 与产能下降，按"维持产能"完整方案把所有联动常量一起改。
- **影响文件**：`microsoft-rewards.user.js`、`tools/zy.py`、本 CHANGELOG。
- **怎么验证**：`node --check` JS 语法通过；`py_compile` 通过；联动一致性脚本全过（cron=*/30、5 个 JS 常量值、WAKE_GRID=30、硬上限=50min、RESUME_GAP=1.5×周期、预算=周期、zy.py 三阈值=3000/50/50、SCRIPT_ROUND_MIN==JS 硬上限）。
- **生效步骤**：① 脚本 bump `@version`→1.0.3 并发商店；② zy.py 上传覆盖容器 `/app` 并重启任务。两者独立，都要做。

## v1.0.2 · 2026-11-24（仅 zy.py：开机错峰加「14 点前」门控 + 散布压到 3 小时）

- **改了什么**（`tools/zy.py`，5250 行，md5 `22bff36d`）：
  - 新增 `ACCOUNT_STAGGER_BEFORE_HHMM`（默认 `14:00`）：账号独立启动只在**面板拉起本脚本的时刻早于 14:00** 时启用；14:00 及之后拉起 → 五个账号一起启动。判断基准是「拉起时刻」`now`，不是摇出的开机时刻。
  - `ACCOUNT_STAGGER_SPREAD_MIN` 默认值 `0 → 180`：5 个账号的开机时刻**一把摇好、全压在「起点 ~ 起点+3 小时」内**再各自到点启动（不是每个账号隔 3 小时串行）。设 0 可回到铺满整个窗口。
  - 两种模式的日志都写明原因（「拉起 09:xx 早于 14:00 → 账号独立启动」/「拉起 15:xx 晚于 14:00 → 一起启动」）。
- **为什么改**（线上诉求）：晚起（≥14:00）时可用时间已经不多，再让账号错峰会压缩每个账号的运行时长，不如五个一起抢时间；早起时仍要错峰，但要把开机时刻集中在开局 3 小时内，别铺满到晚上。任务顺序的随机在脚本层（🎲），与本改动无关，照常生效。
- **影响文件**：仅 `tools/zy.py`（无脚本本体改动，不需要发商店）。
- **怎么验证**：`py_compile` 通过；单测覆盖默认值（14:00/180min）、门控边界（09:00/13:59 → 独立；14:00/14:01/20:00 → 一起）、留空=全天独立。`wait_for_run_window` 两分支日志按上面话术打印。
- **部署**：环境变量默认值已写进代码，面板任务不配也生效；要改阈值/散布窗口在面板任务的环境变量里设 `ACCOUNT_STAGGER_BEFORE_HHMM` / `ACCOUNT_STAGGER_SPREAD_MIN`。

## v1.0.1 · 2026-11-24（仅 zy.py：账号独立启动，各账号各自随机开机）

这一节只动 `zy.py`（5224 行，MD5 `6ab43e73`），脚本本体仍是 1.0.1（11414 行）。

### 线上现象 / 诉求

原来 5 个账号**共用一个开机时刻**：面板 9:00 拉起 zy.py → zy.py 在整个 RUN_WINDOW 里摇一个
全局 `startAt` → 到点 `prelaunch_accounts` 把 5 个浏览器几秒内一起拉起、端口表一次性批量发布。
日志里就是 09:02:58→09:03:58 五个浏览器接连起来。用户要的是**账号完全独立**：9:00 唤醒整个
任务后，按账号各摇一个启动时刻，到点才单独启动那个账号的浏览器，真正错峰。

### 改了什么

- 新增开关 `ACCOUNT_STAGGER_START`（默认 1=开；0=回退旧的同时启动）和
  `ACCOUNT_STAGGER_SPREAD_MIN`（散布上限分钟，默认 0=用整个窗口；设 120 则都压在开局后 2 小时内）。
- `_pick_start_at(lo, hi, account)`：按账号名分别摇号落盘到 `zy-run-start.json` 的
  `rec["accounts"][账号]`，同账号同一天重启沿用、不重摇；旧的全局 `startAt` 格式保留兼容。
- `wait_for_run_window` 账号独立模式下不再摇全局时刻，改为把已扣掉最短运行时长、
  不会越过收工的区间 `[lo, hi]` 回传给主流程。
- `main()` 给每个账号摇号、打印「🗓️ 账号独立启动时刻表」，逐账号循环里各账号
  `_wait_until_dt()` 等到自己的点才启动浏览器；跳过全局并发预启动与批量端口表。
- 每账号启动后、登录检查前，单独 `_prepublish_port_map([acc], quiet=True)` 发布它的
  「端口+MUID」，抢在脚本猫第一次 cron 敲门之前，避免回退 9222 串号。
- 新增 `_wait_until_dt()`：分段睡、支持面板 SIGTERM 中断、等待期间打心跳。

### 为什么这么改

开机时刻是 zy.py 控制的（面板只管 9:00 拉起一次进程），所以"账号独立启动"必须在 zy.py 做。
复用已有的落盘防重摇、最短运行时长、收工硬线，只是把「一个全局时刻」拆成「每账号一个」，
并把依赖"同时上线"的并发预启动/批量端口表改成按账号各自处理。停摆告警、停滞判定、完成即关
等运行时逻辑完全不变。

### 怎么验证改对了

- `python3 -m py_compile tools/zy.py` 通过。
- 单测 6 项全过：同账号同天沿用（重启不重摇）、5 账号时刻大多不同、都在 `[lo,hi]` 内、
  spread 上限生效、全局/账号两种落盘格式共存、跨天重新摇。
- `wait_for_run_window` 正常窗口内返回 `bounds=(lo,hi)`，且 `hi` 已扣掉最短运行时长（实测 20:00）。
- 下次看日志：面板 9:00 拉起后应出现「🗓️ 账号独立启动时刻表」5 行，各账号时刻不同；
  之后每隔一段时间出现「⏰ 账号 xxx 到达独立开机时刻 HH:MM，开始启动浏览器」，
  不再是一次性 5 个浏览器接连起来。单实例保护仍在，面板重复拉起第二个进程会自行退出。

### 已知限制

- GUI 模式（HEADLESS_MODE=gui）下各账号窗口会分散出现（各自到点才弹），不再同时显示；
  账号独立启动主要面向当前的无头/auto 模式。
- 关掉 `ACCOUNT_STAGGER_START=0` 即恢复旧的"全账号同时启动"，行为与改前一致。

---

## v1.0.1 · 2026-11-24（仅 zy.py：修「只差 Edge 确认」被误判停滞关浏览器）

这一节只动 `zy.py`（5120 行，MD5 `26035385`），脚本本体仍是 1.0.1（11414 行）。

### 线上现象

11-24 日志里 joe、marvin-1 全跑到 `达标 5/6`——阅读 30/30、PC 60/60、活动卡/每日/国际版/桌面/签到/领分全 ✅，
唯独 `🌐 Edge 浏览连签 · ⏳ 0/30 分钟`（服务端还没确认，脚本在按 `MAX_EXTRA_ROUNDS=3` 反复重累计）。
这种读数连续几轮都不会变。zy.py 10:41:56 打出
`⏳ 账号 joe 连续 2 轮进度没变化…再连续 1 轮仍无进展就判定停滞`——
按 `SC_STUCK_READS=3` 再一轮就关浏览器，等于把还在重试、马上能达标的账号掐断。

### 改了什么

进度停滞判定新增「等待型缺口」识别：

- `_waiting_only_gap()`（zy.py 进度读数区）：把本轮汇总按 `↵` 切成一项一项，
  若所有 `⏳` 项都落在等待型白名单（`Edge` / `月度计划` 按天解锁），而没有任何
  实质任务（`阅读` / `搜索` / `活动卡片` / `每日活动` / `桌面` / `签到` / `领取积分`）还是 `⏳`，
  就判定为「等时间/等服务端」，不是卡住。
- `_parse_round_progress()` 的返回值多带一个 `waiting` 标记。
- `_note_progress()`：当 `waiting=True` 时把停滞计数 `same` 清零——既不提示也不判停滞、不关浏览器。
  有任一实质任务还是 `⏳` 时逻辑**完全不变**，照旧累计、照旧止损。

### 为什么这么改

真停滞的定义是「脚本本该能推进却推不动」。Edge 服务端确认和月度按天解锁都是脚本推不动的，
读数不变属正常；把它们误算进来会把快达标的账号提前关掉。只放行这两类、实质任务照旧严格判定，
既止损又不误伤。

### 怎么验证改对了

- `python3 -m py_compile tools/zy.py` 通过。
- 用日志里 joe / marvin-1 的真实汇总行单测：`waiting=True`，连喂 4 轮 `same` 恒为 0 → 不触发停滞。
- 真卡住场景（阅读/搜索 `⏳`）、只有阅读卡（Edge 已完）：`waiting=False`，第 3 轮照旧触发止损。
- 下次看日志：joe / marvin-1 这类 `达标 5/6 · Edge ⏳` 的账号**不该再出现**「连续 N 轮进度没变化」提示；
  真卡死的账号该提示仍会出现。

---

## v1.0.1 · 2026-11-24（仅 zy.py：时段默认对齐脚本、收工时间说话、完成即关）

这一节只动 `zy.py`（5091 行，MD5 `588a7a95`），脚本本体仍是 1.0.1（11358 行 / `86ecf515`）。

### 改了什么

**① `RUN_WINDOW` 默认 09:00-15:00 → 09:00-23:00**

和脚本的 `Config.winTime`（默认 09:00~23:00）对齐。原来两边不一致：脚本能跑到 23:00，
`zy.py` 却认为 15:00 之后就算「不在时段」，只能靠 `RUN_LATE_EXTEND` 顺延，日志一行
`已过运行时段 09:00-15:00，收工时刻 18:00` 就是这么来的。

**② 收工时间说话：`RUN_DEADLINE` 默认留空 = 取时段末点**

`RUN_DEADLINE` 从写死 `18:00` 改成默认留空；留空时取 `RUN_WINDOW` 最后一段的末点
（09:00-23:00 → **23:00**），日志会打 `⏰ 未配 RUN_DEADLINE → 收工时刻取运行时段末点 23:00`。
想更早收工再显式配（如 `RUN_DEADLINE=21:30`）。

**③ `BING_RUN_SECONDS` 靠边：默认 0，不再参与计时**

运行时长一律由 `收工时间 - 现在` 算出来，日志是
`⏰ 运行时长由收工时间 23:00 决定：13小时55分`（不再带「原 BING_RUN_SECONDS=36000」这种
永远不生效的尾巴）。它只剩一个用途：`RUN_WINDOW` 留空 + 没配 `RUN_DEADLINE` 时的兜底，
此时 0 = 常驻，等全部账号报完成才结束。启动日志也会打出实际取值和来源（面板/默认）。

**④ 完成即关，加了总开关**

以前「账号完成 → 关它自己的浏览器」只在两处触发（QLREPORT-END 达标 / 「今日所选任务已全部
完成…休眠」）。现在把触发点和行为都写明，并加 `SC_CLOSE_ON_DONE`（默认 1）：

- 日志从「✅ 账号 X 任务全部完成，关闭浏览器」改成带原因的
  `✅ 账号 X 任务全部完成（达标） → 关闭它的浏览器` / `✅ 账号 X 今日无待办（休眠） → 关闭它的浏览器`；
- 全部账号关完会打 `🎉 全部账号任务已完成，提前结束` 并立刻收尾，不等收工时刻；
- `SC_CLOSE_ON_DONE=0` → 单账号完成时不立刻关（留到全部完成后的收尾），排查用。

### 怎么验证改对了

启动头四行应该是：

```
  BING_RUN_SECONDS = 0（默认）：由收工时间决定实际时长
  RUN_WINDOW = 09:00-23:00  RUN_DEADLINE = 取时段末点  RUN_MIN_SECONDS = 3小时0分
⏰ 未配 RUN_DEADLINE → 收工时刻取运行时段末点 23:00，运行时长由它决定
⏰ 运行时长由收工时间 23:00 决定：13小时55分
```

跑起来以后，某个账号先完成时应该看到（不用等收工）：

```
✅ 账号 long 任务全部完成（达标） → 关闭它的浏览器（先等 20 秒让脚本收尾）
```

五个都完成时：`🎉 全部账号任务已完成，提前结束` + `🚪 任务结束，正在关闭全部浏览器...`。

### 追加：零输出止损 `SC_IDLE_CLOSE_MIN`（默认关闭）

**为什么加**：能被「完成即关」带走的只有会报完成的账号。报不出来的（桌面任务缺 Chrome、
国际版活动没下发 hash、Cookie 掉登录……）没有任何信号，浏览器就一直挂到收工 ——
收工时间现在是 23:00，等于一天有十几个小时的常驻 Chromium，5 个账号就是 5 个。
`STALL_ALERT_MIN`（40 分钟）那条只会「试着救」（reload 扩展），救不活就天天告警、浏览器照挂。

**怎么算的**：巡检（每 2 分钟一次）里新增第 ③ 项检查 ——
连续 `SC_IDLE_CLOSE_MIN` 分钟一条脚本日志都没有，就关掉这个账号的浏览器。
基准点取「最近一条日志」，从没出过声的账号取「浏览器启动时刻」。
默认 **0 = 不启用**，行为与以前完全一致。

```
SC_IDLE_CLOSE_MIN = 120     # 想省资源就配这个；要明显大于 STALL_ALERT_MIN(40)
```

配得太小会踩坑（自动修复还没试完浏览器就被关），所以启动时会自检并在日志里提醒：

```
  SC_IDLE_CLOSE_MIN = 120 分钟（连续这么久零脚本日志就关掉该账号浏览器）
⚠️ SC_IDLE_CLOSE_MIN(30) ≤ STALL_ALERT_MIN(40)：自动修复还没试完就会把浏览器关掉，建议设成 80 以上
```

**止损时会发生什么**：

- 该账号按「未完成」收尾，**其余账号照跑**（不触发提前结束，除非所有账号都已收尾）；
- 关掉的浏览器不受 `SC_CLOSE_ON_DONE=0` 影响（止损就是要关）；
- 面板日志两行：先 `🧹 账号 X 已 N 分钟没有任何脚本日志（阈值 M 分钟）→ 关闭它的浏览器省资源`，
  再 `✅ 账号 X 长时间无输出（N 分钟） → 关闭它的浏览器`；
- 通知标题是「【账号止损】X 长时间无输出」，措辞不会说成「任务已完成」；
- 全部账号都收尾时，汇总如实分开：`⚠️ 1/2 个账号长时间没有输出，已关闭浏览器；其余已完成。`，
  明细里对应账号写 `⚠️ 长时间没有脚本日志，已关闭浏览器（未确认完成）`。

### 追加 2：关浏览器前先打「任务运行情况」，进度连续几轮不动就止损

**为什么加**：上一段只治「一声不吭」的账号。还有一类更隐蔽 —— 日志每 20 分钟照刷，
但数字一动不动（典型：`达标 5/7`，差的 2 项是锁卡 / 国际版没下发 hash / 桌面任务缺 Chrome，
永远补不上）。它不是不跑，是白跑；按静默时长永远等不到它，白占内存到收工。

**判定用「进度读数」**：脚本每轮结束会打一条汇总，里面的 `达标 x/y`、`阅读 a/b`、`PC a/b`、
`手机 a/b`、`总积分 N`、`今日 +N`、`还差 N 项` 会被抓成指纹。
一轮一条读数，**连续 `SC_STUCK_READS` 轮（默认 3，≈1 小时）完全相同** → 判定停滞。

**过程是「先提示，后动手」**：

```
⏳ 账号 marvin 连续 2 轮进度没变化（达标 5/7 · 阅读 12/30 · PC 18/30 · 总积分 4098），再连续 1 轮仍无进展就判定停滞
```

到线时才真正收尾，并且**先打运行情况再关**（关掉之后这个账号就再没有日志了）：

```
⚠️ 账号 marvin 连续 3 轮进度没变化（达标 5/7 · 阅读 12/30 · PC 18/30 · 总积分 4098）→ 判定停滞（阈值 3 轮）
📋 任务运行情况（已跑 2小时14分） · 触发原因：marvin 连续 3 轮进度没变化
     long       ✅ 已完成 · 最后日志 4 分钟前
   ▶ marvin     进行中 · 达标 5/7 · 阅读 12/30 · PC 18/30 · 总积分 4098 · 连续 3 轮无变化 · 最后日志 8 分钟前   ← 本次关闭
     joe        进行中 · 达标 7/7 · 阅读 30/30 · PC 30/30 · 总积分 5002 · 最后日志 22 分钟前
✅ 账号 marvin 连续 3 轮进度没变化（停滞） → 关闭它的浏览器
```

**同一张表还会在这两处打**：静默止损（`SC_IDLE_CLOSE_MIN`）触发时（一次只打一张，
多个账号同时静默就并成一条 `触发原因：a 已静默 N 分钟、b 已静默 M 分钟`）；
以及**任务收尾的 `finally` 里**（`触发原因：任务结束`）—— 关掉全部浏览器之前留一份
「每个账号干到哪一步」的快照。表里状态分三种：`✅ 已完成` / `⚠️ 已止损` / `进行中`。

调法：

```
SC_STUCK_READS = 3      # 默认；觉得关早了就调 4~5，或设 0 彻底关掉（只按静默时长止损）
```

### 上线注意

只要换 `zy.py`（`5091 行 / 588a7a95`）。脚本本体不用动，商店线上 1.0.1 即可；
`runUntil` 那条通道要 1.0.1 才认，两边都到位才会出现 `🕘 运行时段由 zy.py 接管`。
两个止损开关各管一类：`SC_IDLE_CLOSE_MIN`（默认 0=关）治「一声不吭」，
`SC_STUCK_READS`（默认 3）治「日志照刷但数字不动」。
只想保守一点：把 `SC_STUCK_READS` 设 0，就只剩「完全没日志」这一种才会关浏览器。

---

## v1.0.1 · 2026-11-23（运行时段交给 zy.py 定，脚本不再和面板各算一套钟）

### 现象（2026-11-23 23:33 那次运行的日志）

五个账号在 23:34:53~57 全部升到 1.0.0，`install success` 一个不缺；然后 23:40 第一次
cron 唤醒，五个账号**整齐划一地什么都不干**：

```
[23:40:00] [long] [info] 🔄 检测到底座切换（ref8787-1.0.0），已重置跨版本的完成标记
[23:40:00] [long] [info] 🧹 运行时段结束：已清理 3 项运行缓存（今日进度保留）
[23:40:01] [long] [info] 🌙 当前不在运行时段（09:00~23:00，以面板 Config.winTime 为准），本次唤醒不跑任务
```

zy.py 那边同时还在 `⏳ 保持浏览器运行 1532 秒`，一直等到 23:59 关浏览器 —— 25 分钟全程空转，
当天 0 产出。

### 根因：两套时钟，谁也不知道对方

- zy.py 的作息：面板 23:33 才把它拉起（正常应 09:00），`RUN_WINDOW=09:00-15:00` 早过了 →
  按「跑完再结束」把收工顺延到 23:59，于是它认为「现在开着工，脚本该干活」。
- 脚本的作息：`@crontab */20` 唤醒后只认**自己的** `Config.winTime`（默认 09:00~23:00）→
  23:40 已经出窗 → 一行 🌙 就返回。
- 两者之间**没有任何通信**，全靠人去把两边配置调成一样。只要出现「面板起晚 / 手动重启 /
  某天顺延」，两个时段必然错位，而且错位时脚本不会报错，只会安静地不干活。

### 改了什么：把「几点开机、几点收工」的唯一决定权交给 zy.py

- **zy.py 发时段**：`write_run_plan()` 把收工时刻记进全局 `_RUN_UNTIL_MS`，
  随 `/zy-ports.json` 一起发出去（新增顶层字段 `runUntil`，epoch 毫秒）；
  计划日志多一句 `🕘 已同步给脚本（端口表 runUntil=23:59，脚本不再看面板 winTime）`。
- **脚本接时段**：`PortResolver` 抓端口表时顺手记下 `runUntil`（只认「未来 26 小时内」的值，
  过期/脏值一律不认，免得被错误时钟锁在时段外一整天）；`Sched.inWindow()` 先看它，
  没有才回落面板 `Config.winTime` —— **脱离容器单独用时行为完全不变**。
- **只在会被拦下时才去问**：闸门里先按面板判断，只有「面板说不该跑」才现抓一次端口表
  （2.5 秒超时），所以正常情况下不多花一次请求。
- **顺手修掉自相矛盾的两条告警**：原来「收工顺延到 23:59」下一行紧接
  「按 23:59 准点收工，不做顺延」（一条是顺延分支打的，一条是 `_finish()` 打的），
  读日志的人会以为程序在抽风。现在顺延过就不再喊「不做顺延」，改成一条有信息量的预警：
  `⏰ 实际可用仅 25分33秒，不足脚本一轮的硬上限 40分（20 分钟预算 + 20 分钟收尾）：即使开跑也大概率跑不完`。

### 影响文件

| 文件 | 行数 | MD5 | 是否需重新上传 |
|---|---|---|---|
| `microsoft-rewards.user.js` | 11358 | `86ecf515` | **是**（1.0.0 → 1.0.1，要发商店） |
| `tools/zy.py` | 4780 | `a93cef35` | **是**（容器里的文件替换掉；同日又改了一版，最新指纹见上一节） |

两边**都要换**：只换脚本、zy.py 仍发不带 `runUntil` 的端口表 → 脚本回落面板 winTime，
行为和 1.0.0 一样；只换 zy.py、脚本仍是 1.0.0 → 面板 winTime 照样拦，一样空转。

### 怎么验证改对了

容器日志按顺序应该出现这几行（不再有 `🌙 当前不在运行时段`）：

```
📋 任务计划：开机 09:00，收工 23:00；…；🕘 已同步给脚本（端口表 runUntil=23:00，脚本不再看面板 winTime）
🗺️ 端口表批量预发布完成：5/5 个账号
🕘 运行时段由 zy.py 接管：收工 23:00（面板 winTime 本次不生效，容器里作息以 zy.py 为准）
🕘 本轮生效时段：…，当前在时段内
▶️ 本轮进入执行流程
```

- 白天（面板 winTime 本来就在窗内）**不会**出现「由 zy.py 接管」那行 —— 只有出窗时才打，属正常。
- 收工时刻到了以后脚本自动回落到面板 winTime，不会因为 `runUntil` 没清掉而整夜跑。

---

## v1.0.0 · 2026-11-23（仅 zy.py · 配套新版脚本：端口表批量预发布 / 浏览器寿命校验 / 停摆阈值按 20 分钟节拍）

这一节只动 `zy.py`（4750 行，MD5 `a614cf73`）；脚本本体除元数据里的主页地址外没有改动
（11301 行，MD5 `17247720`）。换底座之后，脚本的节拍从「每分钟敲门」
变成「每 20 分钟跑一轮」，`zy.py` 里三处按旧节拍写的假定必须跟着改，否则换版当天就会踩坑。

### 现象（换版前那些日志里的老毛病）

joe 那台的第一轮，脚本报的是认领失败：

```
🔴 认领端口：端口表里没有本机 MUID（8f3c…）→ zy.py 还没发布这台浏览器，本轮用兜底端口
🟡 本轮使用兜底端口：9222（多账号会串号）
```

兜底端口就是 9222 —— 也就是 long 那台。于是这一轮 joe 的读积分、点任务全打在 long 身上。
joe 还有更典型的一次：浏览器被「已在运行，本次沿用」捡起来，端口也认领到了，
但登录态早已失效 —— 脚本能开门，读不到账号。

### 根因（三处，都跟节拍/时序有关）

1. **端口表是夹在登录检查里发的**。`_publish_port_map()` 只在 `check_login()` 里、
   而且要求页面已经导航到 bing 域才调用；账号又是串行处理的（第 1 个登录 20 秒、
   第 2 个才开始）。所以端口表是「一个一个长出来的」，第 2~4 个账号在自己的条目
   写进去之前就被脚本猫叫醒了。旧脚本每分钟敲门，下一分钟就自愈；**新脚本 20 分钟
   才来一次，一次失败就是一整轮串号**。
2. **「已在运行」被当成「还能用」**。`get_running_pid()` 命中就直接沿用，只额外判断了
   「GUI 模式下别沿用无头实例」一种情况。跨天残留、上次崩溃留下的浏览器，进程活着，
   但登录态/脚本猫后台上下文/cron 挂载都可能已经死了 —— 沿用它等于整轮白跑。
3. **25 分钟的停摆阈值是按「每分钟敲门」定的**。新节拍下，一轮跑满 20 分钟后到下一轮
   开跑之间，正常静默就有 20 分钟（等 cron）+ 最多 5 分钟（轮内错峰）≈ 25 分钟，
   正好压在阈值上。一旦越线，`_stall_repair()` 会去 reload 扩展 —— 那是把**正在跑的
   那一轮**当场掐断，属于「修坏了」。

### 改了什么

| 改动 | 位置 | 说明 |
|---|---|---|
| **新增 `_prepublish_port_map()`** | `_publish_port_map` 之后 | 浏览器一并发拉起就**一次性**把全部账号的「端口 + MUID」写进端口表。每台只开一次 CDP 读 `Network.getCookies` 取 MUID（不导航、不读页面），四台并发、几秒出结果。抢在 cron 第一次敲门（:00/:20/:40）之前完成。单账号不跑（没有串号风险）。`check_login` 里那次发布保留做兜底刷新 |
| **新增 `_proc_age_sec()`** | `get_running_pid` 之后 | 读 `/proc/<pid>/stat` 的 `starttime` 换算进程年龄（标准库，不引 psutil）。不用 profile 目录 mtime —— 浏览器一直在写，mtime 永远是「刚刚」 |
| **沿用前先校验寿命** | `main()` 账号循环 | 年龄 > `BROWSER_MAX_AGE_HOURS`（默认 6 小时，0=不限制）→ 关掉重建，关不干净就 `kill_all_for_profile()`。日志里「已在运行，本次沿用」那行也会带上已运行时长，一眼看出是不是陈旧实例 |
| **停摆阈值 25 → 40 分钟** | 常量区 | 按 20 分钟节拍重算（20 + 5 分钟错峰 + 余量）。想恢复旧值：面板设 `STALL_ALERT_MIN=25` |
| **END 后延迟关浏览器** | `_on_account_done()` | QLREPORT-END 打在每轮汇总里，紧接着还有 `finish()`/状态落盘/「本轮结束」日志。原来立刻关会把这段尾巴切掉，还让 `zy.py` 的轮次忙标记永远停在「忙」。现在等 `SC_CLOSE_DELAY`（默认 20 秒，0=立刻关） |
| **注释/文案对齐新节拍** | 头部说明、`_pre_task_calibrate`、`_no_run_watch` 告警文案 | 说明新脚本不再读计划里的 hold、执行时刻归它自己的 `@crontab` + `Config.winTime`；「每分钟一行 exec script complete」这种过时描述一起改掉。**只改说明，不改逻辑** |

### 影响文件

| 文件 | 行数 | MD5（前 8 位） | 是否需重新上传 |
|---|---|---|---|
| `tools/zy.py` | 4750 | `a614cf73` | **是** |
| `microsoft-rewards.user.js` | 11301 | `17247720` | 是（只改了主页元数据） |
| `tools/sc_deploy.py` | 2532 | 未改动 | 否 |

### 怎么验证改对了

看任务日志这五行（按时间顺序）：

1. `🚀 并发拉起 4 个账号的浏览器` 之后紧跟
   `🗺️ 端口表批量预发布完成：4/4 个账号` —— 必须是 **4/4**。
   如果看到 `3/4（其余由登录检查兜底补发）`，说明某台 CDP 没就绪，看后面那行 `🗺️ 端口表已发布：…` 补齐没有。
2. 每台各一行 `🗺️ 端口表已发布：user-xxx → CDP 922X（MUID xxxxxxxx…）`，端口必须 9222/9223/9224/9225 各不相同。
3. 脚本侧对应 `🎯 认领端口：MUID xxxxxxxx… → 账号 user-xxx → CDP 922X`。
   **四台的账号名和端口要一一对上**，不能四台都写 9222。
4. 复用了旧浏览器时：`ℹ️ 账号 xxx 的浏览器已在运行（PID=…，已运行 3.2 小时…），本次沿用`；
   超过 6 小时则是 `⚠️ 账号 xxx 沿用的浏览器已连续运行 7.4 小时（上限 6 小时）→ 关掉重建`。
5. 账号达标时：`✅ 账号 xxx 任务全部完成，关闭浏览器（先等 20 秒让脚本收尾）`，
   20 秒内还应该能看到脚本自己的 `🕒 本轮结束（用时 N 分钟）` —— 这就是那 20 秒买到的东西。

反向检查（不该出现的）：

- `🚨 账号 xxx 脚本已静默 25~39 分钟` —— 不该再报（阈值已到 40，轮间空窗不再算停摆）。
- `⏳ 账号 xxx 正在执行本轮任务，等这一轮跑完再校准（最多等 60 秒…）` 之后紧跟
  `🧩 开跑前校准结束` —— 允许出现，但**不该**频繁：20 分钟节拍下一次运行最多碰到一次。

### 上线注意

- **顺序：发商店 → 传 zy.py**。现在商店线上还是 **v0.89**（`sc_sync.py --check` 实测：本地 1.0.0 / 线上 0.89），
  所以容器里跑的仍是老节拍脚本。两件事互不阻塞（新 zy.py 配老脚本只是「收益用不上」，不会出错），
  但要看到上面那些日志行，必须先把 1.0.0 发上去：`python tools/sc_sync.py --push --url <webhook>`。
- `zy.py` 要**重新上传**（面板里的文件替换掉），脚本本体不用动。
- 三个新环境变量都有默认值，**不配也能跑**：`BROWSER_MAX_AGE_HOURS`（6）、`SC_CLOSE_DELAY`（20）、`STALL_ALERT_MIN`（40）。
- 如果某天只想让浏览器早点回收（省内存），把 `SC_CLOSE_DELAY` 设 0 就是立刻关；
  代价是脚本每轮的收尾日志会被切掉，`本轮结束` 那行可能看不到。

---

## v1.0.0 · 2026-11-23（底座换成参考脚本 #8787：任务逻辑全部以它为准）

### 改了什么（一句话）

脚本本体换成商店 **#8787 v1.5.9** 的任务逻辑，**只保留我们容器环境的四层适配**：
多用户 CDP 端口认领、日志转发（GM_log + QLREPORT）、扩展安装与脚本更新（仍由 `zy.py` 负责，脚本侧只保留配合）、热搜词逻辑（原样搬入，逐字未改）。
调度与执行不再是我们自己那套（执行点 / 撒点 / 连续模式 / 补跑 / 节点分组 / pickShare 分批），全部回到参考脚本的模型。

### 为什么改

v0.90 那套是为了在「每分钟 crontab 唤醒」的前提下防重、防空转而长出来的补丁层，
代价是：搜索间隔被拉到 0~180 秒真随机、阅读按执行点摊成每轮 1~2 篇、DAPI 失败不重试、
Edge 当成「一轮内跑完」被 8 分钟节拍打断。11-23 17:15~19:11 那轮日志里，
marvin 一小时只把阅读从 21/30 推到 24/30、marvin-1 的 Edge 停在 0/30、五个账号集体空转，
根子都在这层补丁。参考脚本用「20 分钟一次唤醒 = 一轮」把这些问题从设计上消掉了。

### 现在的模型（来自参考脚本）

- `@crontab` 从 `* 9-23 * * *` 改为 **`*/20 * * * *`**：20 分钟唤醒一次，一次唤醒 = 一轮，跑完退出。
- 单轮预算 20 分钟、硬上限 40 分钟；跑不完交给下一轮，不再有补跑/收官补跑。
- 搜索/阅读节拍回到 **60±15 秒且不退让**（`SEARCH_PACER`，原 `Config.span` 仍可调大）。
- 阅读按「还差几篇读几篇（上限 10 篇）」推进，不再按执行点分批。
- 阅读进度读取 **3 次重试 × 3.2 秒**（`readProgressWithRetry`），不再一次失败就 `return false`。
- Edge 连签挂在轮内 20 秒心跳上、按 `intervalMin` 节流、**跨轮累计**，不再当成本轮必须跑完的 30 分钟任务。
- 并发闸门改「先探活再判死」（`probeOwnerAlive` 实测心跳），锁 TTL 回 6 分钟。

### 保留的四层适配

1. **多用户 CDP 端口认领**：参考脚本写死 `PORT: 9222`，容器里 5 个账号会全串到第一个浏览器。
   新增 `PortResolver`：读本机 `MUID` → 查 `zy.py` 的 `zy-ports.json`（47831/32/33、8080/81/82 逐个试）
   → 写进 `CDP.PORT`；拿不到回退 `Config.cdpPort` → 9222。最多重试 3 次、间隔 60 秒。
2. **日志转发**：参考脚本本来就用 `GM_log`，`zy.py` 的采集（ScriptCat IndexedDB `logger` 表）不用改。
   另加 `Utils.qlReport`：每天首轮发 `[QLREPORT-START]`（任务数量），全天达标发 `[QLREPORT-END]`
   —— **END 是 `zy.py` 关闭该账号浏览器的信号**，少了它浏览器只能等到收工才关。
3. **扩展安装 / 脚本更新**：仍由 `zy.py` 负责，脚本侧没有改动；
   `sc_deploy.py` 按 `@name`（微软积分（优化版））+ 版本号识别，新版本 1.0.0 会被正常拉取。
4. **热搜词逻辑**：`prefetchHotWords` / `getUapisHotWords` / `getApiHotWords` / `parseHotWords` /
   `pickHotWord` / `getHotSearchWord` 等 8 个函数**逐字搬自 v0.90**（已用脚本比对，归一化后完全一致），
   包含 uapis 一级源、热榜三站点降级、当天复用闸门、最少 100 条补足。
   唯一改动是词池准备时机：从「轮次开头」挪到「搜索任务前」，搜索关掉时不白拉接口。

### 换版需要注意的三件事

- **启动最多空等 20 分钟**：cron 落在 :00/:20/:40，浏览器 09:07 起来，首轮要等 09:20。
  想消掉这个空窗，可以让 `zy.py` 对齐 cron 刻度起浏览器（没改，属后续优化）。
- **配置项变了**：`搜索词来源` 默认从 `offline` 改为 `auto`，新增 `hotUapisCount`（默认 16）、
  `hotMinCount`（默认 100）。老的 `Config.api=uapis` 会自动归一化成 `auto`。
- **底座切换会自动重置一次跨版本状态**：新旧脚本共用 `@storageName`，
  首轮检测到 `Config.baseRev` 不符时会清掉 `doneDate` / `qlStartDate` / `qlEndDate`，
  防止旧脚本留下的「今天已完成」让新脚本一上来就休眠。词池与授权不动。

### 影响文件

- `microsoft-rewards.user.js`（v0.90 → v1.0.0，**11301 行 / md5 `17247720`**）：
  元数据里的 `@homepage` / `@homepageURL` / `@website` / `@supportURL` 全部指回**自己的商店页** `https://scriptcat.org/zh-CN/script-show-page/6006`（原来是参考脚本 #8787 的页面，装的人点「主页/反馈」会跑到别人那儿去）；
  `@source` 从参考脚本作者的 GitHub 改为**自己的仓库** `https://gitea.zh-cc.top/lilonglong/microsoft_rewards`
- `tools/REFERENCE-8787.md`（新增：参考脚本解读 + 回归方案，193 行）
- `tools/README.md`（目录树加一行）
- `tools/release-notes/v1.0.0.md`（商店更新说明）

### 怎么验证

- 启动后看**端口认领**：应有 `🎯 认领端口：MUID xxxxxxxx… → 账号 user-xxx → CDP 922X（http://127.0.0.1:47831/zy-ports.json）`。
  若看到 `🟡 认领端口：端口表里没有本机 MUID`，说明 `zy.py` 还没发布这台浏览器，等下一次重试即可；
  五个账号都出现 `本轮使用兜底端口：9222` 才是真的串号。
- 看**唤醒节拍**：`⏰ 定时唤醒：开始本轮任务` 应落在每小时的 :00/:20/:40 附近（不再每分钟一条）。
- 看**搜索节奏**：`单轮搜索 … 间隔 60±15 秒`，`🟢 记账 +N` 应比 v0.90 密。
- 看**阅读**：`今日还可阅读 N 篇（上限 10 篇/天）`，一轮应能连续读多篇，而不是「本轮读 1 篇」。
- 看**读取重试**：偶发 `阅读进度读取失败，1/3 次重试` 后仍能拿到进度，不再出现整轮 `DAPI 响应不是 JSON: null` 就放弃。
- 看**完成信号**：某账号全天达标时日志出现 `🎉 今日任务已全部完成！`，随后 `zy.py` 打印
  `✅ 账号 xxx 任务全部完成，关闭浏览器`；下一轮再醒会打 `💤 今日所选任务已全部完成，继续休眠`。

---
 
## v0.90 · 2026-11-23（启动太晚就不再撒点，改为一轮接一轮连续跑）

### 线上现象（用户为什么要改）

计划只排到 18:00，但任务实际 17:15 才启动。旧逻辑仍然按"撒随机执行点"办事，
可用区间只剩 45 分钟，只撒得出 1 个点（如 17:52）—— 明明浏览器已经起来了、
有大把时间，却要干等半小时才开跑，等于白扔半轮。用户原话：
"运行时间明显很晚了，就不要随机了，直接做任务就完了"。

### 改法

1. `todayPlan()` 撒点前先判可用区间：`hi - lo < MIN_GAP + EDGE_PAD + ROUND_TAIL`
   （70+10+20 = 100 分钟）就**不排执行点**，直接返回连续模式，
   日志打一条 `🚀 可用区间只剩 N 分钟（不足 100 分钟，撒点等于白等）→ 今天不排执行点，直接一轮接一轮做到收工`（一天一条，不刷屏）。
2. `hitWakePoint()` 新增连续模式分支：不等执行点，按 20 分钟节拍（与 yh.js 的定时一致）
   一轮接一轮；距上一轮结束不满 20 分钟时静默等，避免每分钟开一轮空转。
3. 连续模式等待的日志话术从「18 点后节拍未到」改成「连续模式节拍未到」，
   免得 17:30 看到"18 点后"以为时间判断错了。

时间够的情况（如 09:00 开机、区间 8 小时）行为完全不变，照旧撒点。

### 影响文件

- `microsoft-rewards.user.js`（v0.89 → v0.90，13272 行 / md5 `6a3b939d`）
- `tools/release-notes/v0.90.md`（商店更新说明）

### 怎么验证

- 晚启动（比如 17 点后开机、计划 18:00 前不再排点）：日志出现 `🚀 可用区间只剩 … 直接一轮接一轮做到收工`，
  随后每次敲门直接开跑，不再出现"等到某个随机点才跑"。
- 白天正常开机：仍然能看到 `🎲 本账号今日排程（计划 09:xx~18:00…）：…` 的随机点。
- `node --check microsoft-rewards.user.js` 通过。

---

## v0.89 · 2026-11-23（修复 MV3 冻结导致的"阅读做到一半被判死回收"）

### 线上现象（用户为什么要改）

2026-11-23 16:23 那轮的日志里，5 个账号先后在同一种位置被截断：
`16:33 进入阅读节点 → 16:42 ♻️ 上一轮（后台）已经 9 分钟没有动静，判定为卡死，已回收运行标记`，
long / marvin-1 / marvin / joe 依次在 16:44 / 16:45 / 16:46 / 16:50 中招。
后果：每个账号阅读刚做一半就被清掉运行标记，只能等当天第二个执行点（17:52~17:55）重跑，白丢进度。

### 根因（顺序 bug，v0.87 的探活没覆盖到）

- 敲门入口 `Sched.runOnce()` 在 **② 处（约 12334 行）无条件调用 `reapDeadRound()` → `reap()` → `isBusy()`**，
  判据只有 `max(at, aliveAt)` 是否超过 `RUN_STALE`（8 分钟），**不探活**。
- MV3 后台被冻结时 `setInterval` 心跳（`heartbeat()` 每 20 秒刷 `aliveAt`）一起停摆，
  正在跑的轮次同样会"8 分钟没动静"→ 在下一次敲门的第一步就被当成死轮次回收。
- v0.87 加的 `probeOwnerAlive()`（等 3 个心跳周期约 62 秒，看 `runAlive` 有没有涨）位于
  **⑥a' 补跑判定（约 12470 行）**，比 ② 晚约 136 行。等轮到它时，running 记录早被清成 done，
  探活对象都没了——保护完全失效。

### 改了什么（都在 `microsoft-rewards.user.js`）

- **② 处的 `reapDeadRound()` 加门控**：仅当 `ownerDead === false`（没挂着 running 记录、或心跳新鲜）时才调用；
  粗筛 `ownerDead === true`（疑似上一轮没心跳）时跳过，不在这一步回收。
- 判死统一交给后面的两条"先探活再动手"路径：
  - ⑥a'（空敲门）：`probeOwnerAlive()` 实测还活着 → `ownerDead=false`，不回收不补跑；确实死了才 `resetRoundState()` + 补跑。
  - ⑦（执行点命中）：`isBusy()` + 探活，活着就让路跳过执行点，死了才清标记。
- `ownerDead` 原本就是 finaleCatchup / needMore / 排程跳过 / 开跑前的统一门控，探活活着时置 false 会正确让路，
  不会双开、不会漏执行点。

### 影响文件

- `microsoft-rewards.user.js`：@version 0.88 → 0.89；② 处回收加 `!ownerDead` 门控 + 注释；更新一处失效注释。
  - 文件指纹：13229 行，md5 前 8 位 `5a866913`。
- `tools/release-notes/v0.89.md`、`tools/CHANGELOG.md`：本说明。

### 怎么验证改对了

- `node --check microsoft-rewards.user.js` 通过。
- 下次实跑看日志：进入阅读节点后，即便中间停了 8~10 分钟，**不应再出现 `♻️ 判定为卡死，已回收运行标记`**；
  若上一轮还活着，敲门时应是 `🟡 上一轮还在执行中…本分钟静默让路`（快速让路 90 秒内有心跳）或
  探活后 `🟡 上一轮确实还在执行中…这个执行点跳过`。
- 真死的轮次仍能恢复：`♻️ 上一轮跑到一半上下文被销毁…` + 补跑日志应照常出现。
- 阅读进度应能在一个节点内连续推进（12/30 → 15/30 → 18/30…），不再在半途被截断。

## v0.88 · 2026-11-23（三类任务节拍改为范围内真随机 + 搜索/阅读按执行点分批）

### 线上现象（用户为什么要改）

2026-11-23 实跑日志里，阅读/其他任务的间隔整齐地卡在「每次约 3 分钟」——根因是
`Config.otherSpan` 默认 180 秒、`beat()` 只做 ±15 秒对称浮动，是**固定节拍**而非随机。
用户要求：搜索/阅读/其他三类都改成「范围内真随机 + 偶发 5 分钟长等待」，并把搜索/阅读
的总量拆成多批摊到当天执行点（例：搜索 10 次拆 2/5/3，阅读 10 次约 2 批跑完）。

### 改了什么（都在 `microsoft-rewards.user.js`）

两类改动：

**一、节拍统一为真随机**（`SEARCH_PACER`）

| 项 | 旧 | 新 |
|---|---|---|
| 搜索间隔 | 基准×0.6~2.2（默认 120 秒档） | 0~上限真随机，**上限 180 秒** |
| 阅读间隔 | 固定 otherSpan 180 秒 ±15 秒 | 与搜索同档，0~180 秒真随机 |
| 其他任务间隔 | otherSpan 180 秒 ±15 秒 | 0~上限真随机，**上限 120 秒** |
| 长等待 | 基准×3~8 倍（随机倍数） | 统一为 10% 概率固定 **5 分钟** |
| 抽样实现 | `cycle()` 倍率 / `jitter()` ±15 秒 | 统一 `sampleGap(upper)`，每次独立抽、与上次无关 |

- `Config.span` 默认 120 → **180**（搜索/阅读上限）；`Config.otherSpan` 默认 180 → **120**（其他任务上限）。
- 下限 `FLOOR_MS=3 秒` 只防 `delay(0)` 连发，视觉上等同「0 起」；`beat()` 不再二次抽样。

**二、按执行点分批**（搜索 + 阅读）

| 位置 | 改动 | 目的 |
|---|---|---|
| `doSearch()` | `spreadOn` 由写死 `false` 改为 `true`；`roundsLeft = roundsLeftToday()+1`；本轮目标用 `pickShare()` | 搜索总量摊到当天执行点，不再一轮满功率搜完 |
| `doRead()` | `target` 改用 `pickShare(targetFull, roundsLeftToday()+1)` | 阅读 10 篇拆成约 2 批，间隔改走 180 秒档 |
| `pickShare()` | 去掉 `ceil(avg)` 硬下限；改为「以平均值为基数、factor 偏小抽小份 + cap 夹上限 + 最后一批全做完兜底」 | 实现 2/5/3 这种不均等少量多次，同时绝不跨天丢任务 |

- `roundsLeft` 用 `roundsLeftToday()+1`：当前执行点在命中时已被标记 used，`+1` 才是含当前的剩余轮数；18 点后无未跑点 → left=1 → 全做完兜底。
- 批次之间的间隔 = 执行点之间的间隔（本就随机），无需额外处理。

### 与 v0.87 的关系

v0.87 把判死阈值放宽到 8 分钟，正好兜住本次新增的 5 分钟长等待（旧版 4 分钟阈值会在长等待期间误判「上下文已死」）。两版需一起发布。

### 怎么验证改对了

1. 上传后核对指纹：13216 行，MD5 `82315666`（前 8 位）；
2. 日志 `间隔每次在 0~180 秒真随机` / 阅读的 `间隔 0~180 秒真随机` / 搜索的 `本轮分到 N 次` 应出现；
3. 搜索日志 `今天剩 N 个执行点，本轮分到 M 次`，M 应明显小于「约 X 次搜索」的总量（如总量 10、本轮 2~5）；
4. 同一账号 3 个执行点的 `本轮分到` 之和小数应≈总量，最后一点把剩余做完；
5. 出现 `（5分钟长等待）` 标记的等待，实测间隔约 300 秒；
6. 诊断面板 `karma` 里「搜索/阅读间隔：每次在 3~180 秒之间真随机」「其他任务节拍：3~120 秒真随机」应与代码一致。

⚠️ 未提交、未推送、未发版——等待用户决定何时发布。

---

## v0.87 · 2026-11-23（修复 MV3 冻结导致的「上下文被销毁」误判风暴）

### 线上现象（为什么要改）

2026-11-23 下午四账号实跑，每轮开跑约 5 分钟后必现：

```
♻️ 上一轮跑到一半上下文被销毁（已安静 5 分钟）
🩹 当场补跑（今日第 N/4 次）
```

marvin 一下午烧光 4 次补跑额度，之后只能 `🟡 补跑已用满，等下一个执行点`。

### 根因

存活判据是心跳：任务上下文每 20 秒刷一次 `aliveAt` / `runAlive`。MV3 后台在长
`await`（阅读单次等待可达 3 分钟 `otherSpan` + 网络请求）期间被 Chrome 冻结，
`setInterval` 心跳跟着停。于是「冻着但活着」和「真死了」从外部看一模一样：

1. 粗筛 `RUN_HEARTBEAT_STALE = 4 分钟` 命中 → 判「上下文已死」；
2. 探活 `probeOwnerAlive()` 只等 2 个心跳周期（42 秒），冻结期 `runAlive` 照样不涨 → 误判坐实；
3. 清锁 + 补跑 → 补跑又进阅读长等待 → 又被冻结 → 循环，直到 4 次额度耗尽。

源码注释里 long、Dean 的同类误判早有记录，属已知设计缺陷，v0.87 集中修正。

### 改了什么（都在 `microsoft-rewards.user.js`）

| 位置 | 改动 | 目的 |
|---|---|---|
| `RUN_HEARTBEAT_STALE` | 4 → 8 分钟 | 覆盖「3 分钟阅读等待 + 一次 MV3 冻结」，不让单次冻结触发判死 |
| `RUN_STALE` | 5 → 8 分钟 | 与判死阈值同宽；否则冻结 5~8 分钟时「没判死、又不算忙」，`isBusy()` 让路失效会让两轮并行抢任务 |
| `RUN_LOCK_TTL` | 6 → 10 分钟 | 锁租期必须大于判死阈值，否则「还没判死只是冻着」时锁先过期被别的上下文抢走 |
| `probeOwnerAlive()` | 探活 2 → 3 个心跳周期（42 → 62 秒） | 多给后台一次恢复机会，冻结不再被当成死亡 |
| 相关注释 | 同步更新阈值与秒数 | 避免文档与代码打架 |

**没有改**：阅读/其他任务的 `Config.otherSpan`（当前 180 秒）本身不变，所以它们仍是
固定约 3 分钟 ±15 秒；本次只修「等待期间被误判死」，不改任务节奏。搜索仍走
`Config.span` 的 `cycle()` 真随机（36~132 秒 + 偶发长停顿），与本次改动无关。

⚠️ 未提交、未推送、未发版——等待用户决定何时发布。

### 怎么验证改对了

1. 上传后先核对指纹：13211 行，MD5 `431c7e4a`（前 8 位）；
2. 看日志里 `♻️ 上一轮跑到一半上下文被销毁` 的出现频率——应从「每轮 5 分钟一次」
   降到偶发或不再出现；
3. 若仍出现，注意日志里的 `已安静 N 分钟`：N < 8 就说明这份新脚本没生效（容器还在跑旧版）；
4. 判真死时响应会变慢（最多多等约 4 分钟 + 20 秒探活），但补跑与收官补跑会兜住任务，不丢积分；
5. 诊断面板 `karma` 里「卡死阈值：无动静 8 分钟」应与代码一致。

---

## v0.86 · 2026-11-23（版本号维护版，补齐更新说明）

**脚本行为与 v0.85 完全一致**。从仓库记录看，这是一次纯版本号递增：
`microsoft-rewards.user.js` 的正文与 v0.85 逐字节相同（13202 行，忽略 `@version` 行后
diff 为 0），唯一变化是提交 `5e96499` 把 `@version` 从 0.85 改成 0.86。仓库里没有对应的
功能改动记录，所以本节只记录版本号与说明文件的补齐，**不虚构任何功能改动**。

### 为什么要补这一节

商店页面当前显示的更新说明是 `$auto-sync$`。这个字符串不是 `tools/sc_sync.py` 生成的
（它的兜底文案是 `v0.86 更新`），来源仓库里没有记录，不能确定是哪条发版链路写入的。
但有一件事是确定的：`sc_sync.py` 发版时按 `@version` 依次找
`release-notes/v0.86.md` → `CHANGELOG.md` 的 `## v0.86` 小节 → 兜底文案，而当时这两个
文件都不存在，所以线上拿不到一份像样的说明。本次把两处都补齐。

### 改了什么

| 文件 | 改动 |
|---|---|
| `microsoft-rewards.user.js` | `@version` 0.85 → 0.86（提交 `5e96499` 已完成，本次未动脚本内容） |
| `tools/CHANGELOG.md` | 新增本节 |
| `tools/release-notes/v0.86.md` | 新建商店页面用的精简说明 |

当前脚本指纹：`microsoft-rewards.user.js`，13202 行，MD5 `76d3581b`（前 8 位）。
v0.85 的 MD5 是 `2dd56467`，差异仅来自 `@version` 那一行；忽略版本行后两份文件完全相同。

### 对跑任务的影响

无。任务逻辑、排程、时段判定、出口检测都和 v0.85 一样，账号下次启动不需要做任何适配。

### 怎么验证改对了

```bash
cd /data/ssd/WorkSpace/microsoft_rewards
wc -l microsoft-rewards.user.js && md5sum microsoft-rewards.user.js
# 期望：13202 行，MD5 以 76d3581b 开头

python tools/sc_sync.py --check
# 期望：本地 v0.86 ｜ 线上 v0.86（线上说明可能仍是 $auto-sync$，见下）

# 确认脚本正文与 v0.85 只差版本行
git show 6d5842f:microsoft-rewards.user.js > /tmp/v085.js
grep -v '^// @version' /tmp/v085.js > /tmp/a.txt
grep -v '^// @version' microsoft-rewards.user.js > /tmp/b.txt
diff /tmp/a.txt /tmp/b.txt    # 期望：无输出
```

**注意**：线上版本已经是 v0.86，本地也是 v0.86。补说明文件本身不会自动改写商店页面，
`--check` 仍会显示线上说明为 `$auto-sync$`。要让商店页面显示正确的说明，需要带
`--force` 重推一次（版本相同也推）：

```bash
python tools/sc_sync.py --push --force --url <webhook地址>
python tools/sc_sync.py --check   # 确认线上说明已变成新文案
```

---

## v0.85 · 2026-11-23（发布链路验证版）

**脚本行为与 v0.84 完全一致**，这次 bump 版本号只为验证一件事：仓库改名 + 目录重排之后，
本地 webhook 发版链路（`sc_sync.py`）还能不能正确读到脚本、说明文件和版本号。

### 为什么要专门发一版验证

前面几轮把脚本从 `zy.js` 改名成 `微软积分（优化版）.user.js`、又把它移进仓库根目录，
其余文件收进 `tools/`。发布脚本原来按固定路径 `zy.js` 读文件，改名+移动后如果没同步适配，
会直接报「找不到文件」或读到旧版本，而且本地不一定看得出来。

发版方式也一并理清：本环境**没有 act_runner**，Gitea Actions 的 push 触发只会让工作流
一直排队（实测 v0.85 那次提交后线上版本没动）。所以去掉了 `sync-store` 的 push 触发器，
只留手动入口；发版统一走本地 webhook：

```bash
python tools/sc_sync.py --push --url <webhook地址>
```

### 改了什么

`微软积分（优化版）.user.js`（13202 行，MD5 `2dd56467`）· `@version` 0.84 → 0.85
**脚本逻辑一行没动**，只 bump 版本号。

仓库层面的改动（已在之前的提交完成，这里汇总）：

| 改动 | 说明 |
|---|---|
| 脚本改名 + 移到根目录 | `zy.js` → `微软积分（优化版）.user.js`，与脚本头 `@name` 一致，可在 Gitea 页面直接点安装 |
| 其余文件收进 `tools/` | `zy.py` / `sc_deploy.py` / `sc_sync.py` / `sc_pub.py` / `CHANGELOG.md` / `release-notes/` |
| 发布脚本兜底 | `sc_sync.py` / `sc_pub.py` 增加 `ROOT` + `script_path()`，新名读不到依次退回 `microsoft-rewards.user.js`、`zy.js` 和旧布局；`sc_pub.py` 的登录态/profile 仍指向根目录，避免丢登录 |
| CI 不再自动触发 | `sync-store` 去掉 push 触发器，只留 `workflow_dispatch`；避免无 runner 时空排队 |

### 怎么验证改对了

**① 发版前本地校验**（不需要 webhook）：

```bash
python tools/sc_sync.py --check
# 期望：本地 v0.85 ｜ 线上 v0.84 ｜ → 不一致，可以 push
# 这一步通过，说明新文件名、tools/ 路径、说明文件都能正确读到
```

**② 执行发版**（webhook 地址是凭据，别提交进仓库）：

```bash
python tools/sc_sync.py --push --dry --url <webhook地址>   # 先演练
python tools/sc_sync.py --push --url <webhook地址>         # 真发
```

**③ 确认商店真的收到**：再跑一次 `--check`，应变成 `本地 v0.85 ｜ 线上 v0.85`。

**④ 容器下次启动**：4 个账号的脚本会从 v0.84 静默更新到 v0.85（脚本内容不变，
只是版本号递增），日志里能看到 `✅ 账号 xxx 脚本已更新：v0.84 → v0.85`。

---

## v0.84 · 2026-11-22

**运行时段这件事彻底交给 zy.py**：面板里的「运行时段」可以整项留空，zy.py 说几点开机、
几点收工，脚本就跟着跑，不会再出现「浏览器开着、脚本判定不在时段、整晚空转」的情况。
`@crontab` 保持 `* 9-23 * * *` **不动**（理由见下）。

### 现象（0.83 之后）

```
23:30:00 起 | 每分钟 × 4 个账号：exec script complete —— 仍是空唤醒
```

0.83 把「18 点后的计划被整份丢弃」修掉了，但面板这一道还在挡：

**面板里的 `09:00-23:00` 把计划截断**。0.82 的 auto 是「取并集」，可一旦面板里存着显式
`09:00-23:00`（历史默认值留下的），时段就由配置说了算，计划 23:27~23:59 不被采纳 ——
23:30 自然判成「不在时段」。

### 顺手核对：`@crontab` 不需要改

`* 9-23 * * *` 是标准五段式 **分 时 日 月 周**：分钟字段 `*` = 每分钟，小时字段 `9-23` =
9:00~23:59。zy.py 的开机最早 9:00（`RUN_WINDOW` 默认 `09:00-15:00`）、收工又硬顶在 23:59，
这段窗口**已经完整覆盖**，改了没有收益。

反过来把时钟字段放开成 `* * * * *` 是有害的：凌晨那几百次唤醒一次都碰不到任务，只会让
脚本猫引擎的空转退避（本环境实测会退避到约 20 分钟一次）积累得更狠，反过来拖累白天该准点
的那一分钟。所以这里只补了注释，说明「改了 zy.py 的 RUN_WINDOW 要同步放宽这一行」。

### 改了什么

`zy.js`（13202 行，MD5 `3d5b46d9`）· `@version` 0.83 → 0.84

| 改动 | 说明 |
|---|---|
| **`winCfg()` 改成「有计划就用计划」** | 优先级：① 配置显式写成全天（`00:00-00:00`、或开始=结束）→ 全天不限，专供手动排查；② 今天的计划在 → 时段 = 计划的「开机~收工」，**配置项不参与**；③ 计划读不到（没 zy.py / 过期 / 不是今天）→ 才用配置兜底，留空按 09:00~23:00 |
| `@crontab` **保持** `* 9-23 * * *` | 只补注释：与 `RUN_WINDOW`（9 点起）+ 收工上限 23:59 对齐；不要放开成全天，也不要在把 RUN_WINDOW 提前后忘了同步 |
| `winSpan()` 文案 | `23:27~23:59（zy.py 计划）` / `09:00~23:00（兜底：未读到 zy.py 计划）`，一眼看出这一轮是谁定的 |
| 面板配置说明 | 「运行时段」标题与说明改成「可留空，跟随 zy.py 计划；仅在没有计划时兜底」 |
| 诊断面板 | 显示「就是 zy.py 计划的开机~收工，配置项不参与」/「未读到 zy.py 计划，用的是配置兜底」 |

### 你要做的

1. 把 `zy.js` 发布到商店 #6006（`@version 0.84`）。
2. 面板里「运行时段」**清空**（或写 `auto`）。留着 `09:00-23:00` 也不影响 —— 有今天的
   计划时它就不会被读；但清空之后日志更干净。
3. 以前想「不管计划、现在就放开跑」的场合：把它临时填 `00:00-00:00`，全天不限，
   优先级最高。

### 怎么验证改对了

启动后看这两行（顺序不能反）：

```
🕘 本轮生效时段：23:27~23:59（zy.py 计划）（计划优先，配置值 "09:00-23:00" 不参与，当前在时段内）
▶️ 本轮进入执行流程（后台上下文）
```

- 出现「zy.py 计划」+「配置值 … 不参与」= 计划生效；
- 紧跟 `▶️ 本轮进入执行流程` = 真的开跑了（以前这里是 `🌙 当前不在运行时段`）；
- 若显示「兜底：未读到 zy.py 计划」，说明计划文件没读到，检查 `zy-run-plan.json` 接口是否在跑。

---

## v0.83 · 2026-11-22

0.82 的补丁：**18 点之后 zy.py 写的计划不再被整份丢弃**。0.82 装好之后脚本仍然整晚空转
（23:29:48 四个账号都显示 `v0.81 → v0.82`，23:30 起却还是每分钟一条 `exec script complete`）。

### 现象

```
23:27:34 | 📋 任务计划：开机 23:27，收工 23:59；⏸️ 已置「暂缓开跑」
23:29:48 | ✅ 账号 Dean 脚本已更新：v0.81 → v0.82（商店 v0.82）
23:29:48 | 🔓 已放行：计划里的「暂缓开跑」已解除
23:30:00 起 | 每分钟 × 4 个账号：exec script complete —— 依然一条任务都没有
```

### 根因（三处叠加，都在「计划」这条线上）

1. **18 点后的计划被整份丢弃**（主因）。`fetchRunPlan()` 里撒点区间是
   `hi = min(收工-30, 18:00)`、`lo = 开机+5`。23:27 开机时 `lo=23:27`、`hi=18:00` →
   `hi-lo<1` → 直接 `return null`，**缓存不写**。于是：
   - `winTime=auto` 拿不到 `开机~收工`，退回 09:00~23:00 → 23:30 判「不在时段」；
   - 节点循环拿不到 `untilMin`；
   - 连 zy.py 的「暂缓开跑」hold 都没被写进缓存（那段代码在 `return null` 之后）。
2. **缓存的新鲜度判错了**。`ensureRunPlan()` 18 点后只看「有没有缓存」，
   不看「收工时刻过没过」。上午那次会话读到的 `09:12~15:00` 到今天 18 点后依然算「今天的」，
   晚上就一直沿用它 → `auto` 合并出 `09:00~15:00` → 永远窗口外。
3. **短计划被 `planRange()` 过滤**。`planRange()` 有一条 `hi-lo ≥ 70 分钟` 的校验
   （那是给撒点用的）。`23:27~23:59` 只有 32 分钟 → 返回 null → 节点循环 / 收官补跑
   都拿不到 `untilMin`，23:30 开一轮 60 分钟会被 23:59 关浏览器腰斩。

### 改了什么

`zy.js`（13195 行，MD5 `608afcfd`）· `@version` 0.82 → 0.83

| 改动 | 说明 |
|---|---|
| **`fetchRunPlan()`：18 点后不再 return null** | 改成「不撒点但照样落盘」：`lo=开机`、`hi=收工`，`name="计划（18 点后连续）"`，缓存照写、hold 照读。18 点前的窄区间仍按原样丢弃（那时确实需要能撒点） |
| **`fetchRunPlan()` 返回 `rec` 而不是 `planRange()`** | 否则刚写进去的 18 点后短计划又被 `planRange` 的 70 分钟校验过滤成 null，调用方以为没读到 |
| **新增 `planRaw()`** | 只校验「是不是今天的」，不卡区间宽度。给「只想要 untilMin」的地方用：节点循环夹收工线、收官补跑判断、`winTime=auto` 的时段 |
| **`planWin()` 改用 `planRaw()`** | 短计划（32 分钟）也能当运行时段，不再被 70 分钟门槛挡掉 |
| **`ensureRunPlan()` 18 点后按收工时刻判新鲜度** | `untilMin <= 现在` 就重拉一次（3 分钟限流）；只有「收工还没到」才沿用缓存 |
| **节点循环 / 收官补跑改用 `planRaw()`** | 上一行说过的两处 `untilMin` 取数，短计划也能正确把一轮夹在收工线以内 |

### 怎么验证改对了

1. 23 点后启动任务：应看到 `📋 已读取 zy.py 计划（…）：开机 23:27 → 收工 23:59`，
   接着 `🕘 本轮生效时段：09:00~23:59（含 zy.py 计划的开机~收工）`，
   然后是 `⏰ 定时唤醒：开始本轮任务`。
2. 不该再出现「日志里只有每分钟一条 `exec script complete`」这种整晚空转。
3. 指纹：`zy.js` 13195 行 / MD5 `608afcfd`，`@version 0.83`（需重新发布商店 #6006）。

---

## v0.82 · 2026-11-22

把 `winTime`（运行时段）的默认值改成 `auto`：**运行时段直接采用 zy.py 计划里的「开机 ~ 收工」**，
不再由脚本自己定死 09:00-23:00。计划读不到时仍退回 09:00-23:00，脚本单独跑也不会半夜乱开。

### 现象

23:12 那次任务：

```
23:12:12 | 📋 任务计划：开机 23:12，收工 23:59；⏸️ 已置「暂缓开跑」…
23:13:04 | [long] 🌙 当前不在运行时段（09:00~23:00，以面板 Config.winTime 为准），本次唤醒不跑任务
23:14:52 | 🧩 开跑前校准结束，放行任务（本次运行不再重复检查）
23:15:00 起 | 每分钟 × 4 个账号：exec script complete —— 一条任务日志都没有
```

zy.py 把收工顺延到 23:59、保持浏览器运行到 23:59，脚本却判定「不在时段」，
浏览器白开 47 分钟、一个任务没做；日志上还看不出来（那句 `🌙` 有 2 小时节流）。

### 根因

`winTime` 是脚本自带的每日闸门（cron 每分钟唤醒 → 窗口外直接 `return`），
它的存在意义是「脚本脱开 zy.py 也能独立跑，别半夜乱开」。
但 zy.py 已经接管了生命周期（随机开机、跑完关浏览器），这道闸门就成了**重复闸门**，
而且默认值 09:00-23:00 会**截断 zy.py 的收工时刻**。

### 改了什么

`zy.js`（13152 行，MD5 `7426c5b8`）· `@version` 0.81 → 0.82

| 改动 | 说明 |
|---|---|
| **`winTime` 默认值 → `auto`** | 面板「运行时段」留空或填 `auto`/`plan` 都等于跟随计划；填具体时段（如 `09:00-23:00`）则完全按你填的来；填 `00:00-00:00` = 全天不限 |
| **新增 `planWin()`** | 只认今天计划的 `startMin~untilMin`；不是今天的、区间异常的（跨天/收工早于开机）一律返回 null → 退回出厂时段 |
| **`winCfg()` 取并集** | auto 时把计划区间并进出厂时段：计划 `09:10~23:59` + 出厂 `09:00~23:00` → `09:00~23:59`，白天行为完全不变，只是收工跟着计划走 |
| **新增 `winSpan()`** | 时段文案统一一处生成，日志会带来源：`09:00~23:59（含 zy.py 计划的开机~收工）` |
| **`runOnce` 里把读计划提到时段判定之前** | 关键：以前先判时段、再读计划。23:12 这种「计划说到 23:59、出厂时段已过」的情况会死锁 —— 第一次判「不在时段」就 return，永远走不到读计划那一步，整晚不跑。现在先 `await ensureRunPlan()` 再 `inWindow()` |
| **五处时段文案改用 `winSpan()`** | 立即运行提示、本轮生效时段、窗口外唤醒、诊断面板，口径一致 |

### 现在的日志长这样

```
🕘 本轮生效时段：09:00~23:59（含 zy.py 计划的开机~收工）（配置值 未设置(auto)，当前在时段内）
```

不再出现「不在运行时段（09:00~23:00）」把 23 点后的任务挡掉。

### 怎么验证改对了

1. 面板「运行时段」空着（或写 `auto`），日志 `🕘 本轮生效时段` 右边应是
   `（含 zy.py 计划的开机~收工）`，且收工时刻与 `📋 任务计划 … 收工 23:59` 一致。
2. 23 点后跑任务：不该再出现 `🌙 当前不在运行时段`；应看到 `⏰ 定时唤醒：开始本轮任务`。
3. 想恢复原来的固定时段：面板填 `09:00-23:00` 即可（此时日志没有「含 zy.py 计划」后缀）。
4. 文件指纹：`zy.js` 13152 行 / `7426c5b8…`，`@version` 0.82（需重新发布到商店 #6006）。

---

## v0.81 · 2026-11-22（仅 zy.py / sc_deploy.py · 扩展更新改两段式）

扩展更新从「浏览器起来后逐个账号去 GitHub 比对、5MB 包下在开跑前后」改成两段式：
**进程一启动就把最新包下载解包到本地固定目录；浏览器起来后只比「已装版本 vs 本地目录」**，
一致就往下检查脚本更新，然后才开始任务。

### 现象

22:40 那次任务（改之前）：

```
22:40:26 | 🚀 并发拉起 4 个账号的浏览器
22:41:36 | ✅ 已登录，账号匹配（第 4 个账号才部署完）
22:42:07 | 🧩 开跑前版本校准 …                ← 才开始比对、才开始下包
22:42:09 |   🔎 账号 marvin 扩展 v1.4.0 < 线上最新 v1.5.2 → 需要升级
22:44:16 |   [!] 解包通道升级失败：OSError: [Errno 18] Cross-device link
```

用户体感就是两句：**「这有点慢，这会才提示升级」**、**「扩展更新还是没动」**。

### 根因（三处）

1. **下载发生在浏览器起来之后**。5MB 的包（走加速站 22~65 秒）挤在开跑前后，
   前面还排着 4 个账号的串行部署 + 登录检查，日志里「需要升级」自然要 100 秒后才出现。
   而「要哪个版本」这件事跟浏览器毫无关系 —— 进程启动时就能查、能下、能解包。
2. **4 个账号各查一遍 GitHub**（带 30 分钟缓存与并发锁），查完才轮到下载。
3. **判定标尺混着用**：一会儿比「已装 vs 线上最新」，一会儿比「已装 vs 磁盘目录」，
   查不到线上版本时还退回磁盘比对，日志上很难看出到底在跟谁比。

### 改了什么

`zy.py`（4522 行，MD5 `bd5d2527`）

| 改动 | 说明 |
|---|---|
| **新增 `_prepare_ext_bundle()`** | ① 启动预检：调 `sc_deploy.prepare_ext_dir()` 直接去 GitHub（走加速站）拿最新包解包到本地固定目录。**全程不碰浏览器、不跟浏览器比对**。在 `main()` 里紧跟单实例保护执行 —— 顺序上在账号列表、桌面、GUI 窗口命令、任何浏览器之前 |
| **开跑前再复核一次** | 在 `prelaunch_accounts` 之前，`force=False`：`SC_EXT_PREP_MIN_GAP`（默认 300 秒）内直接复用启动结果，不重查、不重下；超过就重查（`ext_latest` 自带 30 分钟缓存，通常只是读一次本地 manifest） |
| **新增 `_local_ext_dir()`** | 本地固定目录的唯一入口：`SC_EXT_DIR` > 已探测到的 scriptcat 目录 > 可写的 `<扩展基目录>/scriptcat` > `zy.py` 同目录 `scriptcat`。目录不存在也给得出可创建的目标（第一次装才有地方解包） |
| **`_ext_probe()` → `_ext_sync_local()`** | 只比「浏览器已装版本 vs 本地目录版本」，**不再查 GitHub**；不一致就 reload 一次（同路径同 ID，脚本与 Cookie 授权都保留，不重启浏览器）；reload 后仍不一致只告警、不卡任务 |
| **`_calibrate_one()` 顺序固定** | 扩展对齐本地 → （扩展换过版则补「允许用户脚本」+ 静默更新，等 4 秒）→ 检查脚本更新。就是要求的那条链 |
| **`_pre_task_calibrate()` 瘦身** | 删掉「等 probe 线程 / 复用 `_EXT_PROBES` / 等轮次空窗 90 秒」三段；改为逐账号「比对 + reload + 脚本校准」，做完才 `set_plan_hold(False)` 放行任务。没有可校准账号时也放行（以前会 hold 到 900 秒自然过期） |
| **删掉 `_ensure_ext_latest()`** | 它的活被 `prepare_ext_dir` + `_ext_sync_local` 两段接管，留着会出现「两套标尺」 |
| **`launch_browsers()` 去掉 probe 线程** | 每个账号部署完不再去 GitHub 比对，只做装 / 启用 / 授权 |
| **`--update-ext` 走同一条两段式** | 先刷本地目录，再逐账号对齐；输出改成「v1.5.2（本地目录 v1.5.2），已重载对齐 / 本来就一致」 |
| **`--update-script` / `--install-script` 也先刷本地包（23:12 补）** | 这两条手动命令以前直接起浏览器装脚本，解包目录还是旧版；现在函数开头先 `_prepare_ext_bundle(force=True)` 再逐个账号拉浏览器 |
| **预检挪到 `main()` 第一顺位（23:12 补）** | 从「账号列表之后」再往前挪到「单实例保护之后」，并把 GUI 残留窗口命令清理提到 `_ensure_xdg_runtime` 之后、写窗口命令之前。原因：上一轮残留的 `gui_cmd/*.sh` 会被 `desktop.sh` 的 autostart 直接执行，可能在预检之前就把浏览器拉起来（看起来就是「没检查扩展就打开浏览器」） |
| **三处兜底日志/兜底动作（23:12 补）** | `SC_EXT_UPDATE=0`、缺 `sc_deploy.py`、缺 `prepare_ext_dir` 三种「静默跳过」全改成明确日志；并在 `prelaunch_accounts` 前判断「这次没拿到任何本地版本」就同步补做一次（`开跑前兜底`），不带着未对齐的目录开浏览器 |

`sc_deploy.py`（2467 行，MD5 `e7d21b3b`）

| 改动 | 说明 |
|---|---|
| **新增 `prepare_ext_dir(ext_dir, force=True)`** | 无 port / 无 ext_id 的纯本地预检：查线上最新 → 本地落后就走加速站下 `scriptcat-v<ver>-chrome.zip` → `install_ext_zip()` 就地解包（沿用 `_swap_ext_dir`，`/app/extensions` 是挂载点也不会 EXDEV）。返回 `{ok, changed, before, after, latest, verified, zip, stale, note}`；`ok` 且 `verified=True` 才代表「本地就是线上最新」 |
| **新增 `--prepare-ext`** | 只刷本地目录、不启动浏览器：`python3 sc_deploy.py --prepare-ext [--ext 目录]`。排查「到底能不能下、解到哪」时用，比拉起 4 个浏览器快得多 |

### 现在的日志长这样

```
🧩 扩展包预检（进程启动）：/app/extensions/scriptcat
   · 本地 v1.4.0 → 线上最新 v1.5.2，开始下载并解包（加速站）…
   · 下载通道：ghfast.top（4.9 MB）
   · 已覆盖解包目录（就地替换，不移动挂载点）：v1.4.0 → v1.5.2
  ✅ 已下载并解包到本地目录：v1.4.0 → v1.5.2（线上最新 v1.5.2）
     · 浏览器起来后只比「已装版本 vs 这个本地目录」，一致就直接检查脚本
...
🧩 扩展包预检（开跑前复核）：/app/extensions/scriptcat
  ✅ 本地脚本猫扩展已是最新 v1.5.2（线上最新 v1.5.2）
🧩 开浏览器前的本地扩展版本：v1.5.2（线上最新 v1.5.2）
🖥️  正在启动 Chromium …
🧩 检查账号 xxx 的脚本猫扩展/脚本（CDP 9222）...
🧩 开跑前校准：本地扩展包 v1.5.2（线上最新 v1.5.2） → 逐账号比对浏览器扩展 → 检查脚本更新
  ✅ 账号 xxx 扩展 v1.5.2 与本地目录一致（线上最新 v1.5.2），继续检查脚本
  🔎 账号 xxx 脚本已是最新 v0.81
🧩 开跑前校准结束，放行任务（本次运行不再重复检查）
```

真升级过的情况会多两行：

```
  🔄 账号 xxx 扩展 v1.4.0 < 本地目录 v1.5.2 → 重载扩展让浏览器读新文件…
  ✅ 账号 xxx 扩展已对齐本地 v1.5.2（1.4.0 → 1.5.2）
```

### 怎么验证改对了

1. **启动最先看到 `🧩 扩展包预检（进程启动）`**，且它在任何 `🖥️ 正在启动 Chromium` 之前 ——
   证明下载已经挪到浏览器之前，不再跟部署抢时间。
2. 紧接着一行是本机 `vX → 线上最新 vY` 或 `已是最新`。若出现 `⚠️ 线上最新版没取到`，
   说明 GitHub 两条通道都不通（可设 `SC_EXT_MIRROR` 或 `SC_EXT_WANT_VERSION`）。
3. 浏览器起来后**不该再出现** `🔎 账号 … 扩展 v1.4.0 < 线上最新 v1.5.2` 这种「跟线上比」的日志，
   只应有 `✅ 账号 … 扩展 v1.5.2 与本地目录一致` 或 `🔄 … 已对齐本地` ——
   证明浏览器侧只跟本地目录比。
4. 校准结束那行出现之后才会有脚本的 `⏰ 定时唤醒：开始本轮任务`；若顺序颠倒，说明 hold 没生效。
5. 文件指纹：`md5sum zy.py sc_deploy.py` 应为 `bd5d2527…` / `e7d21b3b…`，行数 4522 / 2467。
6. 想单独验「能不能下、解到哪」：`python3 sc_deploy.py --prepare-ext`（不需要浏览器），
   正常输出 `· 下载通道：ghfast.top（x.x MB）` + `→ OK v1.4.0 → v1.5.2（线上最新 v1.5.2）`。

---

## v0.81 · 2026-11-22

启动后 100 秒才提示「扩展需要升级」，而且升级时脚本早就开跑了。这一版把「比对提前到部署阶段」+「18 点后 hold 真正生效」，升级挪到脚本开跑之前。

### 现象

22:40 那次任务：

```
22:40:26 | 🚀 并发拉起 4 个账号的浏览器
22:40:36 | 🧩 检查账号 long 的脚本猫扩展/脚本（CDP 9222）...     ← 开始串行部署
22:41:36 | ✅ 已登录，账号匹配（2527****@qq.com）                ← 第 4 个账号才部署完
22:42:07 | 🧩 开跑前版本校准（脚本猫首轮心跳已到）                 ← 才刚开始比对
22:42:09 |   🔎 账号 marvin 扩展 v1.4.0 < 线上最新 v1.5.2 → 需要升级
22:42:09 | ⏳ 账号 long、marvin 正在执行本轮任务，等这一轮跑完再校准（最多等 90 秒…）
```

而脚本这边早在 22:41:04 就开跑了：

```
[22:41:04] [long] ⏰ 定时唤醒：开始本轮任务（后台上下文）
[22:41:05] [long] 🕒 今天最后一个执行点：本轮预算放宽到 45 分钟…
```

计划里明明写着「⏸️ 已置『暂缓开跑』（900 秒内失效）」，脚本却完全无视。

### 根因（三处）

1. **18 点后 hold 失效**（最要命）。`refreshPlanHold()` 第一行就是
   `if (>= PLAN_CUTOFF_MIN) return;` —— 18 点后直接不读了。于是「暂缓开跑」在 18 点后等于不存在，
   脚本每分钟敲门都放行、立刻开跑；zy.py 想升级就只能等「轮次空窗」，而连续模式下空窗永远不来。
2. **比对要等 4 个账号的心跳到齐**。`_pre_task_calibrate` 的等待条件是
   `len(ready) >= len(targets)`，实测多花 30 秒。但比对是**纯只读**（读已装版本 + 查线上），
   跟脚本加载完没加载完毫无关系。
3. **5MB 安装包串在升级里下**。原先要等校准阶段才开始下载，走加速站 22~65 秒。

### 改了什么

`zy.js`（0.80 → 0.81，13088 行，MD5 `6be37bd4`）

| 改动 | 说明 |
|---|---|
| **新增 `fetchPlanHold()`** | 只读计划 JSON 的 `hold` / `holdUntil` 两个字段，与排程区间完全解耦。18 点后 `todayPlan` 走 continuous、`fetchRunPlan` 的区间会被 clamp 掉，但 hold 照样能读到 |
| **`refreshPlanHold()` 不再 18 点后跳过** | 改调 `fetchPlanHold()`。18 点后每次敲门都会查（30 秒节流），命中 hold 就打 `⏸️ zy.py 正在安装/校准脚本猫（还有 N 秒失效）：本次暂不开跑` |
| **读不到就退避 5 分钟** | 18 点后每分钟都走这条路，zy.py 一挂，三个端口 × 5 秒超时 = 每次敲门白等 15 秒。失败落盘 `Config.holdFailAt`，5 分钟内不再试，只信已有的 `planHoldUntil`（它会自己到期） |

`zy.py`（4479 行，MD5 `3fd54475`）

| 改动 | 说明 |
|---|---|
| **比对提前到部署阶段** | `launch_browsers` 里每个账号 `_ensure_script_deploy` 之后立刻起 probe 线程，结果进 `_EXT_PROBES`。第一个账号部署完（启动后十来秒）就打 `🔎 账号 long 扩展 v1.4.0 < 线上最新 v1.5.2 → 需要升级` |
| **不再等首轮心跳** | `_pre_task_calibrate` 删掉等心跳的循环，只 join 部署阶段的 probe 线程；校准阶段复用 `_EXT_PROBES`，只补做缺的账号（不重复比对、不重复打日志） |
| **顺手预热安装包** | probe 判定 need 就起一个后台线程 `prefetch_ext_zip()`，跟「部署后面 3 个账号」并行下载；4 个账号只下一个包 |
| **`SC_CALIB_WAIT_SEC` 标废弃** | 变量保留（不打断既有 .env），读进来不再参与判断 |

`sc_deploy.py`（2313 行，MD5 `122a1cf2`）

| 改动 | 说明 |
|---|---|
| **新增 `prefetch_ext_zip()`** | 复用 `_shared_pkg()` 的进程内缓存，只下不装；失败不抛（安装阶段会再试） |

### 前后对比（同一次 22:40 启动）

| 节点 | v0.80 及以前 | v0.81 |
|---|---|---|
| 第一次出现「需要升级」 | 启动后 101 秒（22:42:07） | 启动后约 15 秒（第一个账号部署完） |
| 校准开始 | 22:42:07（等 4 个心跳齐） | 22:41:36（最后一个账号部署完，立刻） |
| 下载 5MB | 22:42 之后才开始 | 22:40:43 随 probe 一起开始，与部署并行 |
| 脚本会不会被掐断 | 会（22:41:04 已开跑，hold 无效） | 不会（hold 生效，脚本在 `⏸️ 暂不开跑` 里等） |
| 放行时刻 | 22:43:39 之后（等 90 秒空窗才硬升） | 升级完成后立刻 |

### 怎么验证改对了

1. 启动后**十几秒**就该看到 `🔎 账号 xxx 扩展 vA < 线上最新 vB → 需要升级`，不用等 4 个账号全齐。
2. 校准那行从 `（脚本猫首轮心跳已到）` 变成 `（浏览器部署完成，扩展比对已在部署阶段做掉）`。
3. **不应再出现** `⏳ 账号 x、y 正在执行本轮任务，等这一轮跑完再校准（最多等 90 秒）`。
4. 18 点后启动时，脚本侧应出现 `⏸️ zy.py 正在安装/校准脚本猫（还有 N 秒失效）：本次暂不开跑` —— 这条一出现就说明 hold 终于生效了；以前 18 点后永远看不到它。
5. 校准结束时脚本侧应有 `🔓` 放行后的第一轮，且日志里没有「本轮跑到一半就没了」。

### 需要做的

- `zy.js` **必须重新发布到脚本猫商店 #6006**（第 1 条改动在脚本里，不发版就不会生效）。
- `zy.py` + `sc_deploy.py` 两个都要上传（只传一个会走「sc_deploy.py 版本过旧」告警）。
- 想立刻看扩展升级，容器里跑 `python3 zy.py --update-ext`。

---

## v0.80 · 2026-11-22

18 点后改成 **20 分钟节拍**（对齐本地 yh.js），并且每轮先盘点、全空就收尾——不再每分钟开一轮、轮轮把全部阶段重打一遍。

### 现象

22:06 那次任务（脚本还是 v0.78），四个账号在 8 分钟里各跑了 4~5 轮：

```
[22:08:07] [joe] ⏰ 定时唤醒：开始本轮任务（后台上下文）
[22:08:07] [joe] 🕒 今天最后一个执行点：本轮预算放宽到 45 分钟（平时 20 分钟）…
[22:09:39] [joe] 🕒 本轮结束（用时 2 分钟），今日 0 个执行点已全部跑完
[22:10:08] [joe] ⏰ 定时唤醒：开始本轮任务（后台上下文）   ← 29 秒后又一轮
[22:12:49] [joe] ⏰ 定时唤醒：开始本轮任务（后台上下文）
[22:14:14] [joe] 🕒 本轮结束（用时 1 分钟）
```

而每一轮都在重跑：签入 → 面板查询 → 桌面专属任务 → 月度计划 → 连签 → 每日活动 → 国际版 → 领取积分 → 二次扫描 → Edge。这些任务几小时前就全完成了，日志自己也写着「✅ 阅读任务已完成（已验证 30/30）」「✅ 搜索配额已满 PC: 60/60」「✅ 活动卡片已完成」。

### 根因：三个问题叠在一起

1. **18 点后没有节拍。** `hitWakePoint` 在 18 点后对每次敲门都回 `hit`，`@crontab` 又是每分钟一次 → 理论上每分钟都能开一轮。
2. **一轮结束得太快，判死阈值又太短。** 轮末 `state("done")`，`isBusy()` 用的 `RUN_STALE` 是 2 分钟 → 下一分钟敲门就认为「没有一轮在跑」，直接开新一轮。
3. **每轮都从签入开始跑完整流程。** 没有一个「先盘点、全空就别跑」的闸门，所以哪怕今天全做完了，每轮照样打十几次接口、花 25~40 秒。

对照本地 yh.js：它的 `@crontab` 是每 20 分钟一次，一轮 1~2 分钟，天然就是「20 分钟检查一次」。本脚本是每分钟敲门，就必须自己补一道节拍。

### 改了什么

`zy.js`（0.79 → 0.80，13050 行，MD5 `c411dff4`）

| 改动 | 说明 |
|---|---|
| **18 点后 20 分钟节拍**（`AFTER18_IDLE_MS`） | 两轮之间至少隔 20 分钟，**从上一轮结束算**（`Config.lastRoundEndAt`，`finishRound` 里落盘）。节拍没到就静默等，日志 10 分钟最多一条：`💤 18 点后节拍未到：上一轮结束才 1 分钟，19 分钟后再开一轮（20 分钟一次）` |
| **轻量闸门**（`runAll` 里盘点前置） | Token 就绪后、**读余额之前**先盘点（只读 2~3 个接口）。全空就直接收尾，**连签入、读余额、开 CDP、汇总都不做**：`✅ 盘点：搜索 60/60 … · 其他活动 ✅ 全部完成` + `💤 今日任务已全部完成，本轮不执行任何节点` |
| **续跑标记只管 18 点前** | `Config.needMore` 18 点后不再写、也不再认（含 18 点前残留的、30 分钟有效的那些），18 点后统一走节拍。否则残留标记会绕过节拍，又变成每分钟一轮 |
| **日志口径** | 18 点后不再打「今天最后一个执行点：预算放宽到 45 分钟」（那会儿根本没有执行点），改成 `🕒 18 点后连续模式：本轮预算 60 分钟（20 分钟节拍；盘点为空就直接收尾，没做完按节拍继续）` |
| **收工夹紧覆盖 18 点后** | `runNodes` 按 `untilMin` 收缩本轮的条件去掉「18 点前」限制：zy.py 顺延到 23:59 时，23:30 开一轮 60 分钟会被关浏览器腰斩 |
| **18 点后仍读一次计划** | `ensureRunPlan` 原来 18 点后直接返回（不拉计划），于是**读不到 untilMin**，收工夹紧拿不到值。现在只拉一次、只用它的收工时刻，不排点 |

### 效果（22:06 那次如果跑的是这一版）

```
[22:08:07] [joe] 🕒 18 点后连续模式：本轮预算 60 分钟（20 分钟节拍…）
[22:08:09] [joe] 🧾 任务盘点：搜索 60/60 ✅ · 阅读 30/30 ✅ · 其他活动 ✅ 全部完成
[22:08:09] [joe] 💤 今日任务已全部完成，本轮不执行任何节点（签入/领奖/CDP 也不再重跑）
[22:28:10] [joe] 💤 18 点后节拍未到…（或到点后同样两行盘点）
```

从「8 分钟 5 轮 × 十几次接口」变成「20 分钟 1 次盘点 × 2~3 个接口」。

### 怎么验证改对了

1. 18 点后日志里应该**再也看不到**「今天最后一个执行点：本轮预算放宽到 45 分钟」。
2. 同一个账号相邻两轮的「⏰ 定时唤醒：开始本轮任务」时间差应 ≥ 20 分钟；中间只有最多每 10 分钟一条 `💤 18 点后节拍未到`。
3. 任务全完成时，一轮里应该只有 `🧾 任务盘点` + `✅ 盘点：…` + `💤 今日任务已全部完成` 三行，**没有** `✅ 签入已完成`、`📊 初始积分`、`🖥️ 扫描桌面奖励应用专属任务`。
4. 如果 18 点前还有活没做完，行为不变（执行点 + 续跑标记照旧）。

### 补丁（同日）：扩展更新一条都没执行

上面那些改完之后，22:06 那次任务日志里仍然只有：

```
22:07:02 | INFO |    ✅ ScriptCat v1.4.0 [ENABLED] allowed=True/effective=True
22:07:06 | INFO |    ✅ 脚本已安装 — 微软积分（优化版） v0.78
22:08:30 | INFO | 🧩 开跑前版本校准（脚本猫首轮心跳已到）：…
22:08:30 | INFO | ⏳ 账号 joe 正在执行本轮任务，等这一轮跑完再校准（最多等 300 秒…）
22:13:30 | INFO | ⏭️ 仍有一轮没跑完，本次跳过版本校准
```

`🔎 脚本猫扩展已是最新 v…（线上最新 v…）`、`⬆️ 扩展已更新`、`⚠️ 线上最新版未取到`
这三条一条都没有 —— 说明 `_ensure_ext_latest` **一次都没被调用**，扩展自然一直停在 1.4.0。

**根因**：`_pre_task_calibrate` 里先 `_wait_rounds_idle(300)`，等不到「轮次空窗」就
`return` 整段跳过。18 点后是连续模式、一轮接一轮，空窗几乎不出现 → 300 秒必然超时 →
整个校准（扩展 + 脚本）永远不执行。这是死循环：越忙越不校准，越不校准版本越旧。

**改了什么**（`zy.py` 4,444 行 MD5 `5fc1a53a` · `sc_deploy.py` 2,297 行 MD5 `a492b7ac`）

| 改动 | 说明 |
|---|---|
| **扩展比对前置且只读**（`_ext_probe`） | 读已装版本 + 查线上最新，两次只读请求，**不需要轮次空窗**。4 个账号并发但线上版本只查一次（锁内复用） |
| **等不到空窗也照做** | `_wait_rounds_idle` 从「等不到就不做」改成「只等 90 秒（`SC_EXT_UPGRADE_WAIT`），等不到照旧校准」。代价最多是掐断当前这一轮（任务幂等，下一轮重做），比「永远不更新」划算 —— 脚本版本校准同理，以前也是被这一句一起跳过的 |
| **线上版本三条通道**（`ext_latest`） | ① `api.github.com`（有 assets 字段，最准）→ ② `github.com/<repo>/releases/latest` 的 302 拿 tag + `expanded_assets` 页面解析真实资产名（国内 api 常被 403/限流，网页跳转通常能过）→ ③ `SC_EXT_WANT_VERSION=1.5.2` 显式钉版本（两条网络都废时） |
| **资产名别再猜** | 官方包实际叫 `scriptcat-v1.5.2-chrome.zip`（**带 v**）。兜底构造时先 HEAD 探「带 v / 不带 v」两种命名，能通的才用 |
| **解包目录加锁 + 幂等** | 4 个账号共用同一个 `/app/extensions/scriptcat`，并发解包会互相覆盖。现在按目录加锁，只让第一个真解包，其余账号拿到「已是 v1.5.2」直接去 reload 自己的浏览器 |
| **只读挂载给可操作提示** | 目录不可写时除了报原因，再补一行 `chmod -R u+w /app/extensions` 或改 `SC_EXT_DIR` 的说明 |

**本地实测（不是推断）**：临时目录里放一个 1.4.0 的 manifest，走完整升级链：

```
装前磁盘版本: 1.4.0
线上: 1.5.2 zip: https://github.com/scriptscat/scriptcat/releases/download/v1.5.2/scriptcat-v1.5.2-chrome.zip
  · 下载通道：ghfast.top（5.1 MB）
  · 已覆盖解包目录：v1.4.0 → v1.5.2（原目录备份 scriptcat.bak-1795357754）
安装结果: True   耗时 22.4 秒
装后磁盘版本: 1.5.2
```

**跑起来后怎么确认**：

1. 4 个账号每个都应出现一行 `🔎 账号 xxx 脚本猫扩展已是最新 v1.5.2（线上最新 v1.5.2）`
   或 `⬆️ 账号 xxx 脚本猫扩展已更新：v1.4.0 → v1.5.2（来源：GitHub 官方包）`。
2. **不该再出现** `⏭️ 仍有一轮没跑完，本次跳过版本校准`。
3. 若出现 `⚠️ 线上最新版未取到`，看它后面的原因：api 被限流会走网页跳转，两条都不通就设
   `SC_EXT_WANT_VERSION=1.5.2` 再跑一次。
4. 想立刻验证、不等下次任务：容器里执行 `python3 zy.py --update-ext`（强制查线上最新 + 逐账号升级）。


---

## v0.79 · 2026-11-22

一轮改成**节点式**执行：一个节点只做一种任务（全搜索 / 全阅读 / 其他活动全做完），节点之间停 1~3 分钟随机；每个节点开头先盘点还剩什么，做完的直接跳过；本轮没做完就留续跑标记，下一声敲门接着做，不再干等下一个执行点。

### 现象

`long` 账号 21:17~21:36 那段日志（v0.78 之前的脚本）：

```
🔴 本轮已到 20 分钟上限，每日活动交给下一轮
🟡 阅读到点交班，还剩 8 篇交给下一轮（当前节拍 180 秒）
♻️ 确实停了 / 🔴 运行锁已被其它上下文接管 / ⏳ 另一个上下文正在运行任务
```

20 分钟只涨 3 分。逐条对着时间戳看，是三个问题叠在一起：

1. **一轮只够干一件事，但一轮里塞了十件事。** 一轮 20 分钟硬截断，前面还有 25~40 秒固定开销（出口检测 / 换 Token / 读余额 / 清标签页）。阅读一篇要一个 `otherSpan` 节拍（默认 180 秒），20 分钟理论最多 6 篇，实际只够 2~3 篇；搜索一次要 1~2 分钟，10 次就把窗口吃光。
2. **搜索和阅读混在同一个窗口里抢预算。** 搜索先跑，跑完剩下的几分钟才轮到阅读；阅读又有个自己叠的 8 分钟上限，于是日志里天天是「还剩 8 篇交给下一轮」，一天下来阅读永远差几篇。
3. **每轮无脑重跑所有阶段。** 月度计划、桌面周任务、连签、国际版、领取积分即使当天早就做完了，下一轮照样把所有接口再打一遍——这些请求不产生任何积分，只白占时间、还多一次风控面。

### 改了什么

`zy.js`（0.78 → 0.79，12962 行，MD5 `555e0d4b`）

| 改动 | 说明 |
|---|---|
| **节点式执行**（`runNodes`） | 一个节点 = 一个 20 分钟窗口（沿用原来的轮预算）。节点类型只有三种：`search`（整节点全搜索）、`read`（整节点全阅读）、`other`（其他活动一次全做完）。**搜索和阅读绝不混在同一个节点**——要么整节点都在搜，要么整节点都在读 |
| **节点之间停 1~3 分钟**（`waitNodeGap` / `Config.nodeGapMin` / `nodeGapMax`） | 默认 60~180 秒随机；分段等（每 5 秒确认一次这轮还活着），被强制收尾能立刻退出 |
| **每轮 / 每节点先盘点**（`surveyTasks`） | 打一行「🧾 任务盘点：搜索 45/150（还差 105 分）· 阅读 12/30（还差 18 分）· 待做：活动卡片 / 连签」+「🧭 本轮节点计划」。盘点只读接口和当天标记，不产生任何「做任务」的请求 |
| **做完的不再重复** | 新增当天完成标记：`Config.monthlyDoneDate`（月度全清）、`Config.desktopWeekDoneDate`（周任务当天无待办）、`Config.streakDoneDate`（连签全 done）、`Config.claimCleanAt`（待领 30 分钟内刚确认清空）。已有的 `dailySetDoneDate` / `promosDate` / `intlDailyDate` 继续用。命中就打一行「✅ xxx 今日已完成，跳过（不重复…）」直接过 |
| **其他活动一次做完**（`runOtherNode`） | 桌面周任务 → 月度 → 活动卡 → 连签 → 每日活动 → 国际版 → 领奖 → 二次扫描 → Edge，全在一个 other 节点里跑完。活动卡今日已完成时连「二次扫描」也跳过 |
| **阅读节点给满 20 分钟** | 去掉原来叠的 8 分钟上限；`readTimes` 2 → 6、`promosTimes` 2 → 6（节点模式下同一类型会连进两个节点，旧上限会把第二次直接 return 掉，被误判成「没进展」） |
| **搜索不再「分散到全天」** | `spread` 强制关闭：不再按剩余轮数随机分摊、不再整轮跳过。搜索节点就是把 20 分钟全用来搜，搜到配额满或节点到点 |
| **续跑标记**（`Config.needMore`） | 本轮结束时盘点仍有待做、且本轮确实推进过（配额/阅读进度涨了或其他待做项变少），就落一个标记。下一声敲门（1 分钟内）识别到直接开跑，**不占执行点**，30 分钟有效。18 点前也不用干等下一个执行点 |
| **防空转刹车** | 同一类型连续两个节点都没有进展（配额不涨 / 待做项不减少）就不在本轮再排它，日志「连续两个搜索节点配额都没涨…先做别的」，交给下一轮 |
| **心跳硬上限** | 原来等于轮预算 + 20 分钟；节点会串起来后改成「一轮总上限 6 小时 + 10 分钟」，真正的卡死由「15 分钟没进展」兜底 |
| **让路先看心跳，不再每分钟探活** | 以前每个到点的敲门都要等 42 秒探活（两个心跳周期）才判断「上一轮还在跑」。节点化后一轮最长 60 分钟、18 点后又是每分钟敲门，同一轮要被探活十几次。现在 90 秒内还有心跳就直接让路，日志节流成 10 分钟一条 |
| **计划撒点跟着轮长走** | 执行点间隔 `MIN_GAP` 15 → **70 分钟**（≈ 一轮 60 分钟 + 收尾），点数 `MAX_POINTS` 20 → **9**、`MIN_POINTS` 10 → **3**，点数按区间长度自动算：9:00~18:00 约 8 个、13:00 才开机约 5 个、只剩 70 分钟时 2 个。旧参数（15 分钟一个点）是「一点跑 20 分钟」时代的产物，留着会让命中一个点后接下来 3~4 个点全在循环里被让路。`PLAN_VER` 10 → 11，旧排程当天自动重建 |
| **节点循环不越过收工线** | 一轮从 20 分钟拉长到 60 分钟后，「17:20 命中执行点 → 跑到 18:20」会越过 zy.py 的收工时刻被强行关浏览器，正在读的那篇文章/那一次搜索直接白丢。现在开跑时先看 `untilMin`，离收工不足 60 分钟就按剩余时间收缩本轮，并打一行 `⏳ 离收工（17:40）还有 20 分钟，本轮节点循环按这个长度收缩` |
| **汇总口径** | 每日活动没进 other 节点（盘点判定已完成）也算达标，否则「今天早做完了」会被算成差一项、每轮白跑一遍 |

### 和计划（执行点）的关系

计划**没有被绕过**，仍然负责三件事：几点开机（`startAt`）、几点收工（`untilMin`）、在「开机 + 5 分钟 ~ min(收工-10, 18:00)」之间撒执行点。**撒点参数同步改成了「一轮的长度」**：间隔 70 分钟、点数 3~9（9:00~18:00 约 8 个，13:00 才开机约 5 个，只剩一个多小时则 2 个），点与点首尾相接。改的是「点有多密」+「命中一个点之后跑多久」：

| 场景 | 改造前 | 改造后 |
|---|---|---|
| 命中普通执行点 | 硬跑 20 分钟，到点截断，剩下的交给 15 分钟后的下一个点 | 命中后进入节点循环，最多连续跑 60 分钟（3 个 20 分钟节点 + 2 次 1~3 分钟间隔），做到盘点为空才停 |
| 循环期间撞上后面的执行点 | —— | 该点被 `hitWakePoint` 标记已用并在日志里让路（`上一轮还在执行中…本分钟静默让路`）。**执行点变成「最晚开工时刻」，不是「必须单独跑一轮」**。间隔拉到 70 分钟后这种让路从「每轮撞 3~4 次」降到「偶尔撞 1 次」 |
| 本轮没做完 | 干等下一个执行点（可能几十分钟） | 落 `Config.needMore` 续跑标记，下一声敲门（1 分钟内）直接接，不占执行点，30 分钟有效 |
| 当天最后一个执行点 | 预算放宽到「离收工还剩多久」（最多 45 分钟） | 同一套放宽逻辑保留，上限提到 **60 分钟**（= 一串节点），另外节点循环本身还会被 `untilMin` 夹住，不会跑过收工线 |
| 18:00 之后 | 计划不排点，脚本不动（等不到命中） | `todayPlan` 直接返回 `mode:"continuous"`，`hitWakePoint` 每次敲门都放行 → 一轮接一轮做到今天做完；18 点后**第一次**敲门先等 3 分钟避开 zy.py 的扩展校准 |
| 计划接口读不到 | 回退到上午/下午/全天的固定区间 | 同样回退（起点改为「本账号实际启动时刻」，上界仍是 18:00），不受节点化影响 |

一句话：**执行点决定「最晚什么时候可以开跑」，节点数决定「一次跑多久」**。两者都按「一轮 ≈ 60 分钟」对齐，所以计划表上一天 8 个点左右、实际是 8 段连续的作业时间，中间只隔 10 分钟收尾余量。不要为了多跑而加执行点 —— 加点是没用的，点多只会在循环里被让路。

新增面板配置（`Config`）：

| 键 | 默认 | 作用 |
|---|---|---|
| `nodeGapMin` | 60 | 节点间隔最小值（秒） |
| `nodeGapMax` | 180 | 节点间隔最大值（秒），与最小值之间随机取 |
| `spread` | false | 节点模式下不生效，保留只为兼容旧配置 |

### 怎么验证改对了

跑起来后按顺序看这几行：

1. **一进来就有盘点**（以前没有）：
   ```
   🧾 任务盘点：搜索 45/150（还差 105 分）· 阅读 12/30（还差 18 分）· 待做：活动卡片 / 连签 / 待领积分
   🧭 本轮节点计划：搜索 → 阅读 → 其他活动（每个节点最多 20 分钟，节点之间停 1~3 分钟）
   ```
2. **节点是分开的，不混**：先 `🚦 进入搜索节点（第 1 个，最多 20 分钟）`，节点里只有 `🔍 [PC] 第 N 次搜索`，**不会出现 `📖 阅读文章`**；搜索结束后才 `⏳ 搜索：节点间隔 1.8 分钟（108 秒，1~3 分钟随机）` 再 `🚦 进入阅读节点`。
3. **做完的会跳过**（以前每轮都重跑）：
   ```
   ✅ 活动卡片今日已完成，二次扫描跳过（不重复扫描）
   ✅ 连签今日已完成，跳过（不重复检查）
   ✅ 每日活动今日已完成，跳过（不重复发现/领取）
   ✅ 桌面专属任务今日已完成，跳过（不重复提交）
   ✅ 月度计划今日已完成，跳过（不重复请求）
   ✅ 待领积分 12 分钟前刚确认清空，跳过
   ```
4. **没做完会接着做，不空等**：
   ```
   🔁 本轮结束时仍有待做（活动卡片），已留下续跑标记：下一声敲门直接接着做（不占执行点）
   🔁 续跑：上一轮结束时还有任务没做完，本次敲门直接接着做（不占执行点）
   🕒 本轮结束（用时 58 分钟），下一个执行点 …；已留续跑标记，下一声敲门（1 分钟内）接着做，不占执行点
   ```
5. **全做完就彻底停**：`✅ 盘点结果：今日任务已全部完成，本轮不再重复执行任何节点`，之后每轮只有盘点那一行，不再有任何任务请求。

对照项：日志里应该**再也看不到**「本轮已到 20 分钟上限，xxx 交给下一轮」和「阅读到点交班，还剩 N 篇交给下一轮」——这两句已经换成了「节点」口径。

---

## v0.78 · 2026-11-22（仅 zy.py / sc_deploy.py）

扩展版本判断改成**跟线上最新版比**，不再拿磁盘里那份当标尺；落后时走 GitHub 加速站下载官方包，覆盖解包目录后 reload。`zy.js` 不变（仍是 0.78）。

### 现象

```
2026-11-22 21:19:28,487 | INFO |   🔎 账号 marvin 脚本猫扩展已是最新 v1.4.0
2026-11-22 21:19:28,489 | INFO |   🔎 账号 long 脚本猫扩展已是最新 v1.4.0
2026-11-22 21:19:28,494 | INFO |   🔎 账号 joe 脚本猫扩展已是最新 v1.4.0
2026-11-22 21:19:28,495 | INFO |   🔎 账号 Dean 脚本猫扩展已是最新 v1.4.0
```

而线上最新是 **v1.5.2**。日志说「已是最新」，实际落后两个版本。

### 根因：判断标尺选错了

旧 `ensure_ext_current()` 只做一件事——比对「浏览器里已装版本」和「磁盘解包目录 manifest 里的版本」：

```python
if disk:                      # 容器镜像自带 /app/extensions/scriptcat，manifest 写着 1.4.0
    if dt <= bt:              # 1.4.0 <= 1.4.0  → 成立
        res["ok"] = True
        return res            # 直接返回，日志打「已是最新」
```

镜像里那份解包目录本身就是 1.4.0，已装也是 1.4.0，两个 1.4.0 相比自然相等 → **永远得出「已是最新」**。它从头到尾没问过「线上是多少」。

更关键的是：容器里装的 `eflkdikabffkjhhndpmlggcgiifnjbdk` 是**解包扩展**（ID 由目录路径哈希算出），manifest 里没有 `update_url`，`chrome.developerPrivate.autoUpdate` 对它**无效**——点「更新」什么也不会发生。所以只要磁盘目录不换，扩展就永远停在 1.4.0。

### 改了什么

`sc_deploy.py`

| 新增 | 作用 |
|---|---|
| `ext_latest()` | 去 GitHub Releases 查脚本猫最新版（`scriptscat/scriptcat`），拿到版本号 + `scriptcat-<ver>-chrome.zip` 下载地址。进程内 + 落盘缓存 30 分钟，4 个账号共用一次查询；网络失败时退回过期缓存并标 `stale` |
| `_ver_cmp()` | 版本比较，`1.4` 与 `1.4.0` 视为相等（旧代码用元组直接比会误判） |
| `_download_file()` | **GitHub 加速站优先**：默认按 `ghfast.top` → `ghproxy.net` → `gh-proxy.com` → 直连 的顺序试，任一个失败换下一个；下载完校验是不是真 zip（防加速站返回错误页） |
| `_shared_pkg()` | 同一进程 4 个账号共用一个安装包：第一个下载，其余等它下完直接用（否则 4 份 5MB 并发下载既慢又容易被加速站限流） |
| `install_ext_zip()` | 下载官方 zip → 校验包内 manifest 版本 == 线上版本 → 解到 `<目录>.new` → 旧目录改名 `.bak-<时间戳>` → 新目录就位。任一步失败回滚，原目录不动 |
| `_wait_ext_version()` | reload / 商店更新后轮询等版本落定（Chrome 更新是异步的，立刻读常常还是旧值） |

`ensure_ext_current()` 重写为三态判定：

| 情况 | 动作 | 日志 |
|---|---|---|
| 已装 < 线上最新 | 覆盖解包目录 + reload；解包通道不通则点商店更新并等 20 秒 | `⬆️ 扩展已更新 v1.4.0 → v1.5.2` |
| 已装 ≥ 线上最新 | 才算最新（磁盘目录若更高仍 reload） | `🔎 已是最新 v1.5.2（线上最新 v1.5.2）` |
| 线上版本查不到 | 只做磁盘比对，`verified=False` | `⚠️ 线上最新版未取到，本次无法判断是否最新` |

第三种情况是重点：**查不到就不许下结论**，不再有「假的最新」。

`zy.py`

- `_ensure_ext_latest()` 按上表四态打日志，落后且升级失败时打 `⚠️ 扩展落后：已装 v1.4.0 < 线上最新 v1.5.2`，不再含糊成「已是最新」。
- 扩展换版后补一次「允许用户脚本」+「静默更新非重大变更」，再等 4 秒读脚本——跨版本升级可能重置 Chrome 侧的开关，不补的话脚本会读不到。
- `--update-ext` 传 `force_latest=True`，手动更新不吃缓存。

新增环境变量

| 变量 | 默认 | 说明 |
|---|---|---|
| `SC_EXT_REPO` | `scriptscat/scriptcat` | 版本来源仓库 |
| `SC_EXT_MIRROR` | `https://ghfast.top/,https://ghproxy.net/,https://gh-proxy.com/` | GitHub 加速站，逗号分隔按顺序试；置空或 `off` 只直连 |
| `SC_EXT_AUTOINSTALL` | `1` | 落后时自动下载覆盖；`0` 只报告不动手 |
| `SC_EXT_LATEST_TTL` | `1800` | 线上版本查询缓存秒数 |

### ⚠️ 一个前提：解包目录要可写

覆盖扩展目录需要写权限。容器里 `/app/extensions/...` 若是只读挂载，升级会**如实失败**（原目录保持不动，日志写「扩展目录所在路径不可写…把 SC_EXT_DIR 指到可写目录」）。这时把 `SC_EXT_DIR` 指到 `/data` 下的可写目录即可。

首次升级会保留一份备份 `scriptcat.bak-<时间戳>`（只留最近一份），确认没问题后可自行删除。

### 影响文件

| 文件 | 行数 | MD5（前 8 位） |
|---|---|---|
| `zy.js` | 12,505 | `7e54dca9`（**未改动**，仍 0.78） |
| `zy.py` | 4,329 | `35552dbc` |
| `sc_deploy.py` | 2,162 | `a3664e3c` |

### 怎么验证改对了

- 有新版时，校准阶段应出现：
  ```
  🧩 开跑前版本校准（脚本猫首轮心跳已到）…
    · 已装 v1.4.0，线上最新 v1.5.2 → 落后，开始升级
    · 通道 ghfast.top 不可用（…），换下一个…          ← 只有失败时才出现
    · 下载通道：ghfast.top（5.1 MB）
    · 已覆盖解包目录：v1.4.0 → v1.5.2（原目录备份 scriptcat.bak-…）
    · 覆盖并重载完成：浏览器里 v1.5.2
    · 账号 long 扩展刚换版（v1.4.0 → v1.5.2），重新确认「允许用户脚本」与静默更新…
  ⬆️  账号 long 脚本猫扩展已更新：v1.4.0 → v1.5.2（来源：GitHub 官方包）
  ```
  4 个账号并行校准时，「下载通道」只应出现**一次**，其余三个账号打「复用已下载的安装包」。
- 已是最新时，日志必须**同时带线上版本号**：`🔎 账号 long 脚本猫扩展已是最新 v1.5.2（线上最新 v1.5.2）`。只写「已是最新 v1.4.0」就是旧版代码。
- 网络不通时：`⚠️ 账号 long 扩展 v1.5.2：线上最新版未取到，本次无法判断是否最新`——这是正确行为，不是故障。
- 启动阶段那行 `✅ ScriptCat v1.4.0 [ENABLED]` 只是**如实打印当前装了什么**，不代表判断结论，看校准阶段那几行才算数。

---

## v0.78 · 2026-11-22

18 点以后不再用计划排点：**当天计划的最晚执行点固定在 18:00，过了 18 点脚本就一轮接一轮连续做，做到今天做完为止**；zy.py 的「收工顺延」也硬卡在当天 23:59，绝不跨 0 点。

### 改了什么

| 位置 | 旧行为 | 新行为 |
|---|---|---|
| `zy.js` 计划区间 | 撒点到「收工 - 30 分钟」，20:58 开机会排出 21:03~23:23 | 上界固定 `18:00`（含「区间退让」之后也要再卡一次），18 点前没有可用区间就不产生计划 |
| `zy.js` 18 点后 | 继续按执行点等，一轮一轮等下一个点 | `todayPlan` 直接返回「18 点后连续」空排程；`hitWakePoint` 每次敲门都算命中 → 上一轮跑完立刻接下一轮，直到今日完成 |
| `zy.js` 18 点后头 3 分钟 | 立刻开跑（若浏览器刚起来，会撞上 zy.py 的校准） | 先等 3 分钟（计划不排 18 点后 → 读不到 `hold` 标记，用这个窗口兜住启动校准），之后连续跑 |
| `zy.js` 回退分布 | 启动过晚时把收工线顺延到 23:00 继续撒点 | 顺延上限也压到 18:00，不再产出 18 点后的执行点 |
| `zy.py` 收工顺延 | 20:58 启动会写成**次日 00:00**（`runUntil` 跨天） | 与当天 23:59 取 min；距 0 点不足 10 分钟直接不启动浏览器 |

### 为什么改

用户要求：**18 点之后不用计划、直接按默认一直做，做到做完；计划不排 18 点后。**

原来是两层随机：zy.py 摇开机时刻，脚本在「开机 ~ 收工」之间再撒执行点。18 点后还按这个走，问题有两个——① 剩余时间不够，随机留白会把第一个点推到很晚，末点又贴着收工，实际跑不了几轮；② 跨天时收工写成次日 00:00，执行点和浏览器都可能跨过 0 点。

现在把 18:00 当作「计划模式的终点」：18 点前照旧（计划/回退 + 随机撒点，反检测行为不变），18 点后不再有点，敲门即跑，靠运行锁保证「一轮跑完再下一轮」。

### 影响文件

| 文件 | 行数 | MD5（前 8 位） |
|---|---|---|
| `zy.js` | 12,505 | `7e54dca9`（`@version` 0.76 → **0.78**，跨过未发布的 0.77） |
| `zy.py` | 4,287 | `6475bc2a` |
| `sc_deploy.py` | 1,726 | `eb0f4056`（不变，仍需与 `zy.py` 同目录、新版） |

### 怎么验证改对了

- 排程日志里的执行点**不会出现 18:00 之后的时间**；17:00 开机时最后几个点止于 18:00 前。
- 18 点前看到的还是 `🎲 本账号今日排程（…执行点…）：09:15 / 10:02 / …`。
- 到 18 点后第一次敲门会出现一条：
  `⏸️ 18 点后第一轮先等 3 分钟：给 zy.py 留出装扩展/校准的时间（计划不排 18 点后，读不到暂缓标记），之后一轮接一轮连续跑`
  之后每隔一轮就能在账号日志里看到 `⏰ 定时唤醒：开始本轮任务`，中间不再有「无执行点，静默跳过」。
- 18 点后起来的会话，排程日志不再打印 `🎲 …`（不撒点），`zy.py` 侧也不会再出现「收工顺延到 00:00」。

---

## v0.76 · 2026-11-22

修一个把整晚排程带偏的解析 bug：**收工时刻顺延到「次日 00:00」时，计划被判成「区间太窄」整份丢弃**，于是脚本沿用上一次会话的旧开机时刻，连带着 `hold` 闸门一起失效。

### 改了什么

| 位置 | 旧行为 | 新行为 |
|---|---|---|
| `zy.js` 解析计划 | `runUntil` 只取「时:分」，次日 `00:00` 解析成 0，比开机 20:58 还小 → 判「区间太窄」→ 丢弃 | 收工分钟 ≤ 开机分钟 = 跨天，按「今天 23:59 收工」处理，区间正常撒点 |
| `zy.js` 读不到计划的日志 | 只写「沿用本会话缓存的开机时刻 20:09」——既没原因，措辞也不对（那是**上一次会话**的） | 带失败原因：「本次读不到 zy.py 计划（计划写入于 20:09，早于本次浏览器启动 20:58 → 上一次会话的旧计划），沿用上次读到的计划：开机 20:09 → 收工 00:00」，10 分钟节流 |
| `zy.js` 计划新鲜度 | 只卡「20 小时内」 | 再卡一条：计划写入时刻早于本次浏览器启动 5 分钟以上 → 判为上一轮残留，丢弃 |
| `zy.js` 缓存复用 | 要求 `bootId` 相同，而 `bootId` 是 `performance.timeOrigin`，**脚本猫每次敲门都是新上下文，这个值每次都变** → 每分钟都重拉一次计划 | 跨上下文时改为「每 3 分钟允许复核一次开机时刻」，复核记录落盘（`Config.planTryAt`），不再是内存变量 |
| `zy.js` hold 查询节流 | 15 秒内存节流，跨上下文等于没有 | 落盘节流 30 秒（`Config.holdTryAt`） |
| `zy.py` 扩展校准 | `sc_deploy.py` 缺函数时 `return False`，调用方 `.get("changed")` → 4 条 `AttributeError: 'bool' object has no attribute 'get'` | 返回同形状 dict，并兼容旧版返回 bool |
| `zy.py` 计划自检 | 只验「能读到 JSON」 | 比对内容里的 `startAt`：端口上是上一轮残留实例时应答时当场告警，不再假通过 |

### 为什么改

线上 20:58 启动、`BING_RUN_SECONDS=36000` 超出当日剩余时间，zy.py 按「跑完再结束」把收工顺延到 **次日 00:00**：

```
2026-11-22 20:58:37 | 📋 任务计划：开机 20:58，收工 00:00；⏸️ 已置「暂缓开跑」（900 秒内失效）
2026-11-22 20:58:37 | ✅ 计划自检通过：脚本猫可从 http://127.0.0.1:47831/zy-run-plan.json 读取
[20:59:06] [long] 📋 本次读不到 zy.py 计划文件，沿用本会话缓存的开机时刻 20:09
[21:00:00] [long] 📋 本次读不到 zy.py 计划文件，沿用本会话缓存的开机时刻 20:09   ← 54 秒后又说一次
[21:00:10] [long] ⏰ 定时唤醒：开始本轮任务                                ← 开跑了
2026-11-22 21:00:22 | 🧩 开跑前版本校准（脚本猫首轮心跳已到）              ← 校准才开始
```

三个问题串成一条链：

1. **解析**：`runUntil="2026-11-23T00:00:00"` 取到的分钟数是 0，`hi = 0-30 = -30`，`hi-lo < 1` → `_planErr="计划区间太窄（20:58~00:00，已过收工？）"` → 整份计划被丢弃。**只要收工跨天就必然触发**，与账号无关。
2. **兜底**：丢弃后沿用缓存里的旧计划（20:09 开机，来自当天早些时候那一轮）。旧区间把执行点撒在 20:14 之后，21:00 正好命中 → 开跑。
3. **闸门失效**：`hold` 是写在计划文件里的，计划读不到 = `hold` 读不到。于是 zy.py 20:58 置的「暂缓开跑」完全没生效，脚本 21:00:10 开跑、zy.py 21:00:22 才开始校准 —— v0.75 想避免的「校准掐断正在跑的那一轮」又出现了。

顺带两个噪音/隐患：`bootId` 拿 `performance.timeOrigin`，脚本猫的后台执行上下文每次敲门都是新建的，所以「同会话」判断永远不成立，每分钟重拉一次计划，失败就刷一条日志（20:59:06 与 21:00:00 两条同因）；`sc_deploy.py` 版本过旧时 `_ensure_ext_latest` 返回 `False`，调用方当 dict 用，4 个账号各抛一次 `AttributeError`。

### 影响文件

| 文件 | 行数 | MD5（前 8 位） |
|---|---|---|
| `zy.js` | 12,427 | `76fb5333`（`@version` 0.75 → **0.76**） |
| `zy.py` | 4,271 | `80313b79` |
| `sc_deploy.py` | 1,726 | `eb0f4056`（不变，但仍须与 `zy.py` 同目录、新版） |

### 怎么验证改对了

- 读计划成功时，日志会明确写收工跨天：
  `📋 已读取 zy.py 计划（http://127.0.0.1:47831/zy-run-plan.json）：开机 20:58 → 收工 23:59（收工在次日，按今日 23:59 收工），执行点撒在 21:03~23:29`
- 计划被别人占着/读不到时，不再只写一句「沿用缓存」，而是带原因，且 **10 分钟内只出现一次**。
- 校准前先看 `⏸️`：`zy.py 正在安装/校准脚本猫（还有 xxx 秒失效）：本次暂不开跑` —— 看到它、之后再看到 `🔓 已放行`，说明闸门生效；开跑时刻一定晚于「放行」。
- `zy.py` 侧不再出现 `AttributeError: 'bool' object has no attribute 'get'`；缺新版 `sc_deploy.py` 时只有一句提示。

---

## v0.75 · 2026-11-22

把「开跑前校准」真正挪到开跑**之前**：zy.py 写计划时置一个「暂缓开跑」标记，脚本读到就先不跑，等扩展/脚本校准完立刻放行。

### 改了什么

| 位置 | 旧行为 | 新行为 |
|---|---|---|
| 计划文件 | 只有开机/收工时刻 | 多两个字段：`hold`、`holdUntil`（兜底有效期） |
| `zy.py` 写计划 | 写完就让脚本随便跑 | 需要校准时先置 `hold=true`，校准结束（成功/失败/跳过都算）立刻置回 `false` |
| `zy.py` 校准时机 | 等「脚本猫首轮心跳」→ 但首轮心跳往往就是**开跑那一轮** | 先等「所有账号这一轮都跑完」（`SC_CALIB_ROUND_WAIT`，默认 300 秒），有轮次在跑就等，等不到就跳过本次校准 |
| `zy.js` 开跑判定 | 到点就跑 | 到点先查 `hold`：还被拦着就 `⏸️` 打一条、保留执行点，绝不半路被校准掐断 |
| 扩展校准 | 直接调 `ensure_ext_current`，旧版 sc_deploy.py 会抛 AttributeError | 缺函数时给一句明确提示「请把新版 sc_deploy.py 一起上传」，不再刷 4 条异常 |

### 为什么改

线上 20:44 那次启动的日志：

```
[20:45:02] [long] 🚀 启动全能自动化任务...        ← 已经开始跑任务
2026-11-22 20:46:16 | 🧩 开跑前版本校准（脚本猫首轮心跳已到）
2026-11-22 20:46:43 | [long] install success      ← 脚本被替换，这一轮当场没了
```

「首轮心跳」这个信号其实是脚本每分钟的例行敲门，而 long 20:45 正好是执行点，于是它先开跑、再被校准打断，20:45 那一轮的搜索/阅读全部白丢。同一份日志里还有 4 条 `module 'sc_deploy' has no attribute 'ensure_ext_current'` —— 容器里的 `sc_deploy.py` 还是旧的，扩展校准根本没执行。

改完之后顺序是：

```
写计划（hold=true）→ 脚本敲门只打心跳、不开跑
  → zy.py 等首轮心跳 + 等所有账号这一轮跑完
  → 一次性校准（扩展 + 脚本）
  → 放行（hold=false）
  → 脚本下一个敲门立刻开跑
```

### 影响文件

| 文件 | 行数 | MD5（前 8 位） |
|---|---|---|
| `zy.js` | 12,370 | `36b590f2`（`@version` 0.74 → **0.75**） |
| `zy.py` | 4,244 | `7a54c480` |
| `sc_deploy.py` | 1,726 | `eb0f4056`（**必须一起上传**，容器里那份缺 `ensure_ext_current`） |

⚠️ 三个文件必须同目录、同一批上传。只传 `zy.py` 会出现「扩展版本检查异常」。

### 怎么验证改对了

1. 启动阶段：`📋 任务计划：… ；⏸️ 已置「暂缓开跑」（900 秒内失效）`；
2. 脚本侧：`⏸️ zy.py 正在安装/校准脚本猫（还有 N 秒失效）：本次暂不开跑`；
3. 校准完：`🔓 已放行：计划里的「暂缓开跑」已解除`，紧接着脚本的 `▶️ 本轮进入执行流程`；
4. 关键检查点：**`install success` 前后不应有正在跑的那一轮**，也不会再出现 `verify` 之外的 4 条 `has no attribute 'ensure_ext_current'`。

### 新增环境变量

| 变量 | 默认 | 作用 |
|---|---|---|
| `SC_CALIB_ROUND_WAIT` | `300` | 校准前最多等多久「让正在跑的那一轮跑完」；超时就跳过本次校准 |
| `PLAN_HOLD_TTL` | `900` | 「暂缓开跑」标记的兜底有效期，zy.py 异常退出也不会把脚本永久卡住 |

---

## v0.74 · 2026-11-22

修「空敲门把还在跑的那一轮判死」：判死（探活 42 秒 + 清锁清缓存）从「每分钟的例行检查」挪到「确实要开跑的那一刻」。

### 改了什么

| 位置 | 旧行为 | 新行为 |
|---|---|---|
| 每次敲门开头 | 心跳超 4 分钟就**当场**探活 42 秒，判定死了就 `resetRoundState`（清运行锁 + 6 项缓存），再报「补跑已用满」 | 只做粗筛标记，**不探活、不清锁、不打日志** |
| 补跑判定 | 在读排程之前无条件判定，非执行点也会触发 | 挪到排程门控之后，只在「非执行点 + 粗筛命中」时探活确认；探活活着就什么都不做 |
| 探活结论 | 只有一次 42 秒判断 | 探活后再拿时间戳复核：1 分钟内还有活动就按「仍在跑」处理（与让路判断同一口径） |
| 换会话（重启/重新启用/睡很久） | 之后仍可能按「上一轮被打断」再补跑一次 | 直接视为新会话从干净状态开跑，不再白烧补跑额度 |
| 探活耗时后的时间 | 用探活前的时刻算排程 | 探活后重算 `now` 并重算执行点，避免漏掉刚过点的执行点 |

### 为什么改

线上 20:34 的日志：

```
[20:34:42] [long] ♻️ 新会话（上一轮跑到一半上下文被销毁）：运行锁与缓存已重置（已清理 6 项运行缓存）
[20:34:42] [long] 🟡 上一轮跑到一半被打断，但今日补跑已用满 4 次，等下一个执行点
```

20:31 是 long 的执行点，20:34 只是每分钟例行的空敲门。空敲门却做了两件重活：先花 42 秒探活，判定「死了」就把那一轮仍在使用的锁和缓存全清掉，然后因为当天补跑额度已满，直接放弃。

后果有三层：
1. 若那一轮其实还在跑（MV3 后台被冻结时心跳会一起停，时间戳看着就像死了），锁被清掉等于让它和后来的上下文抢同一把锁；
2. 每天都在非执行点上做多次 42 秒探活，白等；
3. 日志里的「补跑已用满」出现在一个根本没有执行点的时刻，看着像任务被放弃了。

### 影响文件

| 文件 | 行数 | MD5（前 8 位） |
|---|---|---|
| `zy.js` | 12,328 | `54bf4624`（`@version` 0.73 → **0.74**） |

`zy.py` / `sc_deploy.py` 本轮未改。

### 怎么验证改对了

跑一轮后看这三处：

1. 非执行点的敲门不再出现 `♻️ 新会话（上一轮跑到一半上下文被销毁）`，也不再出现「补跑已用满 X 次，等下一个执行点」；
2. 真被打断时，日志顺序变成「先确认、再补跑」：`♻️ 上一轮跑到一半上下文被销毁（已安静 N 分钟）…` 紧接 `🩹 上一轮跑到一半被打断，当场补跑（今日第 1/4 次，不占执行点）`；
3. 上一轮还在跑时（后台被冻结后解冻），空敲门应当**什么日志都没有**，下一个执行点仍正常开跑。

---

## v0.73+ · 2026-11-22（仅 zy.py / sc_deploy.py）

改版本校准的时机：启动时正常启动，只在任务正式开跑前校准一次；同时把脚本猫扩展插件本身的更新也纳入。

### 改了什么

| 项 | 旧行为 | 新行为 |
|---|---|---|
| 校准时机 | 每个账号浏览器刚拉起就比对版本，落后立刻更新 | **启动阶段只确保扩展/脚本「在、已启用、已授权」**；等所有账号就绪、脚本猫首轮心跳出现（脚本已读计划、任务还没开跑）后，**统一校准一次** |
| 校准次数 | 每个账号各查一遍（4 个账号 4 次） | 全进程**只做一次**（`_CALIBRATED` 标记），4 个账号并行 |
| 校准范围 | 只校准签到脚本 | 签到脚本 **+ 脚本猫扩展插件本身** |
| 等不到心跳 | — | 按 `SC_CALIB_WAIT_SEC`（默认 180 秒）兜底校准，仍然只做一次 |
| 浏览器开关 | — | 全程**只 reload 扩展、不重启浏览器**，同路径扩展 ID 不变，脚本与 Cookie 授权都保留 |
| 手动更新 | `--update-script` / `--install-script` | 新增 `--update-ext`：单独更新扩展插件（浏览器没跑会临时拉起，完成自动关） |

### 为什么改

- 原来每个账号一启动就比对版本，落后就 reload。reload 会重建脚本猫后台 SW，脚本把这一刻当成「新会话」（日志里 `♻️ 新会话（浏览器重启过）`、`🔑 首次运行：请求 Cookie 读取权限` 就是它引起的），等于任务还没开始就先被重置一次。
- 4 个账号各查一遍也意味着 4 次重复的扩展页探测和版本请求，日志看着像反复打开浏览器。
- 更合理的时机：脚本猫首轮心跳出现时扩展已经加载完、脚本已经读完计划，但还没到执行点 —— 这时校准既不会漏掉落后版本，也不会打断正在跑的任务轮次。
- 扩展插件此前完全没有更新通道：面板换了新扩展目录也不会生效，只能靠重建 profile。

### 影响文件

| 文件 | 行数 | MD5（前 8 位） |
|---|---|---|
| `zy.py` | 4,126 | `08f1c5ca` |
| `sc_deploy.py` | 1,726 | `eb0f4056` |
| `zy.js` | 12,289 | `30913067`（本轮未改） |

### 新增配置

| 环境变量 | 默认 | 作用 |
|---|---|---|
| `SC_AUTO_UPDATE` | `1` | 开跑前校准签到脚本版本 |
| `SC_EXT_UPDATE` | `1` | 开跑前校准脚本猫扩展插件版本 |
| `SC_CALIB_WAIT_SEC` | `180` | 等「首轮心跳」的最长秒数，等不到就兜底校准 |

### 怎么验证

- 启动阶段**不再**出现 `⬆️ 账号 xxx 脚本 v... 落后于商店 v...`；这段时间只有 `🧩 检查账号 xxx 的脚本猫扩展/脚本` 和 `✅ 账号 xxx 脚本已就绪`。
- 首轮心跳之后出现一行 `🧩 开跑前版本校准（脚本猫首轮心跳已到）：只对已运行的浏览器操作，扩展只 reload、不重启浏览器`，随后是各账号的 `🔎 ... 已是最新` 或 `⬆️ ... 已更新`，最后一行 `🧩 开跑前版本校准结束（本次运行不再重复检查）`。
- 扩展落后时：`⬆️ 账号 xxx 脚本猫扩展已更新：v1.4.0 → v1.5.2（来源：磁盘解包目录）`。
- 手动检查：`python3 zy.py --update-ext`。

---

## v0.73 · 2026-11-22

修「上一轮跑到一半被打断」误判——线上 18:15 那次四个账号被连环误判，当天补跑额度被耗尽。

### 改了什么

| 项 | 旧值 | 新值 |
|---|---|---|
| 判死粗筛阈值 `RUN_HEARTBEAT_STALE` | 90 秒 | **4 分钟** |
| 粗筛命中后的动作 | 直接判死、清锁清缓存 | 先 `probeOwnerAlive()` **实测两个心跳周期**，心跳还在涨就放弃判死 |
| `RECOVER_MAX_PER_DAY`（每日补跑上限） | 2 次 | **4 次** |
| `LATE_START_KEY` 迟到记录 | 当天任意时刻都认 | 只认 `atMin >= plan.lo`（落在本次计划区间内）的记录 |

### 为什么改

- 线上 18:20 long 开跑，18:23 就打印「♻️ 新会话（上一轮跑到一半上下文被销毁）」，可它 18:24:39 还在输出 `[daily] 我附近即将举行的活动 +10p`——说明根本没死。接着 marvin 18:24、Dean 18:25、long 18:27 又被判一次，四次误判把当天补跑额度用光，后面只能干等执行点。
- 根因：心跳是 `setInterval` 每 20 秒一次，而 MV3 后台上下文会被 Chrome 冻结，冻结时心跳跟着停。于是「活着但静默 2 分钟」和「真被回收」长得一模一样。
- 误判的代价不只是少跑一轮：判死会走 `resetRoundState()` 清运行锁和 6 项缓存，新旧两轮抢同一把锁。
- 另一个跨运行污染：白天 15:08 写的迟到记录被晚上 18:15 这次开机读到，于是日志出现「15:07 才起来，已把之后的时间重新铺满」。

### 影响文件

| 文件 | 行数 | MD5（前 8 位） |
|---|---|---|
| `zy.js` | 12,289 | `30913067` |
| `zy.py` | 3,915 | `d2971c0f` |
| `sc_deploy.py` | 1,560 | `331c0dcf` |

### 怎么验证

- 每个账号每分钟都有 `exec script complete`，不再出现 `♻️ 新会话（上一轮跑到一半上下文被销毁）`。
- `🎲 本账号今日排程` 一天只打印一次，文案里不再出现"XX:XX 才起来，已把之后的时间重新铺满"的过期时间。
- 真被回收时（停用脚本 / 关浏览器）会晚约 3 分钟发现，属预期。

---

## v0.72 · 2026-11-22

修三处运行逻辑缺陷：计划中途被重铺、Cookie 权限每轮重申请、静默更新后停摆无人管。

### 改了什么

| 位置 | 改动 |
|---|---|
| `todayPlan()` | 迟到补救加 `startedToday` 闸门：当天只要有一个执行点被打过勾，就绝不重铺计划 |
| Cookie 标记 | `Config.cookieProbed/cookieDenied` → `Perm.cookieProbed` / `Perm.cookieDeniedAt`，并移出 `RUNTIME_KEYS`；`denied` 存时间戳，6 小时窗口后自动重试一次 |
| `probed` 落盘时机 | 只在真读到 Cookie 时才写，不再无条件写 |
| `sc_deploy.py --grant-cookie` | 新旧四个键一起清（`Perm.*` + `Config.*`），避免老版本残留互相打架 |

### 为什么改

- 计划被重铺：long 14:48 排程是 `14:51/15:06/15:22…`，15:07 却打印「计划 15:08~17:30（15:07 才起来，已把之后的时间重新铺满）」。根因是迟到补救只比 `nowMin > lo + MIN_GAP`，当天第一个执行点一过点就误判成浏览器迟到 → 起点抬高 → `rangeKey` 变化 → `used` 全清 → 已过执行点消失、后面整体错位。
- Cookie 每轮重申请：四个标记键被列在 `RUNTIME_KEYS` 里，每轮收工被清掉，于是日志里 14:58 / 15:01 / 15:09 反复出现「🔑 首次运行：请求 Cookie 读取权限」。
- 停摆：marvin 15:04 静默更新成功后到 17:44 一条脚本日志都没有，而原守护只查「零脚印」，它早有脚印所以永远不告警。**这一条由 `zy.py` 侧的停摆守护处理（见下）。**

### 影响文件

`zy.js`（`@version` 0.71 → 0.72）、`sc_deploy.py`（`--grant-cookie`）。`zy.py` 同步加了停摆守护：

- `mark_script_footprint()` 顺带记每账号最近日志时间；
- 静默超过 `STALL_ALERT_MIN`（默认 25 分钟）→ 告警 + 调 `ensure_browser()` 确认脚本还在且处于启用（静默更新把 `status` 关掉是最可能的死因）；
- 第二次仍无日志 → `reload_ext()` 重建后台 SW；恢复敲门后计数自动清零；
- 开关：`SC_STALL_REPAIR=0` 关闭自动修复，`STALL_ALERT_MIN` / `STALL_ALERT_EVERY_MIN` 调阈值。

### 怎么验证

- `🔑 首次运行：请求 Cookie 读取权限` 全天只出现一次。
- `🎲 本账号今日排程` 一天只打印一次。
- 某账号静默 25 分钟会看到「脚本已静默 N 分钟 → 自动修复」。

---

## v0.71（含 v0.69/0.70）· 2026-11-22

计划接口换冷门端口 + 热搜词「当天只拉一次」+ 新用户自动部署脚本猫。

### 改了什么

| 项 | 说明 |
|---|---|
| 计划接口端口 | `18080` → 候选池 `47831 / 47832 / 47833`，`zy.py` 逐个 bind、`zy.js` 逐个试；`8080` 是 noVNC，不动 |
| 旧端口兼容 | GM 存储里残留的 `18080` 值用正则作废（`/:(808[0-9]|1808[0-2])\//`），不再读到旧地址 |
| 热搜词 | `prefetchHotWords()` 每次都会调 `getUapisHotWords(true)` 强制刷新 → 加 `cache.date` 当天闸门，当天命中直接复用；拉取失败**不**记日期，留待下轮重试 |
| `zy.py` 自动部署 | 浏览器就绪后调 `_ensure_script_deploy()`：新 profile 全量装（扩展 + 允许用户脚本 + 商店脚本 + 启用 + 静默更新开关 + Cookie 授权，约 30s），已装账号只做「确保启用 + 补授权」（约 5s） |
| `zy.py` 新增 CLI | `--update-script` / `--install-script` / `--script-status` / `--help`；**不带参数时行为完全不变** |
| `sc_deploy.py` | 由 `sc_update.py` + `sc_e2e.py` 合并而成，必须与 `zy.py` **同目录**，否则自动部署静默降级（只 warn 不报错） |

### 为什么改

- 端口要更冷门，避免和面板/其它服务撞。
- 热搜词每个执行点都重新拉一遍接口，既慢又容易触发风控，本就是「任务启动只取一次」的需求没落实。
- GUI 里手点「检查更新」太麻烦，且新用户装扩展/脚本/授权的步骤容易漏。

### 怎么验证

- 启动日志出现 `🌐 已自建计划读取接口：http://127.0.0.1:47831/zy-run-plan.json`。
- 第二个及以后的执行点出现 `🔥 复用今日热搜词：N 条（当天首轮已拉取，本轮不再请求接口）`；当天首轮则是 `🔥 中文热搜词已更新：N 条`。
- 启动阶段出现 `🧩 检查账号 xxx 的脚本猫扩展/脚本（CDP 47xxx）...` 与 `✅ 账号 xxx 脚本已就绪 vX.XX`。
- `python3 zy.py --help` 能打印三行新参数（旧版没有 `--help`，会直接开跑，可当最快的版本判断依据）。

---

## 附录：环境变量

| 变量 | 默认 | 说明 |
|---|---|---|
| `RUN_PLAN_PORTS` | `47831,47832,47833` | 计划接口候选端口 |
| `SC_AUTO_DEPLOY` | `1` | 新用户自动装脚本猫扩展/脚本 |
| `SC_AUTO_UPDATE` | `1` | 浏览器启动后校准脚本版本（落后才更新，商店版本进程内缓存 10 分钟） |
| `SC_STALL_REPAIR` | `1` | 脚本静默停摆时自动确认启用 / reload 扩展 |
| `SC_SCRIPT_ID` | `6006` | 脚本猫商店脚本 ID |
| `SC_SCRIPT_NAME` | `微软积分` | 已装脚本名片段 |
| `SC_EXT_DIR` | 自动探测 | 脚本猫解包扩展目录 |
| `STALL_ALERT_MIN` | `25` | 停摆判定分钟数 |