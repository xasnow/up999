# up999.cn 古诗词站 · SEO 诊断与流量优化方案

> 诊断时间：2026-12-03　对象：`D:\weiyun\code\trae\14古诗词网站`（Astro 7 静态站）

---

## 一、执行摘要

这是一个**完成度很高、数据驱动、内容扎实**的静态站：467 首诗词、133 位作者、10 个专题、629 个静态 HTML 页面，四级语义化 URL，逐字拼音 + 分步讲解 + AI 配图 + 朗读的差异化体验。SEO 基础框架（独立 title/description/keywords/canonical/OG、sitemap、百度验证、作品页 JSON-LD）已经搭好，**问题不在"没做 SEO"，而在几个关键环节没闭环**：

| 优先级 | 核心问题 | 影响面 |
|---|---|---|
| P0 | 定时构建缺失：`todayPoem()` 是构建期轮换，但 `deploy.yml` 只在 push 时触发，"今日一诗"实际不会每天更新；sitemap 无 `lastmod` | 内容新鲜度信号丢失，站点被判定为"静止站" |
| P0 | 结构化数据只覆盖作品页；首页/大类/作者/专题无 JSON-LD；Article 缺 `datePublished`/`dateModified`；无 `og:image` | 富摘要、知识图谱、社交分享全部缺失 |
| P0 | 站内搜索是纯前端（`search-index.json` 按需 fetch），搜索引擎抓不到结果页；无高频查询静态落地页 | 大量长尾搜索流量无法承接 |
| P0 | 只有百度站长验证，无 Google / Bing / 360 / 搜狗 | 除百度外的搜索渠道无法验证收录 |
| P1 | 467 张 JPG（1120×840，约 140KB/张）无 WebP/AVIF；无 image sitemap；描述性 alt 不足 | 图片搜索流量与 Core Web Vitals 双输 |
| P1 | 模板化 description 重复（时期页全站同一句）；专题页 `keywords` 错用 `tangshi`；无教材版本索引 | 同质化页面、相关性稀释 |
| P2 | `keywords` 标签 Google 已忽略；twitter card 为 `summary`；无 `www`/`http` 重定向核验 | 边际收益，但成本低 |

---

## 二、工程画像（依据源码）

### 2.1 技术栈与规模
- 框架：Astro `^7.4.13`，`@astrojs/sitemap ^3.7.6`，Node ≥ 22.23.4（`package.json:6-24`）
- 部署：GitHub Pages + Actions（`.github/workflows/deploy.yml`），自定义域名 `up999.cn`（`CNAME`、`astro.config.mjs:6`）
- 内容量：`src/data/poems/*.json` = **467**，`src/data/authors/*.json` = **133**，专题 10 个（`src/data/topics.json`）
- 产物：`dist/` **629** 个 HTML；`sitemap-0.xml` **628** 条 URL（唐诗 464 / 宋词 89 / 其他 61 / 专题 11 / 首页、关于、搜索各 1）

### 2.2 URL 架构（四级递进）
```
/                              首页
/tangshi|songci|qita/          大类总览
/{大类}/{时期}/                时期作者列表
/{大类}/{时期}/{作者}/         作者详情
/{大类}/{时期}/{作者}/{作品}/  作品详情
/topics/{slug}/                专题聚合
/search/                       站内搜索
```
`poemPath()` / `authorPath()` 定义于 `src/lib/content.ts:78-84`，面包屑贯穿四级，内链丰富（作者页、相关推荐 `relatedPoems()`、上一篇/下一篇 `poemNeighbors()`、专题互链 `topicsOfPoem()`）。

### 2.3 现有 SEO 实现盘点
| 能力 | 实现位置 | 状态 |
|---|---|---|
| 独立 title/description/keywords/canonical | `src/layouts/BaseLayout.astro:38-41` | ✅ |
| Open Graph（type/site_name/title/description/url） | `BaseLayout.astro:42-46` | ⚠️ 缺 `og:image` |
| JSON-LD | `src/lib/seo.ts:54-81`，仅作品页引入 | ⚠️ 仅作品页 |
| 关键词集中配置与自动扩展 | `src/data/seo.json`、`src/lib/seo.ts:11-47` | ✅ 思路正确 |
| sitemap / robots.txt | `astro.config.mjs:8`、`public/robots.txt` | ⚠️ 无 lastmod/changefreq/priority/image |
| 百度站长验证 | `BaseLayout.astro:53` | ⚠️ 仅百度 |
| 语义化 h1/h2、面包屑、图片 alt | `PoemDetail.astro`、`PinyinText.astro` | ✅ |
| 原创内容（逐字拼音、译文、背景、4 步时间线讲解） | `src/data/poems/*.json` | ✅ 强差异化 |

