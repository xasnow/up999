import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';

// 站点部署在自定义域名根路径，无子路径 base
export default defineConfig({
  site: 'https://up999.cn',
  base: '/',
  integrations: [sitemap({
    // 全局默认；作品页等有真实更新时间的页面可在各自 getStaticPaths 中覆写 lastmod
    changefreq: 'weekly',
    priority: 0.7,
    serialize(item) {
      const path = new URL(item.url).pathname;
      return {
        ...item,
        // 不注入构建时间，避免伪造新鲜度
        changefreq: path === '/' ? 'daily' : item.changefreq,
        priority: path === '/' ? 1
          : path.split('/').filter(Boolean).length >= 4 ? 0.9
          : item.priority,
      };
    },
  })]
});
