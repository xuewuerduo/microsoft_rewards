# 微软积分自动签到（朱雀面板 + 脚本猫）

在朱雀面板里每天跑一次：拉起 Chromium → 用脚本猫执行签到脚本 → 完成后自动关浏览器。
面向无人值守，日志足够自己排查问题。

<!-- VERSION:BEGIN 本段由 tools/version_sync.py 自动生成，唯一来源是脚本 @version，勿手改 -->

**四个文件独立发版**：只改哪个就升哪个，互不牵连。下表由脚本 `@version` 自动生成。

| 文件 | 当前版本 | 版本号定义在 |
| --- | --- | --- |
| 脚本 `microsoft-rewards.user.js` | **1.3.1** | 第 4 行 `// @version` |
| 面板任务 `tools/zy.py`（容器内叫 `启动浏览器_朱雀.py`） | 1.2.19 | `__version__` |
| 部署工具 `tools/sc_deploy.py` | 1.1.6 | `__version__` |
| 商店发布 `tools/sc_sync.py` | 1.1.6 | `__version__` |

> 版本号撞车是正常的（脚本 1.2.0 和 `zy.py` 将来的 1.2.0 是两次无关的发布）。
> 认版本时带上文件名：说「脚本 vX」/「zy.py vY」，别只说「vX」。
<!-- VERSION:END -->

---

## 它是怎么跑起来的

```
朱雀面板（每天随机时刻拉起）
   └─ python3 /app/data/scripts/启动浏览器_朱雀.py   ← 内容就是 tools/zy.py
        ├─ 写端口表 + 收工时间（脚本猫从这里读）
        ├─ 启动 Chromium（每账号一个 profile，CDP 9222 起依次 +1）
        │    └─ 脚本猫扩展 v1.5.2 → 签到脚本 microsoft-rewards.user.js
        ├─ 采集脚本猫日志，转发到面板日志
        └─ 全部账号完成 / 到收工时间 / 判定停滞 → 关浏览器退出
```

几个要点：

- **签到逻辑全在脚本里**，`zy.py` 只负责开浏览器、供计划、收日志、收工。
- **收工时间以 `zy.py` 为准**：它把 `runUntil` 写进端口表，脚本按这个判断「还在不在运行时段」，
  面板里脚本的 `Config.winTime` 在容器内不生效。
- **脚本的更新源是 Gitea raw，不是脚本猫商店**（`sc_deploy.py` 里写死，见《版本与更新》）。

---

## 目录结构

| 路径 | 说明 |
| --- | --- |
| `microsoft-rewards.user.js` | 签到脚本本体，脚本猫里安装的就是它 |
| `tools/zy.py` | 面板任务外壳，**容器内改名为 `启动浏览器_朱雀.py`** |
| `tools/sc_deploy.py` | 脚本猫部署/更新工具（`installByCode` 覆盖安装、Cookie 授权） |
| `tools/sc_sync.py` | 发布到脚本猫商店 #6006 |
| `tools/version_sync.py` | 把 README 的版本表同步成脚本 `@version`（提交前自动跑） |
| `tools/hotwords_probe.py` | **只验证搜索词**：读同一份 `AI_CONFIG`，打印每号完整词表，不启动浏览器、不写容器目录 |
| `tools/CHANGELOG.md` | 每个版本的改动说明（改了什么/为什么/怎么验证） |
| `build/` | 朱雀镜像构建物（Dockerfile、浏览器启动脚本、扩展包） |
| `docs/` | 调度与节拍说明 |

---

## 首次部署

1. 面板新建任务，执行命令：
   ```
   python3 /app/data/scripts/启动浏览器_朱雀.py
   ```
2. 把仓库的 `tools/zy.py` 放到 `/app/data/scripts/启动浏览器_朱雀.py`，或直接拉 raw：
   ```
   https://gitea.zh-cc.top/lilonglong/microsoft_rewards/raw/branch/main/tools/zy.py
   ```
3. 面板环境变量至少配 `BING_ACCOUNTS`：
   ```json
   [{"name":"long","email":"xxx@qq.com"}]
   ```
   `name` 即用户目录名，路径为 `/data/profiles/user-<name>`。
4. 面板定时设成**随机模式**（建议窗口 10:00–14:00）。首次运行若未登录，会拉起 noVNC 桌面
   （`http://<主机>:8080/vnc.html`）让你手动登录一次，之后 Cookie 永久授权，不再弹窗。

---

## 每天会发生什么

