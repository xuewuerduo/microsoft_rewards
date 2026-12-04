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