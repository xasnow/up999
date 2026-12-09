# -*- coding: utf-8 -*-
"""生成音频批次清单：CSV（全量）+ Markdown（分批次、按语速排序）。"""
import csv
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = json.load(open(os.path.join(ROOT, 'audio-samples/_batch/speed-audit.json'), encoding='utf-8'))
rows = d['rows']
fit = json.load(open(os.path.join(ROOT, 'audio-samples/_batch/speed-fit.json'), encoding='utf-8'))

META = {
    '2026-11-25 17': dict(no='①', date='2026-11-25 17:00', n=None,
                          script='gen-audio-volc.py（1.0/2.0 接口）',
                          voice='温柔淑女 ICL（female_wenrouwenya）单音色',
                          param='speed 0.7'),
    '2026-11-26 16': dict(no='②', date='2026-11-26 16:00', n=None,
                          script='gen-audio-volc3.py（3.0 接口）',
                          voice='知性女声 3.0（female_zhixingnv）单音色',
                          param='speed 0.8'),
    '2026-11-26 21': dict(no='③', date='2026-11-26 21:00', n=None,
                          script='gen-audio-volc3.py（3.0 接口）',
                          voice='知性女声 3.0（female_zhixingnv）单音色',
                          param='speed 0.8'),
    '2026-12-01 21': dict(no='④', date='2026-12-01 21:00', n=None,
                          script='gen-audio-long.py + batch-audio.py',
                          voice='男 一直偏男 3.0 / 女 英语教学 3.0（按篇目分工）',
                          param='男 0.85 / 女 1.0'),
    '2026-12-02 11': dict(no='⑤', date='2026-12-02 11:00', n=None,
                          script='单首重录',
                          voice='与④同口径',
                          param='男 0.85'),
}

ORDER = ['2026-11-25 17', '2026-11-26 16', '2026-11-26 21', '2026-12-01 21', '2026-12-02 11']

# ---------- CSV ----------
csv_path = os.path.join(ROOT, 'audio-samples', '_batch', 'batches.csv')
with open(csv_path, 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f)
    w.writerow(['批次', '生成时间', 'slug', '标题', '作者', '正文字数', '时长s', '字每秒', 'KB', '备注'])
    for hour in ORDER:
        g = [r for r in rows if r['hour'] == hour]
        g.sort(key=lambda x: -x['cps'])
        for r in g:
            note = ''
            if r['slug'] == 'yuexiaduzhuo':
                note = '疑似截断，需重录'
            elif hour == '2026-11-25 17':
                note = '节奏偏快'
            w.writerow([META[hour]['no'], r['mtime'], r['slug'], r['title'], r['author'],
                        r['chars'], r['sec'], r['cps'], r['kb'], note])

# ---------- Markdown ----------
lines = []
lines.append('# 朗读音频批次清单')
lines.append('')
lines.append('生成时间：2026-12-08 · 依据 `public/assets/audio/poems/*.mp3` 的文件时间与 `src/data/poems/*.json` 正文字数反算，')
lines.append('速率用「时长 ÷ 字数」按批次做线性回归，分离出固定开场开销，得到真实朗读速率（字/秒）。')
lines.append('')
lines.append('## 一、批次总览')
lines.append('')
lines.append('| 批次 | 生成时间 | 首数 | 生成脚本 | 音色 | 语速参数 | 实测速率 | 结论 |')
lines.append('|---|---|---|---|---|---|---|---|')
CONC = {
    '2026-11-25 17': '**明显偏快，建议重录**',
    '2026-11-26 16': '正常',
    '2026-11-26 21': '略快（+10%），可保留',
    '2026-12-01 21': '正常（定稿口径）',
    '2026-12-02 11': '正常',
}
for hour in ORDER:
    g = [r for r in rows if r['hour'] == hour]
    m = META[hour]
    rate = fit.get(hour, {}).get('rate')
    lines.append(f"| {m['no']} | {m['date']} | {len(g)} | {m['script']} | {m['voice']} | {m['param']} | "
                 f"{rate if rate else round(sum(x['cps'] for x in g)/len(g), 2)} | {CONC[hour]} |")
lines.append('')
lines.append('合计 467 首。其中批次①的 149 首是「部编版短篇」第一批，速率 3.63 字/秒，比定稿口径高约 40%。')
lines.append('')
lines.append('## 二、口径对照')
lines.append('')
lines.append('| 口径 | 速率 | 说明 |')
lines.append('|---|---|---|')
lines.append('| 批次① 温柔淑女 0.7 | 3.63 字/秒 | 1.0/2.0 旧接口，speed 刻度与 3.0 不同，0.7 仍偏快 |')
lines.append('| 批次②③ 知性女声 0.8 | 2.54 / 2.79 字/秒 | 3.0 接口 |')
lines.append('| 批次④ 男 0.85 / 女 1.0 | 2.54 字/秒 | 定稿口径，文档验收区间 2.2–2.6 |')
lines.append('')
lines.append('## 三、各批次清单（按速率从快到慢）')
lines.append('')
for hour in ORDER:
    g = [r for r in rows if r['hour'] == hour]
    g.sort(key=lambda x: -x['cps'])
    m = META[hour]
    lines.append(f"### 批次{m['no']} · {m['date']} · {len(g)} 首 · 实测 {fit.get(hour, {}).get('rate', '-')} 字/秒")
    lines.append('')
    lines.append('| # | slug | 标题 | 字数 | 时长 | 字/秒 | 备注 |')
    lines.append('|---|---|---|---|---|---|---|')
    for i, r in enumerate(g, 1):
        note = ''
        if r['slug'] == 'yuexiaduzhuo':
            note = '**疑似截断**'
        elif hour == '2026-11-25 17' and r['cps'] >= 2.8:
            note = '最快档'
        lines.append(f"| {i} | `{r['slug']}` | {r['title']} | {r['chars']} | {r['sec']}s | {r['cps']} | {note} |")
    lines.append('')

md_path = os.path.join(ROOT, 'docs', 'audio-batch-manifest.md')
open(md_path, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')

print('CSV :', csv_path)
print('MD  :', md_path)
for hour in ORDER:
    g = [r for r in rows if r['hour'] == hour]
    print(hour, len(g), 'rate', fit.get(hour, {}).get('rate'))