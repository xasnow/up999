import dynastiesData from '../data/dynasties.json';
import topicsData from '../data/topics.json';
import siteConfig from '../data/site-config.json';
import { existsSync } from 'node:fs';
import path from 'node:path';

/** 全站配图开关（src/data/site-config.json）：false 隐藏封面/分镜，代码与数据保留 */
export const IMAGES_ENABLED = siteConfig.imagesEnabled !== false;

/** 旗下站点外链（顶栏右侧 + 页脚「旗下站点」区块）：src/data/site-config.json siblingSites */
export const SIBLING_SITES = siteConfig.siblingSites ?? [];

/** 取作品封面；配图关闭时返回 null，页面自动退回文字占位 */
export function getCover(poem: any): any {
  return IMAGES_ENABLED ? (poem.images?.cover ?? null) : null;
}

const AUDIO_DIR = path.join(process.cwd(), 'public', 'assets', 'audio', 'poems');
const AUDIO_BASE = '/assets/audio/poems/';

/** 朗读音频地址：仅当预生成 MP3 存在时返回站内路径，否则 null（AudioButton 走浏览器 TTS 降级） */
export function audioSrcForPoem(poem: any): string | null {
  return existsSync(path.join(AUDIO_DIR, `${poem.slug}.mp3`))
    ? `${AUDIO_BASE}${poem.slug}.mp3`
    : null;
}

/**
 * 描述性封面 alt：诗名 + 作者 + 意象（名句），替代千篇一律的"《X》场景插画"。
 * 用于图片搜索长尾，也是《X》配图/赏析的机器可读信号。
 */
export function coverAlt(poem: any, author?: any): string {
  const cover = getCover(poem);
  if (!cover) return '';
  const who = author?.name ?? poem.authorName ?? '';
  // 取名句的前半句作为意象，去掉标点，限长避免 alt 过长
  const imagery = String(poem.famousLines?.[0] ?? '')
    .split(/[，。？！；,?!;]/)[0]
    .replace(/\s+/g, '')
    .slice(0, 12);
  const parts = [`${poem.title}配图`];
  if (who) parts.push(who);
  if (imagery) parts.push(imagery);
  return parts.join('·') + ' · up999.cn';
}

// 构建期一次性读取全部数据，生成索引（作者→作品、时期→作者、上一首/下一首）
const authorModules = import.meta.glob('../data/authors/*.json', {
  eager: true,
  import: 'default'
});
const poemModules = import.meta.glob('../data/poems/*.json', {
  eager: true,
  import: 'default'
});

export const dynasties: any[] = dynastiesData as any[];
export const topics: any[] = topicsData as any[];
export const authors: any[] = Object.values(authorModules) as any[];
export const poems: any[] = Object.values(poemModules) as any[];

export function getDynasty(id: string): any {
  return dynasties.find((d) => d.id === id);
}

export function getEra(dynastyId: string, eraId: string): any {
  const d = getDynasty(dynastyId);
  return d ? d.eras.find((e: any) => e.id === eraId) : undefined;
}

export function getAuthor(id: string): any {
  return authors.find((a) => a.id === id);
}

export function authorsOfDynasty(dynastyId: string): any[] {
  return authors.filter((a) => a.dynasty === dynastyId);
}

export function authorsOfEra(dynastyId: string, eraId: string): any[] {
  return authors
    .filter((a) => a.dynasty === dynastyId && a.era === eraId)
    .sort((x, y) => (x.birthYear ?? 9999) - (y.birthYear ?? 9999));
}

export function poemsOfDynasty(dynastyId: string): any[] {
  return poems.filter((p) => p.dynasty === dynastyId);
}

export function poemsOfEra(dynastyId: string, eraId: string): any[] {
  return poems.filter((p) => p.dynasty === dynastyId && p.era === eraId);
}

/** 同一作者的作品按写作时间排序（writtenYear + orderInAuthor） */
export function poemsOfAuthor(authorId: string): any[] {
  return poems
    .filter((p) => p.authorId === authorId)
    .sort(
      (a, b) => a.writtenYear - b.writtenYear || a.orderInAuthor - b.orderInAuthor
    );
}

/** 同一作者内的上一首/下一首（不跨作者，与方案 3.3 结论一致） */
export function poemNeighbors(poem: any): { prev: any; next: any } {
  const list = poemsOfAuthor(poem.authorId);
  const idx = list.findIndex((p) => p.id === poem.id);
  return {
    prev: idx > 0 ? list[idx - 1] : null,
    next: idx >= 0 && idx < list.length - 1 ? list[idx + 1] : null
  };
}

export function authorPath(author: any): string {
  return `/${author.dynasty}/${author.era}/${author.slug}/`;
}

export function poemPath(poem: any): string {
  return `/${poem.dynasty}/${poem.era}/${poem.authorId}/${poem.slug}/`;
}

export function eraPath(dynastyId: string, eraId: string): string {
  return `/${dynastyId}/${eraId}/`;
}

export function countsOfEra(dynastyId: string, eraId: string): { authors: number; poems: number } {
  return {
    authors: authorsOfEra(dynastyId, eraId).length,
    poems: poemsOfEra(dynastyId, eraId).length
  };
}

export function gradeLabel(band: string): string {
  const map: Record<string, string> = {
    'g1-2': '一~二年级',
    'g3-4': '三~四年级',
    'g5-6': '五~六年级',
    junior: '初中',
    senior: '高中名篇',
    ext: '拓展'
  };
  return map[band] ?? band;
}