1. 面板在窗口内随机拉起 `zy.py` → 打印 `📋 任务计划：开机 HH:MM，收工 HH:MM`。
2. 浏览器起来 → 检查脚本猫扩展 / 脚本版本 / 登录状态 → 放行任务。
3. 脚本按 `@crontab */30` 每 30 分钟唤醒一轮。**每轮固定做满 30 分钟**，做不完（搜索配额、阅读条数）交给下一轮。
   跑完一轮后掷「接下来空几个唤醒槽」：1~3 个槽随机（30~90 分钟），空槽期间只是醒来打一行
   `💤 轮间休息中` 就退出，**不开浏览器、不发任何请求**。这样一天 5 轮工作量被摊到 5~6 小时，中途有真正的停顿。
   18:00 之后不再休息，保证当天收完。
4. **交卷型任务（签到 / 月度计划 / 桌面专属 / 连签检测 / 每日活动 / 国际版 / 领分）完全随机拆分**：
   除签到固定第 1 轮（防断签）外，其余 6 项各自独立掷一个「当天第几轮做」（第 1~3 轮均匀随机），
   散在各轮、允许同一轮撞上多项。没到槽位的那一项**这一轮不查接口**；到了那轮做一次就结束，
   不会像以前那样「到点后每轮都查一遍」。单项内部始终一次跑完，绝不跨轮拆断（否则会出现
   「交卷已受理但进度未推进」）。
   三条强制开口的兜底：**第 4 轮起自动转补漏轮**（还没做的全放开，所以哪怕当天只跑 3 轮也不会漏）、
   18:00 之后、距当天首轮超过 300 分钟。
   旋钮在 UserConfig → Config：`restSlotsMin` / `restSlotsMax`（默认 1~3 槽）、`skipTailHour`（默认 18）、
   `oneshotWaitMin`（默认 300 分钟）。
5. 全部任务达标 → 脚本发 `🎉 今日任务已全部完成` → `zy.py` 打运行情况并关浏览器。

正常收工的样子：

```
🎉 全部账号任务已完成，提前结束
📋 任务运行情况（已跑 1小时30分） · 触发原因：任务结束
     long  ✅ 已完成 · 达标 6/6 · 阅读 30/30 · PC 30/30 · 总积分 1121 · 今日 +260
🚪 任务结束，正在关闭全部浏览器（CLOSE_AFTER 不再控制收尾）
```

---

## 常用环境变量

都在面板「环境变量」里配，改完下次任务生效。

| 变量 | 默认 | 作用 |
| --- | --- | --- |
| `BING_ACCOUNTS` | 必填 | 账号 JSON 数组 |
| `RUN_WINDOW` | `09:00-23:00` | **开机时刻**随机区间（不决定收工） |
| `RUN_DEADLINE` | 空=时段末点 | **收工时间**，到点停止 |
| `RUN_MIN_SECONDS` | `10800` | 最短运行时长（3 小时） |
| `RUN_LATE_EXTEND` | `1` | 起得太晚距收工不足一轮时，顺延一轮 |
| `BING_RUN_SECONDS` | `0` | 已弃用，配了也会被收工时间覆盖 |
| `ACCOUNT_STAGGER_START` | `1` | 多账号错峰启动（拉起后各自摇开机时刻） |
| `ACCOUNT_STAGGER_BEFORE_HHMM` | `14:00` | 超过这个点拉起就不再错峰，全部一起开 |
| `ACCOUNT_STAGGER_SPREAD_MIN` | `180` | 错峰散布窗口 |
| `SC_CLOSE_ON_DONE` | `1` | 全部完成即关浏览器 |
| `SC_IDLE_CLOSE_MIN` | `0` | 零输出止损：N 分钟报不出完成的账号直接关（0=关） |
| `SC_STUCK_READS` | `3` | 进度连续 N 轮没变化判定停滞并关（0=关） |
| `STALL_ALERT_MIN` | `50` | 停摆告警（只提示，不关） |
| `BROWSER_MAX_AGE_HOURS` | `6` | 浏览器最长寿命，超龄重启 |
| `SC_AUTO_UPDATE` | `1` | 开跑前自动把脚本更新到源站最新 |
| `HEADLESS_MODE` | `auto` | `auto` / `always` / `gui` |
| `DESKTOP_ENABLE` | `1` | 是否允许拉起 noVNC 桌面（登录用） |
| `CDP_BASE_PORT` | `9222` | 每账号一个，依次 +1 |

