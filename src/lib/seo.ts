import seoData from '../data/seo.json';
import { getDynasty, gradeLabel, authorPath, poemPath, eraPath, topicPath, audioSrcForPoem, coverAlt } from './content';

/** 全站绝对地址前缀，用于 JSON-LD / OG 等需要绝对 URL 的场景 */
export const SITE_URL = 'https://up999.cn';
export const SITE_NAME = '小诗虫 · up999.cn';

export const SITE_KEYWORDS = seoData as {
  site: string;
  pages: Record<string, string>;
  _comment?: string;
};

/** 按大类取 seo.json 配置的关键词 */
export function pageKeywords(key: string): string {
  return SITE_KEYWORDS.pages[key] ?? SITE_KEYWORDS.site;
}

/** 作品页关键词：大类关键词 + 标题/作者/学段/名句 + 配图详解朗读 */
export function poemKeywords(poem: any, author: any): string {
  const base = pageKeywords(poem.dynasty);
  const isCi = poem.dynasty === 'songci';
  const parts = [
    `${poem.title}`,
    `${poem.title}拼音版`,
    `${poem.title}译文`,
    `${poem.title}详解`,
    `${author.name}的诗`,
    `${author.name}`,
    `${gradeLabel(poem.gradeBand)}必背`,
    '古诗词配图',
    '逐字拼音',
    isCi ? '宋词朗读' : '古诗朗读'
  ];
  if (poem.famousLines?.[0]) parts.push(poem.famousLines[0]);
  return `${base}, ${parts.join(', ')}, ${poemDifferentKeywords(poem)}`;
}

/** 作者页关键词：大类关键词 + 作者背景/生平/代表作 */
export function authorKeywords(author: any, dynastyLabel: string): string {
  const base = pageKeywords(author.dynasty);
  const parts = [
    `${author.name}`,
    `${author.name}简介`,
    `${author.name}生平`,
    `${author.name}背景`,
    `${author.name}的诗`,
    `${author.name}代表作`,
    `${dynastyLabel}${poemNoun(author.dynasty)}`,
    '古诗词配图',
    '逐字拼音'
  ];
  return `${base}, ${parts.join(', ')}`;
}

function poemNoun(dynastyId: string): string {
  return dynastyId === 'songci' ? '词人' : '诗人';
}

/** 作品页差异化关键词（配图/详解/朗读/背景），按大类出词：唐诗不说"宋词"，反之亦然 */
export function poemDifferentKeywords(poem: any): string {
  const isCi = poem.dynasty === 'songci';
  const kind = isCi ? '宋词' : '古诗';
  const noun = isCi ? '词' : '诗';
  const parts = [
    `${poem.title}赏析`,
    `${poem.title}配图`,
    `${poem.title}${noun}意`,
    `${poem.title}朗读`,
    `${kind}配图`,
    `${kind}详解`,
    `${kind}赏析`,
    '看图读诗',
    '诗词插画'
  ];
  if (poem.background) parts.push(`${poem.title}写作背景`, `${kind}写作背景`);
  return parts.join(', ');
}

function abs(url: string): string {
  return url.startsWith('http') ? url : `${SITE_URL}${url.startsWith('/') ? '' : '/'}${url}`;
}

export interface Crumb {
  name: string;
  url: string;
}

/** 通用面包屑 JSON-LD，全站页面共用 */
export function breadcrumbJsonLd(items: Crumb[]) {
  return {
    '@context': 'https://schema.org',
    '@type': 'BreadcrumbList',
    itemListElement: items.map((it, i) => ({
      '@type': 'ListItem',
      position: i + 1,
      name: it.name,
      item: abs(it.url)
    }))
  };
}

/** 首页结构化数据：WebSite + Organization + 站内搜索 */
export function siteJsonLd() {
  return [
    {
      '@context': 'https://schema.org',
      '@type': 'WebSite',
      '@id': `${SITE_URL}/#website`,
      url: `${SITE_URL}/`,
      name: SITE_NAME,
      inLanguage: 'zh-CN',
      description: '小诗虫：看图读诗。每首古诗词配一幅画，逐字拼音、四步时间线讲解与真人朗读，看着画面一句一句读懂。',
      publisher: { '@id': `${SITE_URL}/#organization` },
      potentialAction: {
        '@type': 'SearchAction',
        target: `${SITE_URL}/search/?q={search_term_string}`,
        'query-input': 'required name=search_term_string'
      }
    },
    {
      '@context': 'https://schema.org',
      '@type': 'Organization',
      '@id': `${SITE_URL}/#organization`,
      name: SITE_NAME,
      url: `${SITE_URL}/`,
      logo: `${SITE_URL}/favicon.svg`
    }
  ];
}

/** 通用集合页结构化数据（大类/时期/专题/年级/教材/索引页） */
export function collectionJsonLd(opts: {
  name: string;
  url: string;
  description: string;
  numberOfItems?: number;
  crumbs: Crumb[];
}) {
  return [
    breadcrumbJsonLd(opts.crumbs),
    {
      '@context': 'https://schema.org',
      '@type': 'CollectionPage',
      url: abs(opts.url),
      name: opts.name,
      description: opts.description,
      inLanguage: 'zh-CN',
      isPartOf: { '@type': 'WebSite', '@id': `${SITE_URL}/#website` },
      ...(opts.numberOfItems !== undefined ? { numberOfItems: opts.numberOfItems } : {})
    }
  ];
}