---

## 三、网站定位

### 3.1 现状判断
README 与首页文案定位为"面向小学生的古诗词学习网站"。但内容结构实际是**资料库 + 学习工具**的混合体：
- 资料库属性：按朝代/时期/作者组织的 467 首作品、作者生平年表
- 学习工具属性：逐字 ruby 拼音、读准提示、逐句注释、翻译写作背景、4 步时间线讲解、AI 配图、朗读、学段筛选

### 3.2 建议定位
> **"部编版（人教版）小学古诗词同步学习助手" —— 把教材同步做成第一入口，用"读懂每一句"的讲解差异化，用"拼音 + 配图 + 朗读"建立.child-first 体验壁垒。**

理由：
1. "古诗大全/唐诗三百首"是红海词，头部站（古诗文网等）权威度高，正面竞争不划算；
2. "小学生必背古诗""古诗拼音版""课文同步讲解"是**意图明确、转化率高、长尾丰富**的蓝海词群，与现有内容 100% 匹配；
3. 站内已有 `gradeBand`（g1-2/g3-4/g5-6/ext）和 `textbook` 字段（`PoemDetail.astro:69` 已在渲染），**教材同步索引页的数据基础已经存在，只差页面化**。

### 3.3 用户画像与搜索意图
| 人群 | 典型搜索 | 承接页面 |
|---|---|---|
| 小学生（自主） | "静夜思拼音""悯农译文" | 作品详情页 |
| 家长（辅导） | "三年级必背古诗""李白的诗小学" | 教材索引页 / 作者页 |
| 老师（备课） | "《春晓》教学背景""思乡古诗有哪些" | 作品页 / 专题页 |
| 泛兴趣用户 | "关于月亮的古诗""送别诗" | 专题页 |

---

## 四、问题清单（按影响排序）

### P0 — 必须优先解决

**1. 定时构建缺失，"今日一诗"名不副实 + sitemap 无更新时间**
- 证据：`src/lib/content.ts:107-111` `todayPoem()` 用 `Date.now()` 取模轮换，是**构建期计算**；`.github/workflows/deploy.yml:3-6` 只有 `push` 和 `workflow_dispatch` 触发器，无 `schedule`。
- 后果：站点不 push 就永远是同一首"今日一诗"；`sitemap-0.xml` 经检查无 `<lastmod>`，搜索引擎拿不到任何更新信号。
- 修复：加每日 cron 构建（见 5.1）；sitemap 输出 `lastmod`/`changefreq`/`priority`（见 5.2）。

**2. 结构化数据覆盖严重不足**
- 证据：`src/lib/seo.ts:53-81` 只定义 `poemJsonLd()`，仅 3 个作品页模板引用；`poemJsonLd()` 的 `article` 对象（`seo.ts:68-79`）无 `datePublished`/`dateModified`，但 `poems/*.json` 里有 `updatedAt` 字段可用。
- 后果：首页、大类、作者、专题页无法获得富摘要；文章类富摘要、Google 知识面板信号弱。
- 修复：全站铺 `WebSite` + `Organization` + `BreadcrumbList`；作品页补 `datePublished`/`dateModified`；专题页用 `CollectionPage`；作者页用 `ProfilePage`/`Person`。

**3. 搜索页是"空壳"，前端检索内容不可索引**
- 证据：`src/pages/search.astro:49-86` 用 JS `fetch('/search-index.json')` 前端检索，HTML 中无结果内容；`dist/search-index.json` 是独立 JSON。
- 后果："静夜思 拼音""李白的诗"这类高频查询，搜索引擎只会索引到空的搜索框页面。
- 修复：为高频查询词（教材篇目、著名作者、名句）生成静态聚合页（见 5.4）。

**4. 搜索引擎账号覆盖不全**
- 证据：`BaseLayout.astro:53` 仅 `baidu-site-verification`。
- 修复：Google Search Console、Bing Webmaster、360 搜索、搜狗站长全部提交并验证；GSC 提交 sitemap，开启 IndexNow（Bing/360/搜狗均支持）。

### P1 — 影响流量天花板

