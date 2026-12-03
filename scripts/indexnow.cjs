/**
 * IndexNow 推送脚本：把站内变更 URL 推送给 Bing/Google 等支持 IndexNow 的引擎，加速收录。
 *
 * 用法：
 *   INDEXNOW_KEY=<key> node scripts/indexnow.cjs all     # 提交 sitemap 中全部 URL（push 时用）
 *   INDEXNOW_KEY=<key> node scripts/indexnow.cjs daily   # 只提交首页（每日定时，今日一诗变化）
 *
 * 前置：站点根目录需托管 key 文件 https://up999.cn/<key>.txt（内容=key）。
 * 失败不会中断构建：本脚本始终以 0 退出，错误仅打印到日志。
 */
const fs = require('fs');
const path = require('path');
const https = require('https');

const SITE = 'https://up999.cn';
// IndexNow 的 key 按协议本身即是公开的（必须托管在站点根目录供校验），
// 这里内置已部署的 key 以便开箱即用；如需轮换可用环境变量覆盖。
const DEFAULT_KEY = '880b58cf12614411b141c0d86f96d62c';
const KEY = process.env.INDEXNOW_KEY || DEFAULT_KEY;
const MODE = process.argv[2] === 'daily' ? 'daily' : 'all';
const SITEMAP = path.join(__dirname, '..', 'dist', 'sitemap-0.xml');
const ENDPOINTS = [
  'https://api.indexnow.org/indexnow',
  'https://www.bing.com/indexnow',
];

function post(url, payload) {
  return new Promise((resolve) => {
    const body = JSON.stringify(payload);
    const req = https.request(
      url,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json; charset=utf-8', 'Content-Length': Buffer.byteLength(body) },
        timeout: 15000,
      },
      (res) => {
        let data = '';
        res.on('data', (c) => (data += c));
        res.on('end', () => resolve({ status: res.statusCode, body: data.slice(0, 200) }));
      }
    );
    req.on('error', (e) => resolve({ status: 0, body: e.message }));
    req.on('timeout', () => { req.destroy(); resolve({ status: 0, body: 'timeout' }); });
    req.write(body);
    req.end();
  });
}

function collectUrls() {
  const all = [];
  if (fs.existsSync(SITEMAP)) {
    const xml = fs.readFileSync(SITEMAP, 'utf8');
    const re = /<loc>([^<]+)<\/loc>/g;
    let m;
    while ((m = re.exec(xml))) all.push(m[1]);
  }
  return all;
}

async function main() {
  if (!KEY) {
    console.log('[indexnow] INDEXNOW_KEY 未设置，跳过推送。');
    return;
  }
  let urls = collectUrls();
  if (MODE === 'daily') {
    urls = urls.filter((u) => u === SITE + '/' || u === SITE + '/sitemap-index.xml');
    if (!urls.length) urls = [SITE + '/'];
  }
  // IndexNow 单次最多 10000 条
  urls = urls.slice(0, 10000);
  console.log(`[indexnow] mode=${MODE} 提交 ${urls.length} 条 URL`);

  const payload = {
    host: new URL(SITE).host,
    key: KEY,
    keyLocation: `${SITE}/${KEY}.txt`,
    urlList: urls,
  };
  for (const ep of ENDPOINTS) {
    const r = await post(ep, payload);
    console.log(`[indexnow] ${ep} -> ${r.status} ${r.body}`);
  }
}

main().catch((e) => {
  console.error('[indexnow] 未预期错误：', e.message);
  // 不中断构建
});