### 每日搜索词（zy.py v1.2.0 起）

启动前抓热榜 → **直采一部分 + DeepSeek 改写一部分** → **每账号一个词文件**。AI 不可用时自动退回热搜原词，签到不受影响。

**为什么要直采（v1.2.4 起）**：AI 词好看，但约八成搜不到结果——签到只认「搜到东西」。
所以每号固定掺一批**热榜里筛过的短语**（`HOTWORD_DIRECT_MINLEN`~`HOTWORD_DIRECT_MAXLEN`，
默认 **5–10 字**、纯中文、无媒体腔/帖子体/事件体/型号代号），保证结果率；其余仍由 AI 生成，保证像人。
默认 `HOTWORD_DIRECT_RATIO=0.2`（12/60）。

**为什么从 2–6 字放宽到 5–10 字（v1.2.12）**：2–4 字的候选大多是片名和常用词撞车
（懦夫 / 八仙 / 故土 / 黑球 / 空枪），但 5–10 字这一档热榜里几乎全是**事件标题**
（白鹿鞋穿反了 / 白小纯青稚已和好 / 那威家属发布讣告），所以同时加了一道「事件体」过滤
（`HOTWORD_DIRECT_EVENT`，默认开）：带 `了/已/否认/回应/发布/讣告/去世/哪些/火了` 这类事件标记的
整条丢掉，只剩片名、品类和话题短语。实测同一天候选从 22 条收到 15 条，12 条配额仍够用；
觉得筛太狠可以用 `HOTWORD_DIRECT_EVENT=0` 关掉。

实测 44 个榜单后只留了 3 个能直采的平台（豆瓣电影、微信读书、HelloGitHub）——
其余全是「XX官方回应XX」「临时超短趋势楼交流贴」这类长句水贴，当搜索词一眼假。
所以直采每天只能供 10~20 条，调高比例只会让词池更偏影视书。

**负面新闻不进词表（v1.2.14）**：讣告、去世、殉职、猥亵、获刑、车祸、癌症、谣言、维权、
失联、刺伤、判决，以及「男子/女子/小伙…」开头的新闻主角体，直采和两层兜底都会挡掉。
原因是 AI 一旦出 0 条（模型名错、额度用光、推理模型把预算烧光），词表会退回「热搜原句」，
实测那天混进了
`那威家属发布讣告`、`男子假扮女童隔空猥亵获刑15年半`、`男子打工感染病菌去世已被认定工亡`。
现在末位兜底限 4–14 字、挡完负面和事件体，不够就**少几条**，不再硬塞——签到只看搜到没搜到，
少几条不影响，日志会写 `⚠️ 可用热搜词只有 N 条（目标 M）`。

**AI 写出来的词也要过一道（v1.2.15）**：规则 6 要求模型剔除负面事件，但它不总守。
所以 AI 出词后会再挡一次「硬负面」——讣告/去世/殉职/猝死/猥亵/获刑/杀人/拐卖/家暴/刺伤/霸凌，
以及「男子/女子/小伙…」开头的新闻主角体，命中就**整组丢弃**（避免留下没头没尾的追问）。
范围刻意比直采那套窄：`谣言/退保/维权/起诉` 不在内，因为「保险 退保 划算吗」本身是正常搜索。

**AI 那边其实一直在看原始标题**：喂给模型的池子是**全平台热榜**（媒体腔、事件句、八卦全在里头），
只剔了三类东西——下载站/工具站用语、长数字型号、超过 32 字的长句。直采那五道筛（长度、纯中文、
GB2312、媒体腔、事件体）**从来没作用到 AI 输入上**，那是给「不经 AI 直接进词表」的 12 条用的。

默认只喂前 **90** 条（`AI_FEED_N`），不是筛，是控长度：长尾垃圾太多会把模型带偏，实测 90 条最稳。
想让它看全量就调大（`AI_FEED_N=320`），预演里 `🤖 素材 N/M 条` 能看到实际喂了多少。
想把「直采那 12 条」也整个交给 AI，设 `HOTWORD_DIRECT_RATIO=0`——代价是结果率：
AI 词约八成搜不到结果，而签到只认「搜到东西」，所以默认才留 12 条兜底。

**话题链联动（v1.2.3 起）**：AI 输出时把词按「主题 → 追问」分成 2–3 条一组，脚本执行时
**每条链连着搜**（间隔仍是 180±15 秒），不像以前那样每条独立随机。规则是「模式 A」：