/** 首页/落地页学段筛选顺序：小学分年级 → 初中 → 高中名篇 → 拓展 */
export const STAGE_BANDS: string[] = ['g1-2', 'g3-4', 'g5-6', 'junior', 'senior', 'ext'];

/**
 * 按 UTC 天数取诗：同一天所有访客看到同一首，跨天自动换。
 * 前端脚本用同一算法（Date.now()/86400000）从 /today.json 选诗，无需重新构建。
 */
export function poemOfDay(dayIndex?: number): any {
  const day = dayIndex ?? Math.floor(Date.now() / 86400000);
  return poems[((day % poems.length) + poems.length) % poems.length];
}

/** 今日一诗：构建期快照（供 SEO），运行时由前端按日期切换 */
export function todayPoem(): any {
  return poemOfDay();
}

// ---------- 专题（按 tags 聚合，数据见 src/data/topics.json） ----------

export function topicPath(topic: any): string {
  return `/topics/${topic.slug}/`;
}

/** 主题的标签池：有 sections 用全部小节的并集，否则用 tags */
export function topicTagPool(topic: any): string[] {
  if (topic.sections?.length) return topic.sections.flatMap((s: any) => s.tags);
  return topic.tags ?? [];
}

const GRADE_ORDER: Record<string, number> = {
  'g1-2': 0, 'g3-4': 1, 'g5-6': 2, junior: 3, senior: 4, ext: 5
};

/** 匹配某主题的作品：按学段由低到高、再按拼音排序，方便按难度阅读 */
export function poemsOfTopic(topic: any): any[] {
  const pool = new Set(topicTagPool(topic));
  return poems
    .filter((p) => (p.tags ?? []).some((t: string) => pool.has(t)))
    .sort(
      (a, b) =>
        (GRADE_ORDER[a.gradeBand] ?? 9) - (GRADE_ORDER[b.gradeBand] ?? 9) ||
        String(a.titlePinyin ?? a.title).localeCompare(String(b.titlePinyin ?? b.title), 'zh')
    );
}

/** 一首诗属于哪些主题（详情页底部互链用） */
export function topicsOfPoem(poem: any): any[] {
  return topics.filter((t) => {
    const pool = new Set(topicTagPool(t));
    return (poem.tags ?? []).some((x: string) => pool.has(x));
  });
}

/** 与某首诗共享标签最多的作品（详情页底部推荐，不含自身） */
export function relatedPoems(poem: any, n = 6): any[] {
  const mine = new Set(poem.tags ?? []);
  return poems
    .filter((p) => p.id !== poem.id)
    .map((p) => ({ p, shared: (p.tags ?? []).filter((t: string) => mine.has(t)).length }))
    .filter((x) => x.shared > 0)
    .sort(
      (a, b) =>
        b.shared - a.shared ||
        (GRADE_ORDER[a.p.gradeBand] ?? 9) - (GRADE_ORDER[b.p.gradeBand] ?? 9)
    )
    .slice(0, n)
    .map((x) => x.p);
}

// ---------- 教材 / 年级聚合（SEO 落地页用） ----------

export interface TextbookGroup {
  id: string;      // 如 "3-xia"
  label: string;   // 如 "三年级下册"
  short: string;   // 如 "三下"
  poems: any[];
}

const CN_NUM: Record<string, string> = {
  一: '1', 二: '2', 三: '3', 四: '4', 五: '5', 六: '6', 七: '7', 八: '8', 九: '9'
};

/** 把各种 textbook 写法（部编版语文X年级上册/下册、带括号说明等）归一为 年级+册次 */
function normalizeTextbook(tb: string): { id: string; label: string } | null {
  const m = tb.match(/([一二三四五六七八九])年级(上册|下册)/);
  if (!m) return null;
  return {
    id: `${CN_NUM[m[1]]}-${m[2] === '上册' ? 'shang' : 'xia'}`,
    label: `${m[1]}年级${m[2]}`
  };
}

/** 归一化后的教材分组（仅含部编版小学/初中教材篇目，按年级册次排序） */
export function textbookGroups(): TextbookGroup[] {
  const map = new Map<string, TextbookGroup>();
  for (const p of poems) {
    const n = normalizeTextbook(p.textbook ?? '');
    if (!n) continue;
    let g = map.get(n.id);
    if (!g) {
      const short = n.label.replace('年级', '').replace('上册', '上').replace('下册', '下');
      g = { id: n.id, label: n.label, short, poems: [] };
      map.set(n.id, g);
    }
    g.poems.push(p);
  }
  const order = (g: TextbookGroup) => {
    const [n, v] = g.id.split('-');
    return parseInt(n, 10) * 10 + (v === 'shang' ? 0 : 1);
  };
  return Array.from(map.values()).sort((a, b) => order(a) - order(b));
}

/** 某教材册次的作品 */
export function poemsOfTextbook(id: string): any[] {
  return textbookGroups().find((g) => g.id === id)?.poems ?? [];
}

/** 某学段的作品（按拼音排序） */
export function poemsOfGrade(band: string): any[] {
  return poems
    .filter((p) => p.gradeBand === band)
    .sort((a, b) =>
      String(a.titlePinyin ?? a.title).localeCompare(String(b.titlePinyin ?? b.title), 'zh')
    );
}

/** 大类内代表诗人：按作品数取前 N 位 */
export function featuredAuthors(dynastyId: string, n = 6): any[] {
  return authorsOfDynasty(dynastyId)
    .map((a) => ({ author: a, count: poemsOfAuthor(a.id).length }))
    .sort((x, y) => y.count - x.count)
    .slice(0, n)
    .map((x) => x.author);
}