**5. 图片资源未优化、无图片搜索流量**
- 证据：`public/assets/img/poems/*.jpg` 共 467 张，单张约 120–155KB、尺寸 1120×840；`PoemDetail.astro:76-82` 封面已设 `fetchpriority="high"`（好），但列表卡片 `PoemCard.astro` 无 `loading="lazy"`；`sitemap-0.xml` 中 `image:image` 出现 0 次；封面 alt 形如"《哀江头》场景插图"，描述性弱。
- 修复：批量转 WebP（体积可降 50–70%）+ 列表图懒加载 + 生成 image sitemap + alt 改为"《静夜思》诗意插画：床前明月光，疑是地上霜"这类含诗句的描述。

**6. 页面描述同质化、关键词错配**
- 证据：`src/pages/tangshi/[era]/index.astro:16` 时期页 description 固定为"唐诗作者列表，按时期和生年排序。"（其余时期页相同）；`src/pages/topics/index.astro:13` 专题页 `keywords={pageKeywords('tangshi')}`，用的是唐诗关键词。
- 修复：按时期/专题动态描述（例："盛唐诗人有哪些？李白、杜甫……共 N 位诗人、M 首作品，带拼音与讲解"）；专题页配独立关键词。

**7. 教材同步索引缺失**
- 证据：`src/data/poems/*.json` 有 `gradeBand`、`textbook` 字段，`PoemDetail.astro:69` 已展示 textbook，但 `src/pages` 下无教材/年级聚合路由。
- 修复：新增 `/grade/{g1-2|g3-4|g5-6}/`、`/textbook/{版本}/{册次}/` 静态页，承接"三年级下册古诗"等高转化词。

### P2 — 边际优化

**8.** `keywords` meta（`BaseLayout.astro:40`）Google 已忽略，百度权重也低；重心应移到 title 前 30 字、description 前 80 字、H1、正文首段。
**9.** `og:type` 全站写死 `website`（`BaseLayout.astro:42`），作品页应为 `article`；`twitter:card` 为 `summary`（`:47`），应改 `summary_large_image` 并配 `twitter:image`。
**10.** 需核验 `http → https`、`www → 裸域`、尾部斜杠的 301 一致性（GitHub Pages + CNAME 场景常见重复内容源）。
**11.** Core Web Vitals：首屏封面 1120px 宽图在移动端偏大，建议 `srcset` 多尺寸 + `sizes`；字体与主题切换已做无闪烁（`BaseLayout.astro:54-59`），CLS 风险低。

---

## 五、优化方案（可执行）

### 5.1 加定时构建（解决 P0-1）

`.github/workflows/deploy.yml` 增加：
```yaml
on:
  schedule:
    - cron: '0 1 * * *'    # UTC 01:00 = 北京时间 09:00，每天重构建"今日一诗"
  push:
    branches: [main]
  workflow_dispatch:
```
> 注意：GitHub Actions 定时在高峰期可能延迟数分钟，可接受。若需精确，可改为 Cloudflare Workers Cron 触发 `workflow_dispatch`（repository_dispatch）。

### 5.2 sitemap 补充更新信号（解决 P0-1）✅ 已实施

`astro.config.mjs`（已按 `@astrojs/sitemap ^3.7.6` 实际 API 修正并验证）：
```js
integrations: [sitemap({
  // 全局默认；作品页等有真实更新时间的页面可另行覆写 lastmod
  changefreq: 'weekly',
  priority: 0.7,
  serialize(item) {          // 注意：参数是 SitemapItem（url/lastmod/changefreq/priority/links），不是 path/lastModified
    const path = new URL(item.url).pathname;
    return {
      ...item,
      // 不注入构建时间，避免每日构建时把全站 lastmod 刷成当天（伪造新鲜度）
      changefreq: path === '/' ? 'daily' : item.changefreq,
      priority: path === '/' ? 1
        : path.split('/').filter(Boolean).length >= 4 ? 0.9
        : item.priority,
    };
  },
})]
```
验证结果：构建通过、628 条 URL、首页 `daily`/`1.0`、作品页 `0.9`、其他 `0.7`，无 `lastmod`（不伪造）。
后续增强：若要用诗作真实修改时间，可在各 `[poem].astro` 的 `getStaticPaths()` 中通过 `props` 传递 `updatedAt`，再由自定义构建后脚本把 `lastmod` 写入 sitemap（该版本 sitemap 集成本身不从页面 props 读取 lastmod）；数据字段 `poems/*.json` 的 `updatedAt` 已存在（如 `aijiangtou.json` 为 `2026-11-26`）。

