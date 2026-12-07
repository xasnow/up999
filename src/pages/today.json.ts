import type { APIRoute } from 'astro';
import { poems, getAuthor, getCover, gradeLabel, poemPath, coverAlt } from '../lib/content';

/**
 * 今日一诗运行时轮换数据。
 * 输出全部作品按固定顺序的展示信息，浏览器用 Math.floor(Date.now()/86400000) % n 选取，
 * 从而不依赖 GitHub Actions 定时构建——即使几个月不重新部署，首页也能每天自动换诗。
 * 只含展示字段（标题/链接/作者/学段/名句/封面），体积约 60KB，不含正文。
 */
export const GET: APIRoute = () => {
  const list = poems.map((p) => {
    const author = getAuthor(p.authorId);
    const cover = getCover(p);
    return {
      t: p.title,
      u: poemPath(p),
      a: author?.name ?? p.authorId,
      y: author?.yearsLabel ?? '',
      g: gradeLabel(p.gradeBand),
      q: p.famousLines?.[0] ?? '',
      c: cover?.src ?? '',
      ca: coverAlt(p, author),
      cw: cover?.width ?? 960,
      ch: cover?.height ?? 720
    };
  });

  return new Response(JSON.stringify({ n: list.length, poems: list }), {
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      // 数据随构建更新；短缓存避免读到过期列表，又不会每次访问都回源
      'Cache-Control': 'public, max-age=3600'
    }
  });
};