- 每轮最多走 **2 条完整链**，其余搜索仍从池里随机抽独立词 —— 人就是钻几下、跳出去、再钻；
- 开新链前掷骰子（55%），不会一上来就顺着钻；
- 链的游标存 GM（按日期+账号），**一天内每条链只走一次**，跨轮续接不重头；
- **跨天也不会重复开同一条链**（v1.2.4 起）：按链首词记指纹，最近 2 天开过的链今天跳过；
- 走热搜兜底时没有链结构，行为与旧版一致。

**热榜是多源的，一个接口挂了自动换（v1.2.7 起）**：按优先级排了一张源表——
`uapis` → `60s` → `codelife` → 豆瓣热门 → **掘金** → 百度热搜 → IT之家 → B站热门。
前三个是多平台源（一次抓多榜），后面的是单平台源，只在前面没给出对应词时补位。
某个源整体不可用（429 / 证书过期 / 改版）只熔断**它自己**，立刻换下一个，词不会断供。
日志里能直接看到走的哪个源：

```
🔥 热搜池：codelife 3/3 平台 132 条 → 豆瓣热门 1/1 平台 20 条 → 掘金 4 请求 81 条
   ↳ 换源记录：uapis 失效（HTTP 429×3）；60s 失效（HTTP 429×3）
```

**必抓平台**（`HOTBOARD_MUST_PLATFORMS`）：豆瓣电影、微信读书、HelloGitHub、**掘金**。
它们不参与「每轮只抓 16 个」的随机截断，保证直采种子和技术圈热词每天都有。

**掘金怎么取的**：它的搜索热词接口要客户端签名，公开调用拿不到。改抓
`recommend_api/v1/article/recommend_cate_feed` 的**分类推荐流**——后端 / 前端 /
人工智能 / 开发工具 各取一页，就是当天技术圈在聊的东西。
掘金的技术标题大多 20~30 字，所以另有一档 `_material_ok`（2~32 字）专门放宽
「给 AI 当素材」的长度，**最终进词表的词仍然是 20 字以内**的短词。

各源都是**按出口 IP 独立计数**的，所以 uapis 限流不影响 codelife。抓取仍然节流
（3 并发、每个请求前随机等 0.35~0.9 秒）。全部源都没返回时，退回
`HOTWORDS_DIR/pool.json` 里最近 2 天抓到的词池（热点不新，但搜索仍有结果）。

**接自己的接口**：`HOTBOARD_APIS='https://你的/api?type={p};https://另一个/hot'`
（`;` 或换行分隔，`{p}` 是平台名，没有 `{p}` 就整条只请求一次），自动排到最低优先级。
排查用 `python tools/hotwords_probe.py --diag`，会逐个源列出 HTTP 状态和解析出多少条。

**先看词再生效**：`python tools/hotwords_probe.py` 只抓词、打印每个账号会拿到什么，
不启动浏览器、不写容器目录。它读的就是面板那套 `AI_CONFIG`，本机跑时按以下顺序找：

1. `--ai-key sk-xxx` —— 最省事，只给密钥，其余用默认（免去 Windows 下 JSON 引号转义）
2. `--ai-config '<json>'` 或 `--ai-config-file <路径>` —— 临时整包覆盖
3. `tools/ai-config.json` —— 本机常用位置，已进 `.gitignore`，不会上传
4. 环境变量 `AI_CONFIG` —— 面板 / 容器用的同一套

配置齐全时输出的是**完整词表**：每号正好 `words_per_account` 条（含话题链），末尾会打
`✅ 完整：2 个账号 × 60 条 = 120 条，无重复`。如果没读到密钥，它会直接告诉你三种配法并退出，
**不会静默降级成热搜兜底**——那样打出来的不是完整词表，容易被误当成「AI 就这水平」。

`--no-ai` 看纯热榜效果，`--ratio 0.3` 试别的比例，`--save tmp/x.json` 存下来对比。

**换模型不想动面板**（v1.2.11 / 预演 v1.0.9 起）：

```bash
python tools/hotwords_probe.py --compare                       # 默认就比 chat vs flash
python tools/hotwords_probe.py --compare deepseek-chat,deepseek-v3.2
python tools/hotwords_probe.py --model deepseek-flash          # 只换这一轮，不做对比
```

