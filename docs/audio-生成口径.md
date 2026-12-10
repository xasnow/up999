# 全站朗读音频生成口径（定稿）

最后更新：2026-12-10

> ⛔ **付费 TTS 已停用（2026-12-10）**：火山引擎豆包语音合成按字数计费，本轮迭代因反复全量重跑与试听实验消耗约 20 元。`scripts/volc-config.local.json`（API Key）已彻底删除，`gen-audio-long.py`、`gen-audio-volc.py`、`gen-audio-volc3.py`、`test-ssml-*.py` 缺密钥会直接报错。**不要再申请/配置该密钥，不要再跑这些脚本。** 现有 467 个 mp3 保持原样，不再重录。

> **当前状态**：批次① 149 首 + 标题读音修正 77 首 + 补录 20 篇 + 批次④⑤ 合并重录 37 首已按本口径上线；剩余 276 首（②24 + ③252）仍是旧音色，**按要求暂停**，恢复时以 `docs/audio-voice-todo-list.csv` 为清单。批次沿革见 `docs/audio-batch-manifest.md`。

## 一、音色与语速（单音色，已定稿）

| 音色 | 语速 | 实测节奏 |
|---|---|---|
| `multi_female_yingyujiaoxue_v3_uranus_bigtts`（英语教学女声 3.0） | **1.0** | 2.26 字/秒（批次①重录实测） |

全站**统一一个音色**（2026-12-09 决定），不再按篇目分男女声。原男声轨 `multi_male_yizhipiannan_v3_uranus_bigtts`（0.85）已废弃。
模型统一 `doubao-seed-tts-3.0`（火山 voice.cn-beijing /api/v3 流式接口）。
标题、作者另用 0.75 语速单独合成。

### 音色统一后的脚本口径

- `gen-audio-long.py`：`VOICE_PROFILES` 只剩 `female`；`--voice male` 保留为兼容别名，实际仍出女声（会打一行提示）
- `batch-audio.py`、`_rerun_title_fix.py`：删掉 `FEMALE` 篇目集合，一律 `female`
- `gen-audio-volc3.py`：`DEFAULT_SPEAKER` 改为英语教学女声、`DEFAULT_SPEED=1.0`
- `gen-audio-volc.py` 属旧 1.0 接口，仅留作参考，不参与出片

### 试过但未采用

| 音色 | 实测 | 弃用原因 |
|---|---|---|
| 知性女声 3.0 | 1.0 → 3.67 字/秒 | 咬字过利落，比存量语料快 60% |
| 温柔淑女 3.0 | 0.9 → 2.08 字/秒 | 语速过慢，6 分 43 秒读完《长恨歌》 |
| 悠悠君子 3.0（男声） | 0.8 → 2.30 字/秒 | 音色偏亮，长篇叙事显年轻 |

## 二、文本与节奏

- 朗读顺序：`标题。` → `作者。` → 正文逐行
- 标题、作者、正文各自独立合成，段间显式补静音：标题后 0.4 秒、作者后 1.2 秒（叠加 TTS 自带句尾静音后实测约 0.9 秒 / 1.75 秒）
- 正文每 12 行一段，段间固定 0.5 秒
- 句读靠标点，不念标点名称、不念括号；`——`→`，`，`……`→`。`
- 长篇必经分段合成，禁止一次送全文

## 三、音量与格式

- 每段 `loudnorm I=-16:TP=-1.5:LRA=11` 归一后再拼接，整轨实测 mean≈-17.3dB、max≈-2.1dB
- 输出 24kHz / 单声道 / 64kbps MP3，文件名 `{slug}.mp3`，落盘 `public/assets/audio/poems/`

## 四、发音校正（2026-12-10 起改用 SSML，换同音字方案已废弃）

以 `lines[].pinyin` 为权威口径，**直接把拼音写进 SSML 的 `<phoneme>` 标签**：

```xml
<speak>晚见雁<phoneme alphabet="py" ph="hang2">行</phoneme>频。</speak>
```