### 5.3 结构化数据全景（解决 P0-2）

在 `src/lib/seo.ts` 扩展：
- `siteJsonLd()`：`WebSite` + `Organization` + `SearchAction`（首页）
- `breadcrumbJsonLd(items)`：抽出通用面包屑，作品页/作者页/专题页共用
- `poemJsonLd()`：Article 补 `datePublished`/`dateModified`（取 `poem.updatedAt`）、`keywords`、`about`
- `authorJsonLd()`：`ProfilePage` + `Person`（作者页）
- `topicJsonLd()`：`CollectionPage`（专题页）

`BaseLayout` 的 `og:type` 改为 Props 可覆盖（作品页传 `article`），并新增 `og:image` / `twitter:image` Prop（有封面时传入）。

### 5.4 承接搜索意图的静态落地页（解决 P0-3）

新增路由（均可由现有数据自动生成）：
| 路由 | 目标关键词 | 数据来源 |
|---|---|---|
| `/grade/g3-4/` | "三年级必背古诗" | `poems.filter(gradeBand)` |
| `/textbook/{版本}/{册次}/` | "部编版三年级下册古诗" | `poem.textbook` |
| `/author-index/` | "唐代诗人有哪些" | `authors` 按朝代分组 |
| `/famous/`（名句站） | "关于月亮的诗句" | `poem.famousLines` + tags |
| `/topics/{slug}/` 增强 | "送别诗/思乡诗" | 已有，需补 JSON-LD 与 description |

同时把首页搜索框旁的高频词做成静态链接（指向上述页面），形成内链闭环。

### 5.5 图片 SEO 与性能（解决 P1-5）

1. 用 `scripts/compress-images.py` 或 sharp 批转 WebP，输出到 `public/assets/img/poems/*.webp`，保留 JPG 作为 fallback；`getCover()`（`content.ts:9-11`）返回 srcset。
2. `PoemCard` / 专题卡片图片加 `loading="lazy" decoding="async"`；封面保持 `fetchpriority="high"` 并补 `srcset/sizes`。
3. sitemap 图片扩展：在 `serialize` 中返回 `images: [{ loc, title, caption }]`，或构建后脚本注入。
4. alt 模板改为含诗句的描述：`《${title}》诗意插画：${lines[0].text}`，比"场景插图"更有索引价值。

### 5.6 内容与元数据治理（解决 P1-6）

- 时期页 description 动态化：`${dynasty.label}${era.label}诗人有哪些？共 ${authors} 位诗人、${poems} 首作品，带拼音、译文与分步讲解。`
- 专题页 `keywords` 用 `pageKeywords('topics')`，并在 `seo.json` 新增 `topics` 条目（"思乡诗,送别诗,边塞诗,田园诗,节日古诗..."）。
- 每页 description 前 80 字植入核心词，title 前 30 字放主关键词（当前作品页 title 为"标题 · 作者 · 每天一首小古诗"，建议把高价值词前置，如"《静夜思》拼音版·译文讲解 · 李白"）。

### 5.7 站外与数据闭环（解决 P0-4）

1. 一次性完成：Google Search Console、Bing Webmaster Tools、360 站长、搜狗站长验证（验证 meta 标签加入 `BaseLayout.astro` 的 head），提交 sitemap。
2. 开启 IndexNow 推送（每次构建后 POST 新 URL），加速收录。
3. 数据看板：GSC 的"覆盖率/展现/点击/平均排名" + 百度站长"索引量/流量与关键词"每周复盘，按 quo 词调整页面 title/description。
4. 分发：家长社群、教育类论坛、小红书/公众号（"每天一首小古诗"IP 化），争取自然外链。

---

## 六、实施路线图

| 阶段 | 工作项 | 预期收益 |
|---|---|---|
| 第 1 周（P0） | 定时构建 + sitemap lastmod + 全站 JSON-LD + 搜索引擎验证与 sitemap 提交 | 收录速度、富摘要、新鲜度信号 |
| 第 2–3 周（P1） | 教材/年级/名句落地页 + 描述与关键词治理 + WebP + 图片 sitemap | 长尾词覆盖、图片流量、CWV |
| 第 4 周起（P2） | OG 完善、重定向核验、IndexNow、数据复盘迭代 | 分享转化、边际排名提升 |