`--model` 只改这一轮用的模型名，`AI_CONFIG`／面板一个字不动。`--compare` 用**同一批热榜、
同一个随机种子**各跑一遍（直采那部分是固定筛选，对每个模型完全一样），两张词表并排打印，
末尾一张对照表：条数 / AI 产出 / 耗时 / 2-6 字·7-12 字·13+ 占比 / 含英文 / 重复。
「AI 产出」为 0 或带 ⚠️ 的模型就是没写出来、全靠热搜词补的，不用看词表也能一眼分辨。
对比模式下单次最多等 180 秒（推理模型思考慢，属正常，别当中途卡死）。

**AI 词不够时看这三行（v1.2.10 起）**：

```
⚠️  AI 只给了 0 条（要 48 条）（HTTP 200，model=xxx，finish=length，正文=0字，思考=2431字，已放大到 8192 token 重试过）
   思考    额外4条短；中总28。先看看哪些适合做搜索词…
   ↳ 正文一个字都没有：2431 字全花在思考过程上（典型的推理模型）…
```

对号入座：

| 看到什么 | 意思 | 怎么办 |
|---|---|---|
| `思考=N字` + `正文=0字` | **推理模型**（`deepseek-flash` / `deepseek-reasoner` 这类）先思考再答，思考把预算吃光 | v1.2.11 会自动带 `thinking=disabled`、按 8192 重试一次；仍为 0 就是这家服务商关不掉思考，换 `--model deepseek-chat` 对比 |
| `finish=length` + 有正文 | 正常模型但预算给小了 | 调大 `max_tokens`，或调小 `words_per_account` |
| `正文=0字` + `finish=stop` | 模型返回了空串，多半是 `model` 名在该服务商不存在 | 换成文档里的模型名 |
| 有正文但解析出 0 条 | 格式不对 | 把「正文」那行贴出来 |

> **这个任务用不着推理。** 给 90 条标题、输出 48 条短词，本质是「改写 + 排版」，
> `deepseek-chat` 十几秒就好。`deepseek-flash` 这类会先写一大段思考，实测 1638 token
> 全花在思考上、正文 0 字就撞上限。
> v1.2.11 起不再直接判死刑：请求里带 `thinking=disabled`（服务商不认就自动去掉重发），
> 关不掉就一次给到 8192 token。还写不出来，就用上面的 `--compare` 摆出来对比再决定。

**在面板里也能直接跑**：容器里没有 `zy.py`，只有改名后的 `启动浏览器_朱雀.py`，
预演脚本会按文件名加载同目录那一份（词表逻辑只有一处，不会出现「预演一套、真跑一套」）。
面板「调试」里执行时不带参数即可——`AI_CONFIG` 和 `BING_ACCOUNTS` 都是面板现成的，
打出来就是当天两个账号真实会拿到的词。加载到的面板脚本版本太旧（缺直采函数）会直接提示，
不会跑到一半抛 `AttributeError`。

**最省事的配法：只配一个 `AI_CONFIG`**，把下面这些全塞进一段 JSON。单项变量仍然有效，
但两处都配且值不同时**以 `AI_CONFIG` 为准**（日志会打一行冲突提示）。

```json
{"api_key":"sk-xxx","base_url":"https://api.deepseek.com","model":"deepseek-chat",
 "temperature":0.95,"timeout":60,"words_per_account":60,"direct_ratio":0.2,
 "max_tokens":4000,"enable":true}
```

**模型怎么选**：先用 `--compare` 摆出来看，别凭感觉换。给 90 条标题、输出 48 条短词，
本质是「改写 + 排版」，`deepseek-chat` 这类**非推理**模型十几秒就够、也便宜。
`deepseek-flash` / `deepseek-reasoner` 会先写一大段思考过程（实测 1638 token 全花在思考上、
正文 0 字就撞上限）。v1.2.11 起会自动尝试关思考：关得掉（多数中转认 `thinking=disabled`）
就跟普通模型一样快；关不掉就按 8192 token 一次给足。仍吐不出正文，说明这家服务商两条路都堵，
换回 `deepseek-chat`。想彻底不要思考参数，把 `thinking` 设成 `on`。

**多条模型 / 多个平台（v1.2.16 起，v1.2.17 加平台分块）**：按顺序降级的链——前一条出够了
就不问后一条；出词不够（比如只要 48 条它只写 5 条）或者直接报错（402 余额、限流、模型名
不存在、key 失效），自动换下一条。

**写法一：聚合平台（一个 key 一个地址，只换模型名）**，最简单：

```json
{"api_key":"sk-聚合站","base_url":"https://你的聚合站/v1",
 "models":["deepseek-chat","deepseek-flash"]}
```

