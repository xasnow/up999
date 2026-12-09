# 小诗虫 · up999.cn

**看图读诗，一句一句读懂。** 每首诗配一幅画、逐字拼音、四步时间线讲解与真人朗读，不是背诗打卡。覆盖小学到高中 467 首唐诗宋词，静态站部署于 GitHub Pages，自定义域名 [up999.cn](https://up999.cn)。

**规模基线（2026-12-09）**：467 首作品 / 133 位作者 / 10 个专题 / 467 张封面 / 467 个朗读 mp3 / 652 个静态 HTML 页面。

## 一、项目整体结构

```
up999/
├── .github/workflows/deploy.yml     # GitHub Actions：push main 自动构建并发布 Pages
├── public/                          # 原样发布的静态资源
│   ├── CNAME                        # 自定义域名 up999.cn
│   ├── .nojekyll                    # 跳过 Jekyll 处理
│   ├── favicon.svg / robots.txt     # 图标 + 爬虫规则（含 Sitemap 指向）
│   ├── assets/img/poems/            # 封面：{slug}-cover.webp（少量历史遗留 .jpg）
│   └── assets/audio/poems/          # 朗读音频：{slug}.mp3（24kHz / 单声道 / 64kbps）
│
├── src/
│   ├── layouts/
│   │   └── BaseLayout.astro         # 全站骨架：头部导航 + 三栏布局 + 双侧目录 + 主题/拼音开关 + SEO 标签
│   │
│   ├── components/                  # 可复用组件
│   │   ├── SiteHeader.astro         # 顶部导航（大类入口 + 搜索 + 主题切换）
│   │   ├── SiteTree.astro           # 左侧全站目录树（大类→时期→作者，当前分支自动展开）
│   │   ├── PageToc.astro            # 右侧本页目录（自动采集 h2，滚动高亮）
│   │   ├── MobileNav.astro          # 移动端浮动按钮 + 目录抽屉（全站/本页两个页签）
│   │   ├── PoemDetail.astro         # 作品详情：封面、原文、注释、译文、背景、分步讲解、赏析
│   │   ├── AuthorDetail.astro       # 作者详情：生平、大事记、年表、作品列表
│   │   ├── PinyinText.astro         # 原文渲染：逐字 ruby 拼音 + 注释角标（五七言两两合并一行）
│   │   ├── TimelineStory.astro      # "一步一步读懂"时间线讲解
│   │   ├── AudioButton.astro        # 朗读按钮：优先播放预生成 mp3，缺失时降级浏览器 TTS
│   │   ├── PoemCard / AuthorCard    # 列表卡片
│   │   └── CategoryOverview / EraOverview
│   │
│   ├── pages/                       # 路由（文件名即 URL，见"页面架构"）
│   ├── lib/
│   │   ├── content.ts               # 构建期内容索引：作者→作品、上/下一首、今日一诗、音频/封面寻址
│   │   └── seo.ts                   # SEO：关键词拼装、作品页 JSON-LD（面包屑 + Article）
│   │
│   ├── data/                        # ★ 全部内容以 JSON 维护，改数据 = 改内容
│   │   ├── dynasties.json           # 大类与时期定义（唐诗四时期 / 宋词两时期 / 其他朝代三时期）
│   │   ├── topics.json              # 10 个主题合集（山水、思乡、边塞、送别…）
│   │   ├── site-config.json         # 全站开关：imagesEnabled（配图总开关）
│   │   ├── seo.json                 # SEO 关键词配置（全站默认 + 按大类覆盖）
│   │   ├── pinyin-overrides.json    # 多音字/易错音全局校正
│   │   ├── authors/*.json           # 一位作者一个文件
│   │   └── poems/*.json             # 一首作品一个文件（拼音/注释/译文/背景/讲解）
│   │
│   └── styles/global.css            # 全站样式：三套主题变量、布局、排版
│
├── scripts/                         # 内容与资源生产线（Node 校验 + Python 音频）
├── docs/                            # 口径、清单、方案文档（索引见第七节）
├── astro.config.mjs                 # site: https://up999.cn + sitemap 插件
└── package.json                     # dev / build / validate / preview
```

### 内容数据模型（poems/*.json 关键字段）

| 字段 | 说明 |
|---|---|
| `id` / `slug` | 全局唯一 id（`朝代-时期-作者-slug`）；slug 即 URL、文件名、封面名、音频名 |
| `dynasty` / `era` / `authorId` | 归属大类、时期、作者（决定四级路径） |
| `title` / `titlePinyin` | 标题与标题拼音（页面以 ruby 上标渲染，**朗读标题也按此校正读音**） |
| `lines[]` | `{ text, pinyin[], translation, noteIds[] }` 逐句原文、逐字拼音、单句译文 |
| `notes[]` | 注释词条（word/pinyin/meaning），与 lines 双向引用 |
| `translation` / `background` / `appreciation` | 整首译文、写作背景、赏析 |
| `storyline[]` | 4 步时间线讲解（step 连续，imageStep 可匹配配图） |
| `gradeBand` | `g1-2` / `g3-4` / `g5-6` / `ext`（拓展） |
| `textbook` | 教材归属（用于 /textbook/ 分组页） |
| `tags[]` / `famousLines[]` | 意象标签、名句（供专题与列表页使用） |
| `images.cover` | 封面图 `{src,width,height,alt}`，受 site-config `imagesEnabled` 总开关控制 |

**朗读音频不写进 json**：`src/lib/content.ts` 的 `audioSrcForPoem()` 在构建期检查 `public/assets/audio/poems/{slug}.mp3` 是否存在，存在就输出 `<audio>`，不存在自动降级浏览器 TTS。所以新增音频只要放对文件名，不用改数据。

## 二、页面架构

### URL 设计（四级递进 + 聚合页）

```
/                              首页
/about/                        关于
/search/                       汉字搜索（标题 + 作者，纯前端）
/today.json /search-index.json 构建期生成的接口文件
/404                           错误页

/{大类}/                        大类总览        tangshi | songci | qita
/{大类}/{时期}/                  时期列表        如 /tangshi/shengtang/
/{大类}/{时期}/{作者}/           作者详情
/{大类}/{时期}/{作者}/{作品}/    作品详情

/topics/  /topics/{slug}/      主题合集（10 个）
/textbook/  /textbook/{group}/ 教材分组
/grade/  /grade/{band}/        学段筛选（g1-2 / g3-4 / g5-6 / junior / senior / ext）
/authors/                      作者总览
/famous/                       名句总览
```

- 大类固定三个：`tangshi`（初唐/盛唐/中唐/晚唐）、`songci`（北宋/南宋）、`qita`（汉魏六朝/元/明清，先秦占位待启用）
- 时期 id 由 `dynasties.json` 定义，作者/作品归属决定其 URL
- 面包屑贯穿：首页 / 大类 / 时期 / 作者 / 作品

### 各页面核心内容

| 页面 | 核心内容 |
|---|---|
| 首页 | 今日一诗（构建期按日期轮换）、大类入口卡、按年级筛选的作品网格 |
| 大类总览 | 时期卡（作者数/作品数）+ 代表诗人 |
| 时期列表 | 该时期作者网格 |
| 作者详情 | 作者背景（`#背景`：一句话抓人 + 生平分段）→ 代表名句（`#名句`：各篇名句去重取前 5，点句进作品）→ 作品列表（`#作品`，按写作时间排序） |
| 作品详情 | 封面图 + 「先看图：{时间线第一步}」→ 标题（拼音上标）→ 拼音开关 + 朗读 → 原文（逐字拼音、两两合并一行）→ 整首译文 → 注释与读准提示 → 写作背景（段末回链作者 `#背景`）→ 一步一步读懂（4 步时间线）→ 赏析 → 上一首/下一首 |
| 专题详情 | hero + `guide` 读法导语（约 100 字，讲"怎么读"而非罗列作品）→ 作品网格（四季类分 4 个小节） |
| 学段列表 | 「这个年级读什么」说明（6 个学段各一段读法建议）+ 作品网格 |
| 教材 / 名句 | 跨大类聚合列表，入口互链 |

### 关键交互

- **拼音开关**：全站记忆（localStorage），隐藏拼音时保留字间距
- **主题切换**：右上角循环切换 暖纸日间 / 靛蓝夜读 / 青绿山水，无闪烁恢复
- **朗读**：点一次播预生成 mp3（`preload="auto"`，进页面即加载），无 mp3 时降级 Web Speech API
- **汉字搜索**：输入即搜，只匹配标题与作者名，空输入不返回结果（见 `docs/hanzi-search-plan.md`）
- **双侧目录**（≥1280px）：左侧全站目录树 + 右侧本页章节目录（滚动高亮）；窄屏合并为抽屉

### SEO 方案

- 每页独立 `title` / `description` / `keywords` / canonical / Open Graph
- 关键词配置集中在 `src/data/seo.json`（全站默认 + 大类覆盖），作品页自动追加标题、作者、学段、名句
- 作品页输出 JSON-LD 结构化数据（BreadcrumbList + Article）
- `@astrojs/sitemap` 自动生成 `sitemap-index.xml`，`robots.txt` 已指向；`scripts/indexnow.cjs` 可推 IndexNow

## 三、资源生产线

### 配图

- 尺寸约 1280×960（4:3），交付 ≤150KB 的 webp；体积靠降分辨率压，不靠降质量硬压
- 完整规范与已否决做法见 `docs/配图口径.md`

### 朗读音频（当前口径）

| 项 | 值 |
|---|---|
| 音色 | 全站统一 `multi_female_yingyujiaoxue_v3_uranus_bigtts`（英语教学女声 3.0） |
| 语速 | 1.0（标题、作者另用 0.75 单独合成） |
| 模型 | `doubao-seed-tts-3.0`，火山 `voice.cn-beijing` /api/v3 流式接口 |
| 输出 | 24kHz / 单声道 / 64kbps mp3，`loudnorm I=-16:TP=-1.5:LRA=11` |
| 段落 | 正文每 12 行一段，段间 500ms；标题后 0.4s、作者后 1.2s 静音 |
| 读音 | 正文走 `lines[].pinyin`，标题走 `titlePinyin`，作者走 `namePinyin`；间隔号「·」吞掉，括号内文字照念 |
| 起音 | 首段 +2.2dB / 250ms 指数增益 + 裁前导静音到 20ms（`scripts/audio-head-fix.py`） |
| 验收 | 2.2–2.6 字/秒；单文件 60–200KB |

完整口径（含批次沿革、失败经验、接口硬限制）见 `docs/audio-生成口径.md`。

**2026-12-09 现状**：批次① 149 首 + 标题读音修正 77 首已按上述口径重录上线；剩余 313 首（②24 + ③252 + ④36 + ⑤1）仍是非定稿音色，**按用户要求暂停**，恢复时用 `docs/audio-voice-todo-list.csv` 作清单。

## 四、构建与发布

```powershell
$env:PATH = "D:\dev\nodejs;" + $env:PATH     # Node v24.14.0 / npm 11.9.0
npm run dev                                  # 本地预览 http://localhost:4321
npm run build                                # 652 页面，校验 + 构建，约 50s
npm run validate                             # 只跑内容校验
```

**本地不需要先 build 再推送**：仓库里不提交 `dist/`，`git push origin main` 后由 `.github/workflows/deploy.yml` 在云端构建并发布 Pages，45–90 秒后生效。

发布流程：

1. 改内容/资源 →（可选）本地 `npm run build` 自检
2. `git add`（确认不含 `scripts/volc-config.local.json`）→ `git commit` → `git push origin main`
3. 查 Actions：`Invoke-RestMethod "https://api.github.com/repos/xasnow/up999/actions/runs?per_page=1"`，`conclusion=success` 即上线
4. 抽查线上资源：`https://up999.cn/assets/audio/poems/{slug}.mp3`、`.../img/poems/{slug}-cover.webp` 应 200

## 五、常用操作

| 目标 | 做法 |
|---|---|
| 加一首诗 | 复制 `src/data/poems/` 任一文件，改字段，`npm run build`（自动校验） |
| 加一位作者 | 复制 `src/data/authors/` 任一文件，改字段 |
| 换/开关配图 | 替换 `public/assets/img/poems/{slug}-cover.webp`；总开关在 `site-config.json` |
| 加/换朗读 | `D:\dev\python314\python.exe scripts\gen-audio-long.py --ids {slug} --out {临时目录} --force`，再 `scripts\audio-head-fix.py` 过一遍，拷进 `public/assets/audio/poems/` |
| 批量补音频 | `python scripts/batch-audio.py --dry` 看缺失，去掉 `--dry` 实跑 |
| 审标题/作者读音 | `python scripts/title-audit.py`，新增篇目入库前必跑 |
| 改配色/字体 | `src/styles/global.css` 顶部 `:root` 变量 |

**环境注意**：系统 `python`（3.13）缺 `aiohttp` / `imageio_ffmpeg`，音频脚本必须用 `D:\dev\python314\python.exe`；ffmpeg 走 `imageio_ffmpeg` 自带的 9.0.2。

## 六、约定

- **密钥不入库**：`scripts/volc-config.local.json` 已在 `.gitignore`，任何提交前先 `git status` 确认
- **占位图不引用**：缺图时宁可不挂 `images.cover`，也不要指向不存在的文件（构建期会校验）
- **一次性脚本**：探索性脚本以 `_` 开头，跑完即删，不进仓库
- **音频/图片命名**：一律 `{slug}.mp3` / `{slug}-cover.webp`，与 slug 严格对齐

## 七、文档索引

| 文档 | 内容 |
|---|---|
| `docs/项目迭代记录.md` | 按时间记录每次迭代做了什么、为什么、结论 |
| `docs/audio-生成口径.md` | 朗读音频的完整口径：音色语速、分段、读音校正、首字修复、踩过的坑 |
| `docs/audio-batch-manifest.md` | 5 个批次的总览与逐条明细（467 首全量） |
| `docs/audio-batches.csv` | 同上，机器可读版（批次/时长/字数/字每秒/体积） |
| `docs/audio-voice-todo-list.csv` | 尚未换到定稿音色的 313 首清单（含当前音色） |
| `docs/hanzi-search-plan.md` | 汉字搜索方案（已实施，兼实现说明） |
| `docs/SEO诊断与流量优化方案.md` | SEO 现状诊断 + 优先级建议 |
| `docs/SEO关键词词表与落地页映射.md` | 关键词词表与落地页映射规划 |
