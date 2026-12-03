/**
 * 批量把 public/assets/img/poems 下的 JPG 封面生成 WebP（等比缩到宽 960，q70）。
 * 逐张比较：WebP 更小则用 WebP，否则保留 JPG。同步更新 src/data/poems/*.json
 * 中 images.cover 的 src / width / height，避免 CLS。可重复运行（幂等）。
 * 原 JPG 始终保留。
 */
const fs = require('fs');
const path = require('path');
const sharp = require('sharp');

const IMG_DIR = path.join(__dirname, '..', 'public', 'assets', 'img', 'poems');
const DATA_DIR = path.join(__dirname, '..', 'src', 'data', 'poems');
const TARGET_WIDTH = 960;
const QUALITY = 70;

async function main() {
  const jpgs = fs.readdirSync(IMG_DIR).filter((f) => /\.jpg$/i.test(f));
  const useWebp = new Map(); // basename -> boolean

  // 1) 生成 webp 并逐张决定格式
  for (const file of jpgs) {
    const base = file.replace(/\.jpg$/i, '');
    const src = path.join(IMG_DIR, file);
    const webp = path.join(IMG_DIR, base + '.webp');
    const jpgSize = fs.statSync(src).size;
    const buf = await sharp(src)
      .resize({ width: TARGET_WIDTH })
      .webp({ quality: QUALITY, effort: 4 })
      .toBuffer();
    fs.writeFileSync(webp, buf);
    const chooseWebp = buf.length < jpgSize;
    useWebp.set(base + '.jpg', chooseWebp);
    if (!chooseWebp) {
      // webp 反而更大，删掉，保留 jpg
      if (fs.existsSync(webp)) fs.unlinkSync(webp);
    }
  }

  // 2) 更新 JSON（把上一次可能写入的 .webp 一并归一化到最终决定）
  let updated = 0;
  let finalWebp = 0;
  for (const file of fs.readdirSync(DATA_DIR).filter((f) => f.endsWith('.json'))) {
    const p = path.join(DATA_DIR, file);
    const data = JSON.parse(fs.readFileSync(p, 'utf8'));
    const cover = data.images && data.images.cover;
    if (!cover || typeof cover.src !== 'string') continue;
    const m = cover.src.match(/^(.*?\/)([^/]+)\.(?:jpg|webp)$/i);
    if (!m) continue;
    const dirPrefix = m[1];
    const base = m[2];
    const choose = useWebp.get(base + '.jpg');
    if (choose === undefined) continue; // 没有对应 jpg，跳过
    const ext = choose ? 'webp' : 'jpg';
    const newSrc = `${dirPrefix}${base}.${ext}`;
    const newW = choose ? TARGET_WIDTH : cover.width;
    const newH = choose ? Math.round((cover.height * TARGET_WIDTH) / cover.width) : cover.height;
    if (cover.src !== newSrc || cover.width !== newW || cover.height !== newH) {
      cover.src = newSrc;
      cover.width = newW;
      cover.height = newH;
      fs.writeFileSync(p, JSON.stringify(data, null, 2) + '\n', 'utf8');
      updated++;
    }
    if (choose) finalWebp++;
  }

  let jpgMB = 0;
  let webpMB = 0;
  for (const [name, choose] of useWebp) {
    const jpg = path.join(IMG_DIR, name);
    jpgMB += fs.statSync(jpg).size;
    if (choose) webpMB += fs.statSync(path.join(IMG_DIR, name.replace(/\.jpg$/, '.webp'))).size;
    else webpMB += fs.statSync(jpg).size;
  }

  console.log(`JPG files: ${jpgs.length}`);
  console.log(`Chosen WebP: ${finalWebp}, kept JPG: ${jpgs.length - finalWebp}`);
  console.log(`JSON files updated: ${updated}`);
  console.log(`Total size: ${(jpgMB / 1048576).toFixed(1)} MB -> ${(webpMB / 1048576).toFixed(1)} MB`);
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