**写法二：多个平台（key / 地址各不相同）**，用 `platforms` 数组，一个元素一个平台，
顺序即优先级。平台内模型从前往后试；**key 失效时这个平台每条都会失败，等于整站跳过**，
自动落到下一个平台。`name` 是平台名称（纯展示），日志里显示「平台名·模型名」：

```json
{"platforms":[
  {"name":"聚合站A","base_url":"https://a.example.com/v1","api_key":"sk-aaa",
   "models":["deepseek-chat","deepseek-flash"]},
  {"name":"DeepSeek官方","base_url":"https://api.deepseek.com","api_key":"sk-bbb",
   "models":["deepseek-chat"]}
]}
```

**写法三：平铺 `models`（v1.2.16 的老写法，继续兼容）**：字符串继承顶层
`base_url` / `api_key`，对象可自带换平台：

```json
{"api_key":"sk-deepseek","model":"deepseek-chat",
 "models":[
   "deepseek-chat",
   {"model":"deepseek-flash"},
   {"model":"qwen-max","base_url":"https://dashscope.aliyuncs.com/compatible-mode/v1","api_key":"sk-qwen"},
   {"model":"glm-4-plus","base_url":"https://open.bigmodel.cn/api/paas/v4","api_key":"sk-zhipu"}
 ]}
```

也接受一行写法 `"models": "deepseek-chat,deepseek-flash"`。同一个 `(base_url, model)` 重复会自动去重。
`platforms` 和 `models` 可以混写（platforms 在前）；**都不配就是单条**，行为和以前完全一样。
跨平台写对象时 `base_url` 和 `api_key` 是**逐字段继承**的——漏写哪个就从顶层拿哪个，
跨平台请把两个都写全，漏了 key 会拿 A 家的 key 打 B 家的地址，报 401 还以为是 key 失效。

判断最后走了哪条：日志里 `🤖 AI 生成 120 条 / 23 组链（聚合站A·deepseek-chat，…）` 写的是
**实际用的那条**；全部失败时会多一句
`换过 N 个模型：聚合站A·deepseek-chat（HTTP 402 …）、…`，不用挨个试。
预演头部会显示整条链：`模型 聚合站A·deepseek-chat → DeepSeek官方·deepseek-chat（2 条按顺序降级）`。

键名**不挑写法**：`api_key`、`API_KEY`、`apiKey`、`key`、`AI_API_KEY` 都等价；
`model` 同理；`words_per_account` 也能写成 `wordsPerAccount` 或 `words`。大小写不敏感。
JSON 写坏（少引号等）不会让任务崩，会打一行 `⚠️ AI_CONFIG 不是合法 JSON` 后回落单项变量。
示例文件：`tools/ai-config.example.json`。

| 变量 | 默认 | 说明 |
|---|---|---|
| `AI_CONFIG` | 空 | **整包配置（JSON）**，配了它其余都可省 |
| `AI_API_KEY` | 空 | DeepSeek 官方 key；**不配则直接用热搜词** |
| `AI_MODEL` | `deepseek-chat` | 模型名 |
| `models` | 空 | **`AI_CONFIG` 里的字段**（不是环境变量）：数组，按顺序降级的模型链，见上面示例 |
| `platforms` | 空 | **`AI_CONFIG` 里的字段**（不是环境变量）：平台分块数组，每块 `name`/`base_url`/`api_key`/`models`，跨平台推荐用它 |
| `AI_BASE_URL` | `https://api.deepseek.com` | 接口地址 |
| `AI_WORDS_PER_ACCOUNT` | `60` | 每账号生成多少条（20–200） |
| `AI_MAX_TOKENS` | `4000` | 单次输出上限；推理模型要往大调（最大 8192） |
| `AI_FEED_N` | `90` | 喂给 AI 的素材条数（20–320）；调到池子上限＝不截断、全塞给它 |
| `AI_RETRY_TOKENS` | `8192` | 撞 `finish=length` 后重试用的预算 |
| `AI_THINKING` | `auto` | `auto` = 模型名像推理模型（flash / reasoner / r1…）就先试着关思考；`off` = 一律带关闭参数；`on` = 从不带 |
| `HOTWORD_DIRECT_RATIO` | `0.2` | 每号有多少条直接取热榜短实体词（0–0.7）。0 = 全 AI |
| `HOTWORD_DIRECT_MINLEN` | `5` | 直采词最少几个字（v1.2.12 起从 2 提到 5） |
| `HOTWORD_DIRECT_MAXLEN` | `10` | 直采词最多几个字（v1.2.12 起从 6 放到 10） |
| `HOTWORD_DIRECT_EVENT` | `1` | 直采是否剔「事件体」标题（带 了/已/回应/讣告… 的）；`0` 关掉 |
| `AI_TEMPERATURE` | `0.95` | 温度，低了词会死板（0–2） |
| `AI_TIMEOUT` | `60` | 生成上百条要十几秒，别设太短（≥10） |
| `AI_HOTWORDS_ENABLE` | `1` | `0` = 整套关掉，脚本走自己的 uapis 链路 |
| `HOTWORDS_REUSE_DAY` | `1` | 当天生成过就复用，不重复烧 token |
| `HOTWORDS_DIR` | `/app/data/hotwords` | 词文件目录（`<账号>.json` + `state.json` + 词池 `pool.json`） |
| `HOTBOARD_APIS` | 空 | 追加自己的热榜接口，`;` 或换行分隔，模板里用 `{p}` 占位 |
| `HOTBOARD_MAX_PLATFORMS` | `16` | 每个多平台源抓几个榜（6–44） |
| `HOTBOARD_WORKERS` | `3` | 并发数（1–8），调高更容易撞 429 |
| `HOTBOARD_DEADLINE` | `45` | 多源依次尝试的总时限（秒），全挂也不卡住启动 |
| `HOTBOARD_ENOUGH` | `80` | 攒够这么多词就停止换源 |