- 请求体加 `text_type="ssml"`；只单向流式 HTTP 接口支持，双向流式不支持
- 标签内必须是纯汉字、不能带标点（标点写在标签外），拼音个数与汉字数对齐，声调用数字 1–4（5 轻声）
- 生成逻辑见 `scripts/ssml_pinyin.py`：只标注「默认读音 ≠ JSON 拼音」的字，文本尽量保持原样
- 脚本开关：`gen-audio-long.py` 默认走 SSML，`--no-ssml` 退回旧的换字方案（仅对比用）
- **换行是硬停顿**：SSML 里用 `\n` 连诗句会让时长翻倍（同一首四句诗：换行 21.7s / 空格 11.7s / 纯文本 10.7s）。多句合段改用 `<break time="500ms"/>` 控制句间停顿

### 已废弃：换同音字方案（`pron_fix.py`）

原做法是「默认读音不一致就换一个同音常用字」，实际会从扩展池里抽到生僻字（行→绗、朝→钊、少→劭、曲→龋…），TTS 不认识就按形近字猜，`绗` 被读成 héng。全站曾累计 151 处这类替换，2026-12-10 全量审计后废弃，`pron_fix.py` 仅留作离线审计（输出 `docs/audio-pron-audit.csv`），不再参与生成。详见 `docs/audio-多音字读音审计.md`。

## 五、成本控制（2026-12-10 起）

按次调用是**按合成字数计费**的，所以优化方向只有一个：**别重复合成没变的文字**。

1. **分段内容哈希缓存**：分段文件命名 `p{段号}-{sha1(文本+语速+音色+模型)前10位}.mp3`。改一行诗，只有含这一行的那段失效重跑，其余直接复用。实测同一篇连跑两次，第二次「新合成 0，复用缓存 3」
2. **预检模式 `--probe`**：只把「带拼音标注的行」单独合成小样（`probe/lineNN.mp3`），先试听确认读音，再决定要不要动整篇。一篇 8 句的诗只花 1–2 句的钱
3. **定点重录**：`docs/audio-pron-audit.csv` 先出清单，只处理命中的篇目，不做全站扫描式重录
4. **`redo-audio-ssml.py` 默认不再 `--force`**：保留 `_parts` 缓存，只有 `--force` 才清空重跑
5. 数据侧优先修：拼音错、断句错这类问题改 JSON 是免费的，改完再合成，避免「录完发现字错」

省钱顺序：**改 JSON → `--probe` 出小样 → 整篇合成 → 首字修复 → 上线**

## 六、验收口径

- 字数/秒：**2.2–2.6**（按存量语料实测，非 4–5）
- 长度异常（偏离基准 30% 以上）视为吞字或漏段，需重生成
- 音量峰值：整轨 mean 波动不超过 ±1dB
- 放置于 `audio-samples/` 试听确认后再移入 `public/assets/audio/poems/`（该目录前端直读，不放试听稿）

## 七、批次①重录口径（2026-12-08 决定）

- 音色：**第四批女声**，即女声轨 `multi_female_yingyujiaoxue_v3_uranus_bigtts` + 语速 1.0，弃用批次①原来的温柔淑女 ICL（3.63 字/秒，快约 40%）
- 朗读节奏、静音、响度、格式全部沿用本文第二、三节（标题/作者 0.75、0.4s / 1.2s 静音、段间 0.5s、loudnorm I=-16）
- 发音一律以 `src/data/poems/{slug}.json` 的 `lines[].pinyin` 为准，由 `pron_fix.py` 自动校正，替换明细写 `pron-fix.log`
- 命令：`python scripts/gen-audio-long.py --ids <slug> --voice female --out audio-samples\_redo-batch1 --force`
- 样音先落 `audio-samples/_redo-batch1/`，试听确认后再替换 `public/assets/audio/poems/{slug}.mp3`

## 八、首字起音修复（2026-12-09 定稿）