/** 作品页 JSON-LD：面包屑 + 文章（含真实更新时间、关键词、封面） */
export function poemJsonLd(
  poem: any,
  author: any,
  dynastyLabel: string,
  eraLabel: string,
  coverUrl?: string
) {
  const url = `${SITE_URL}${poemPath(poem)}`;
  const breadcrumb = breadcrumbJsonLd([
    { name: '首页', url: '/' },
    { name: dynastyLabel, url: `/${poem.dynasty}/` },
    { name: eraLabel, url: eraPath(poem.dynasty, poem.era) },
    { name: author.name, url: authorPath(author) },
    { name: poem.title, url: poemPath(poem) }
  ]);
  const modified = poem.updatedAt ? String(poem.updatedAt) : undefined;
  const audioSrc = audioSrcForPoem(poem);
  const sources: string[] = poem.sources ?? [];
  const article = {
    '@context': 'https://schema.org',
    '@type': 'Article',
    headline: `${poem.title} · ${author.name}`,
    description: `${poem.title}（${author.name}）：带拼音、注释、译文、配图朗读与写作背景，含逐句赏析，适合学生学习。`,
    inLanguage: 'zh-CN',
    url,
    mainEntityOfPage: { '@type': 'WebPage', '@id': url },
    ...(modified ? { datePublished: modified, dateModified: modified } : {}),
    ...(coverUrl ? { image: abs(coverUrl) } : {}),
    // 朗读音频：站点真实托管 MP3，机器可读的差异化信号
    ...(audioSrc
      ? {
          associatedMedia: {
            '@type': 'AudioObject',
            name: `${poem.title}朗读`,
            description: `${poem.title} · ${author.name} 真人朗读音频`,
            contentUrl: abs(audioSrc),
            encodingFormat: 'audio/mpeg',
            inLanguage: 'zh-CN'
          }
        }
      : {}),
    // 考据来源：正文/注释所依据的教材与典籍，提升可信度
    ...(sources.length
      ? { citation: sources.map((s) => ({ '@type': 'CreativeWork', name: s })) }
      : {}),
    author: {
      '@type': 'Person',
      name: author.name,
      url: `${SITE_URL}${authorPath(author)}`
    },
    publisher: {
      '@type': 'Organization',
      '@id': `${SITE_URL}/#organization`,
      name: SITE_NAME
    },
    keywords: poemKeywords(poem, author),
    about: (poem.tags ?? []).map((tag: string) => ({ '@type': 'Thing', name: tag })),
    isPartOf: { '@type': 'WebSite', '@id': `${SITE_URL}/#website` }
  };
  return [breadcrumb, article];
}

/** 作者页 JSON-LD：面包屑 + ProfilePage/Person */
export function authorJsonLd(author: any, dynastyLabel: string, eraLabel: string) {
  const url = `${SITE_URL}${authorPath(author)}`;
  const breadcrumb = breadcrumbJsonLd([
    { name: '首页', url: '/' },
    { name: dynastyLabel, url: `/${author.dynasty}/` },
    { name: eraLabel, url: eraPath(author.dynasty, author.era) },
    { name: author.name, url: authorPath(author) }
  ]);
  const alternateName = [...(author.alias ?? []), author.courtesyName].filter(Boolean);
  const profile = {
    '@context': 'https://schema.org',
    '@type': 'ProfilePage',
    url,
    name: `${author.name}简介 · ${dynastyLabel}${poemNoun(author.dynasty)}`,
    inLanguage: 'zh-CN',
    isPartOf: { '@type': 'WebSite', '@id': `${SITE_URL}/#website` },
    mainEntity: {
      '@type': 'Person',
      name: author.name,
      ...(alternateName.length ? { alternateName } : {}),
      description: author.summary,
      ...(author.birthYear ? { birthDate: String(author.birthYear) } : {}),
      ...(author.deathYear ? { deathDate: String(author.deathYear) } : {}),
      url
    }
  };
  return [breadcrumb, profile];
}

/** 专题页 JSON-LD */
export function topicJsonLd(topic: any, count: number) {
  return collectionJsonLd({
    name: `${topic.title}专题`,
    url: topicPath(topic),
    description: `${topic.title}专题：共 ${count} 首带拼音和讲解的古诗词。${topic.intro}`,
    numberOfItems: count,
    crumbs: [
      { name: '首页', url: '/' },
      { name: '诗词专题', url: '/topics/' },
      { name: topic.title, url: topicPath(topic) }
    ]
  });
}

/** 时期页结构化数据（含真实数量） */
export function eraJsonLd(
  dynastyId: string,
  eraId: string,
  dynastyLabel: string,
  eraLabel: string,
  authorCount: number,
  poemCount: number
) {
  const path = eraPath(dynastyId, eraId);
  const dynasty = getDynasty(dynastyId);
  return collectionJsonLd({
    name: `${dynastyLabel} · ${eraLabel}`,
    url: path,
    description: `${dynastyLabel}${eraLabel}诗人有哪些？共 ${authorCount} 位诗人、${poemCount} 首作品，带拼音、译文与分步讲解。${dynasty?.intro ?? ''}`,
    numberOfItems: poemCount,
    crumbs: [
      { name: '首页', url: '/' },
      { name: dynastyLabel, url: `/${dynastyId}/` },
      { name: eraLabel, url: path }
    ]
  });
}