脚本侧从 `http://127.0.0.1:47831/zy-hotwords.json?name=<账号>` 取自己那份；
多账号的词**允许重叠，但不会完全一样**。

> 搜索关键词、次数、延迟、浏览时长这些在**脚本的 UserConfig** 里配，
> 到脚本猫的脚本详情页改，不在面板环境变量里。

---

## 日志速查

| 日志 | 含义 |
| --- | --- |
| `🚀 微软积分任务 zy.py vX 启动` | 面板侧版本 |
| `✅ 脚本已安装 — 微软积分（优化版） vX` | 容器里脚本的版本 |
| `🔎 账号 x 脚本已是最新 vX` | 与源站比对结果 |
| `🕘 已同步给脚本（端口表 runUntil=HH:MM）` | 收工时间已生效 |
| `📊 本轮结果 · 还差 N 项` | 一轮结束，还差哪几项看下面几行 |
| `🎉 今日任务已全部完成` | 达标，即将关浏览器 |
| `⏳ 账号 x 连续 N 轮进度没变化` | 预警，再连续几轮会判定停滞 |
| `⚠️ 账号 x … → 判定停滞` | 已止损，浏览器被关 |
| `🔥 热搜池：codelife 3/3 平台 132 条 → 清洗去重后 119 条` | 抓热榜结果（前面是实际用的源） |
| `↳ uapis 没拿到词（HTTP 429×3），换下一个源` | 该源限流/失效，已自动切下一个 |
| `🤖 AI 生成 X 条（deepseek-chat，…token 入 A / 出 B）` | AI 改写成功，正常路径 |
| `↳ 改用热搜词兜底` | AI 没额度/超时/网络问题，退回热搜原词 |
| `🔥 使用容器搜索词：N 条（账号 x，来源 …）` | 脚本拿到了自己那份词 |

---

## 常见问题

**脚本一直不更新？**
先看启动日志三行：`已安装 vX` 和 `已是最新 vX` 是否一致。不一致说明容器没拉到源站版本，
往上找 `⬆️ 脚本 vA 落后于源站 vB` 看更新有没有失败。源站是 Gitea raw，不是商店。

**`❌ 开启「静默更新」失败` 要紧吗？**
不要紧。v1.1.6 起改用 `installByCode` 直接覆盖安装，不再依赖那个扩展开关，这行只是探测结果。

**浏览器一直开到收工？**
看三个开关：`SC_CLOSE_ON_DONE`（完成即关）、`SC_IDLE_CLOSE_MIN`（零输出止损）、
`SC_STUCK_READS`（进度停滞止损）。默认分别是 `1` / `0` / `3`，
也就是「完成即关」和「连续 3 轮没进展就关」都开着，只有零输出止损是关的。

**23:00 之后还在 `🌙 当前不在运行时段`？**
v1.0.1 已修：收工时间由 `zy.py` 的 `runUntil` 下发。若仍出现，检查 `RUN_DEADLINE`。

