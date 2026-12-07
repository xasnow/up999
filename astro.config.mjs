import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));

// 构建期读取作品数据，生成 "/dynasty/era/authorId/slug/" -> 封面 的映射，
// 用于 sitemap 的 <image:image> 注入（图片可被 Google 图片收录）。
function buildPoemCoverMap() {
  const map = new Map();
  // 作者 id → 姓名（诗名+作者一起进图片 title/caption，利于图片搜索）
  const authorNames = new Map();
  const authorDir = path.join(__dirname, 'src', 'data', 'authors');
  if (fs.existsSync(authorDir)) {
    for (const file of fs.readdirSync(authorDir).filter((f) => f.endsWith('.json'))) {
      try {
        const a = JSON.parse(fs.readFileSync(path.join(authorDir, file), 'utf8'));
        if (a.id && a.name) authorNames.set(a.id, a.name);
      } catch { /* 单个文件损坏不影响构建 */ }
    }
  }
  const dir = path.join(__dirname, 'src', 'data', 'poems');
  if (!fs.existsSync(dir)) return map;
  for (const file of fs.readdirSync(dir).filter((f) => f.endsWith('.json'))) {
    try {
      const p = JSON.parse(fs.readFileSync(path.join(dir, file), 'utf8'));
      const cover = p.images && p.images.cover;
      if (!p.dynasty || !p.era || !p.authorId || !p.slug || !cover || !cover.src) continue;
      const urlPath = `/${p.dynasty}/${p.era}/${p.authorId}/${p.slug}/`;
      const dynastyCn = p.dynasty === 'tangshi' ? '唐诗' : p.dynasty === 'songci' ? '宋词' : '古诗';
      // 图片搜索长尾：title/caption 带诗名+作者+意象，替代千篇一律的场景插画
      const imagery = String((p.famousLines && p.famousLines[0]) || '')
        .split(/[，。？！；,?!;]/)[0]
        .replace(/\s+/g, '')
        .slice(0, 12);
      map.set(urlPath, {
        url: new URL(cover.src, 'https://up999.cn').href,
        title: `${p.title}配图 · ${dynastyCn}赏析 · up999.cn`,
        caption: `${p.title}（${authorNames.get(p.authorId) || p.authorId}）${imagery ? '：' + imagery + '。' : ''}带拼音、译文、配图朗读与写作背景，看图读诗。`,
      });
    } catch {
      // 单个数据文件损坏不影响整站构建
    }
  }
  return map;
}
const poemCovers = buildPoemCoverMap();

// 站点部署在自定义域名根路径，无子路径 base
export default defineConfig({
  site: 'https://up999.cn',
  base: '/',
  integrations: [sitemap({
    // 全局默认；作品页等有真实更新时间的页面可在各自 getStaticPaths 中覆写 lastmod
    changefreq: 'weekly',
    priority: 0.7,
    // 声明 image 命名空间，使 <image:image> 输出
    namespaces: { image: true },
    serialize(item) {
      const path = new URL(item.url).pathname;
      const img = poemCovers.get(path);
      return {
        ...item,
        // 不注入构建时间，避免伪造新鲜度
        changefreq: path === '/' ? 'daily' : item.changefreq,
        priority: path === '/' ? 1
          : path.split('/').filter(Boolean).length >= 4 ? 0.9
          : item.priority,
        // 作品页注入封面图，利于 Google 图片收录
        ...(img ? { img: [img] } : {}),
      };
    },
  })]
});