## 七、验收指标

- **收录**：`site:up999.cn` 结果数从当前水平 → 覆盖 628+ 页面；GSC 覆盖率 > 95%
- **结构化数据**：GSC"增强功能"中面包屑/文章全部有效，0 错误
- **核心词排名**：「小学生必背古诗」「古诗拼音版」「静夜思拼音」等进入前 20
- **流量**：上线后 30 天自然搜索流量建立基线，90 天目标环比 +100%（以 GSC/百度统计为准）
- **性能**：Lighthouse 移动端 Performance ≥ 90，LCP < 2.5s

---

## 附：本次诊断的关键源码索引

- `astro.config.mjs:5-9` — site/base/sitemap 配置
- `src/layouts/BaseLayout.astro:33-60` — head 全部 meta 与验证标签
- `src/lib/seo.ts:1-81` — 关键词拼装、JSON-LD 生成（仅作品页）
- `src/data/seo.json:1-10` — 关键词配置
- `src/lib/content.ts:78-111` — URL 路径函数与 `todayPoem()` 构建期轮换
- `src/pages/tangshi/[era]\[author]\[poem].astro:20-25` — 作品页 SEO 传参
- `src/pages/tangshi/[era]/index.astro:16` — 时期页模板化 description
- `src/pages/topics/index.astro:10-14` — 专题页关键词错配
- `src/pages/search.astro:49-86` — 前端按需加载搜索索引
- `.github/workflows/deploy.yml:3-6` — 仅 push 触发，无 schedule
- `public/robots.txt:1-4` — 爬虫规则与 sitemap 指向

---

## 八、实施状态（2026-12-03 更新）

本方案 P0–P2 的代码工作已全部落地，构建通过（649 页）。逐项状态：

| 项 | 状态 | 落地位置 |
|---|---|---|
| 每日定时构建 + sitemap changefreq/priority | ✅ | `.github/workflows/deploy.yml`（cron `0 1 * * *`）、`astro.config.mjs` serialize |
| 全站 JSON-LD（WebSite/Organization/SearchAction、Collection、Article、ProfilePage、Breadcrumb、Era、Topic） | ✅ | `src/lib/seo.ts` 重写 + 各页面模板 |
| OG / Twitter Card 完善（og:type/image/alt、summary_large_image） | ✅ | `src/layouts/BaseLayout.astro` |
| 作品页 title 前置主关键词、description 植入学段与名句 | ✅ | 三大类 `[poem].astro` |
| 教材/年级/名句/诗人索引落地页（20 页） | ✅ | `src/pages/{grade,textbook,authors,famous}/`；`src/lib/content.ts` 新增 textbookGroups 等 |
| 描述与关键词治理（首页/大类/时期/作者/专题） | ✅ | 各页面模板 + `src/data/seo.json` |
| 图片 WebP（等比缩至宽 960，q70，逐张择优，63.8→38.7MB） | ✅ | `scripts/convert-images-webp.cjs` + 467 个 JSON + 464 张 WebP |
| 图片懒加载 / decoding | ✅ | `AuthorDetail.astro`、`AuthorCard.astro`、`TimelineStory.astro` |
| Image Sitemap（`<image:image>` 467 条） | ✅ | `astro.config.mjs` buildPoemCoverMap + namespaces.image |
| IndexNow 自动推送（每日首页 / push 全站） | ✅ | `scripts/indexnow.cjs` + `deploy.yml`；key 文件随 public 部署 |
| 搜索页 noindex（薄内容） | ✅ | `src/pages/search.astro` |
| 百度站长验证 | ✅（原有） | `BaseLayout.astro` meta |
| 其余站长验证（Google/Bing/360/搜狗） | ⏳ 待用户提供验证码 | `BaseLayout.astro` 已留注释位，填入即可 |

**仍需人工在站外完成（代码无法代劳）**：
1. 到 Google Search Console、Bing Webmaster Tools、360 站长、搜狗站长注册并验证域名，把各自验证码填入 `BaseLayout.astro` 对应 meta 位，提交 `sitemap-index.xml`。
2. 在百度站长提交 sitemap、确认 IndexNow key 文件可访问（https://up999.cn/880b58cf12614411b141c0d86f96d62c.txt）。
3. 按"验收指标"每周用 GSC / 百度统计复盘，围绕核心词迭代 title/description。