问题不是首字音量小，而是起音慢：A 版前 150ms 能量从 -65dB 爬到 -13dB，豆包内置生成版 50ms 内即到位，听感上是「从远处飘来」。

处理（`scripts/audio-head-fix.py`，文件级后处理，无需重录）：

- `silenceremove` 裁掉前导静音，只留 20ms（起始点从约 118ms 提前到约 21ms）
- 首 **250ms** 施加 **+2.2dB**（线性 0.28）指数衰减增益，补偿起音斜率
- `alimiter=limit=0.85` 封顶，防削波
- 实测首 50ms 从 -65dB 提到 -26dB，100ms 内到 -12dB，接近生成式模型的硬度

定稿参数：`--boost 0.28 --ms 250 --keep-silence 0.02`。强档 +3.5dB 偏顶，弃用。

## 九、标题与作者读音（2026-12-09 补全）

- 标题、作者名**同样以 json 拼音为权威口径**：标题用 `titlePinyin`，作者用 `authors/{id}.json` 的 `namePinyin`，由 `fix_line` 逐字校正；`pron-fix.log` 里以 `T`（标题）/`A`（作者）/`L`（正文）区分来源
- 标题里的间隔号「·」直接吞掉：`卜算子·咏梅` → `卜算子咏梅`，不发音、不加停顿（2026-12-09 之前生成的 87 首未追溯重录）
- 括号内文字照念：`（节选）`「其一」正常读出，括号符号本身不发音；括号标题的 `titlePinyin` 若字数不全，`fix_line` 结构校验不过就整条跳过，不会误改
- `titlePinyin` 数据本身有误的篇目先跳过、不据其校正，名单在 `gen-audio-long.py` 的 `SKIP_TITLE_FIX`。目前为空：`yunyangguanyuhanhensubie`（《云阳馆与韩绅宿别》，原标 xiù，已改为 sù）已在 2026-12-09 修正 json
- 审计脚本 `scripts/title-audit.py`：全量比对标题/作者拼音与默认读音，输出 `audio-samples/_batch/title-audit.json`；新增篇目入库前先跑一遍

### 2026-12-09 修正结果

- 标题读音异常 61 首、作者读音异常 8 位（陈子昂、李峤、刘长卿、丘为、翁卷、汉乐府、曾几、查慎行），去重后 **77 首**已重录替换（女声 21 / 男声 56，当时仍分男女轨），无缺失、无重复
- 典型修正：泊 bó（泊船瓜洲）、柴 zhài（鹿柴）、姥 mǔ（梦游天姥）、相 xiàng（蜀相）、将 qiāng（将进酒）、塞 sài（出塞）、燕 yān（燕歌行）、华 huà（行经华阴）、降 xiáng（夜上受降城）
- `gen-audio-long.py` 同批修掉分段缓存 bug：`_parts` 原先全局共享，一次传多首会复用第一首的音频，现按 `_parts/{slug}/` 分目录

## 十、批量补齐（脚本与结果）

- 单首：`python scripts/gen-audio-long.py --ids <slug> --voice female`
  - `--voice` 目前只有 `female`（英语教学女声/1.0）；`male` 为兼容别名，实际同样出女声
  - 缺省复用同目录 `_parts`，改音色或语速必须加 `--force` 或换 `--out`
- 批量：`python scripts/batch-audio.py`（`--dry` 只看清单，`--only` 指定 slug，`--force` 重跑）
  - 不再分男女声，全部走 `female`；新增篇目无需再登记音色
  - 流程：合成到 `audio-samples/_batch/{slug}/` → 校验时长与音量 → 复制到 `public/assets/audio/poems/{slug}.mp3` → 写 `audio-samples/_batch/report.csv`
- 2026-12-01 补齐结果：39 首全部成功（0 失败），男 34 / 女 5，合计 51.4 分钟、23.6MB；节奏 2.30 字/秒（2.01–2.68），mean -18.1~-17.2 dB，峰值 -2.4~-1.7 dB。全站 467/467 首音频齐备。