**汇总显示「阅读 0/30」但实际读了？**
v1.2.0 已修（面板回读 0 会盖掉已读进度）。低于这个版本请更新脚本。

**任务提前结束，是不是没跑完？**
看 `📋 任务运行情况` 那几行：`达标 6/6` 才是全完成；
`⚠️ 已止损` 表示某项被判定停滞主动放弃，原因在它上面几行。

---

## 版本与更新

### 四个文件各自独立发版

只改哪个就升哪个，互不牵连：改一行 `zy.py` 不会触发容器重装脚本。

| 文件 | 什么时候升 | 定义在 |
| --- | --- | --- |
| `microsoft-rewards.user.js` | 改了签到逻辑 | 第 4 行 `// @version` |
| `tools/zy.py` | 改了面板外壳 | 文件头 `__version__` |
| `tools/sc_deploy.py` | 改了部署 / 更新逻辑 | 文件头 `__version__` |
| `tools/sc_sync.py` | 改了商店发布逻辑 | 文件头 `__version__` |

代价是同一时刻版本号不同，**看日志时别拿它们互相比对**（见下）。

### README 的版本号是自动的

本文件**顶部那张版本表**由 `tools/version_sync.py` 生成，**唯一来源是脚本的 `@version`**：

- `.git/hooks/pre-commit` 在每次 `git commit` 时自动重写——钩子装一次即可：
  ```
  python tools/version_sync.py --install-hook
  ```
- 手动同步：`python tools/version_sync.py`
- 只检查不改（CI/自查用）：`python tools/version_sync.py --check`，不一致返回退出码 1

所以日常只需要改脚本的 `@version`，README 会自己跟上，不用手改任何版本号。

### 怎么确认线上跑的是哪版

看启动那几行日志：

```
🚀 微软积分任务 zy.py v1.1.9 启动          ← tools/zy.py 的版本
✅ 脚本已安装 — 微软积分（优化版） v1.2.0   ← 容器里脚本的 @version
🔎 账号 xxx 脚本已是最新 v1.2.0（已启用）   ← 与 Gitea 源站比对的结果
```

前一行是 `zy.py`，后两行是脚本，**本来就不该相等**。
真正要核对的是后两行是不是同一个版本：不同说明容器还没拉到源站版本，
往上找有没有 `⬆️ 脚本 vA 落后于源站 vB` 以及它后面是否 `install success`。

- 查 `zy.py` 版本（不用等任务跑）：`python3 /app/data/scripts/启动浏览器_朱雀.py --version`
- 核对文件是不是同一份：行数与 MD5 前 8 位写在 `tools/CHANGELOG.md` 对应版本那一节，上传后 `md5sum` 比一下

### 脚本的更新源是 Gitea，不是商店

`tools/sc_deploy.py` 里写死的源站：

```
https://gitea.zh-cc.top/lilonglong/microsoft_rewards/raw/branch/main/microsoft-rewards.user.js
```

`zy.py` 每次开跑前拿它和容器里装着的比，旧了才用 `installByCode` 覆盖安装。
**商店 #6006 只影响别人手动安装，容器根本不看它。**

所以 `❌ 开启「静默更新」失败` 是正常现象：v1.1.6 起已改走 `installByCode` 直接覆盖，
不再依赖那个扩展开关。

### 发版步骤

1. 改代码
2. **只升本次真正改过的那个文件的版本号**（脚本改 `// @version`，其余改 `__version__`）
3. 在 `tools/CHANGELOG.md` **最上面**加一节 `## vX.Y.Z · YYYY-MM-DD`，
   写清：改了什么 / 为什么改 / 影响哪些文件（含行数 + MD5 前 8 位）/ 怎么验证
4. `git add -A && git commit`（钩子会自动把 README 版本表对齐脚本版本）
5. `git push origin main`
6. 按改动范围部署：
   - 动了脚本 → 不用管，下次任务启动自动更新
   - 动了 `tools/zy.py` / `sc_deploy.py` → 面板侧重新拉 `tools/zy.py`，存成 `启动浏览器_朱雀.py`
7. 需要同步商店时再执行：`python tools/sc_sync.py --push --url <webhook>`

> 第 2 步只升真改过的文件，别顺手把四个全升——那会让容器白跑一次脚本重装。

---

## 相关链接

- 脚本主页（脚本猫商店）：https://scriptcat.org/zh-CN/script-show-page/6006
- 仓库：https://gitea.zh-cc.top/lilonglong/microsoft_rewards
