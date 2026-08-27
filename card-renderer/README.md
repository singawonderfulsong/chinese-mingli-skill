# 卡片渲染器 · 中式水墨（card-renderer）

> 本文件夹独立于 `references/`，专管**卡片的视觉呈现与 HTML 渲染**。
> 数据（命理结论）来自各分析模块与 `references/cross-validation.md`（双盘印证为按需）；金句来自 `references/quotes-library.md`；本处只负责"怎么好看地呈现"。
> **交付形态只能是 HTML**，且为**单面水墨立轴卡**（无翻面、无展开层）。
>
> **日常生成新卡：`cp skeleton.html <输出路径>`，再用 Edit 替换占位符内容槽即可**——`skeleton.html` 已含完整 CSS + 页面外壳 + 占位符，零输出、瞬间落地，**不要重打 CSS/外壳**。本 README 是完整渲染规格，仅在**改配色骨架 / 调组件 / 排查渲染问题**时才需通读。

## 文件
- `skeleton.html` — **日常生成卡片的模板**：完整 CSS + 页面外壳 + 内容占位符（`{{TITLE}}`/`{{PROFILE_WHO}}`/`{{LEAD}}`/`{{SECTIONS}}`/`{{QUOTE}}` 等）。`cp` 它再 Edit 填槽即可，不必读本 README。
- `README.md`（本文件）— 自包含的**渲染规格**：完整 CSS、页面外壳结构、三段式组件积木、组装指南、变量清单。仅在改骨架/配色/排查渲染时读。
- `assets/basemaps/` — 水墨底图素材库 + `manifest.json`（选图元数据：wuxing/mood/motifs/titleBox/sealAnchor）。
- `assets/elements/` — 钤印等点缀素材 + `manifest.json`。

## 设计规格（水墨高级极简 · 单面立轴）

**风格定位**：宣纸水墨 · 高级克制 · 大留白 · 立轴报告感。让用户觉得"专业、可信、值得分享"。

**配色（唯一真源，见下方 CSS `:root`）**
- 宣纸底 `#e9e0cb→#ded3ba` 渐变 + `feTurbulence` 纤维噪点（纯 CSS，`mix-blend-mode:multiply`）
- 标题暖炭墨 `#2C2823`，正文墨 `#4A463F`，淡字 `#948a72`
- 分区红 `#9E2B2B`（h2 分区标题）+ 关键词朱砂 `#B83232`（重点词/日柱）
- 暗金 `#b9964d`（装裱双细线边框 `.frame` + 四角回纹 `.huiwen`）
- 五行色：木 `#4f7a4d` / 火 `#b8443a` / 土 `#a98a4a` / 金 `#9a9078` / 水 `#4a6b8a`

**字体**：衬线宋体族（清刻本悦宋/思源宋体/仿宋，逐级回退系统同类，未装不崩）。字距放宽营造碑帖感。

**象征元素**
- 底图 hero（顶）+ foot（底）：从 `assets/basemaps/` 按五行/气质匹配一张，两处同图。**两处 `img` 必带 `onerror` 兜底**：加载失败即隐藏该图并给容器加 `.noimg`，收窄为纯宣纸底（绝不露裂图占位），标题自动上移，版式不塌。
- 装裱：双细线边框 `.frame` + 四角回纹 `.huiwen`
- 钤印：`assets/elements/seal-fushou.png`（透明底 PNG，盖在右上角引首位，`top:26px;right:26px` + `rotate(-4deg)`）

**手机端适配**：`max-width:392px`，`viewport` 锁定缩放，触摸区 ≥44px。

## 卡片信息架构（单面立轴 · 三段式，顺序固定）

**HERO**：底图 + `.overline`（"综 · 命理综合分析"）+ `.title`（大格局名）+ `.subtitle`（一句副标题）

**命主档案**（`.profile`，紧接 HERO 之后、① 之前，`.body` 顶部）：
- `.who` 命主生辰（姓名/性别/阳历或阴历生辰/出生地，正常显示不脱敏）
- `.tags` 命盘核心标签行（日主 / 用神 / 月令 或对应模块要素），与下文 ① 综合分析里的日主、用神呼应，让用户一眼确认"这是按我的生辰所排，不是通用模板"

**① 综合分析**（`h2 综合分析`，放最前，先给定论）：
- `.lead` 先给 **1-2 句综合分析结果**，让用户一览全局（性格主轴 + 人生主题的核心结论）

**② 专业分析**（展开的详细推导，**按本次命中的意图模块的分析框架**输出，模块决定小节构成）：
- 按 `SKILL.md` 第三部分对应模块（A 八字 / C 紫微 / F 合婚 / …）的框架逐节展开
- 每节用一个 `h2` 分区 + 该节适配的组件（散文 `p` / 键值 `.kv` / 时间轴 `.ms` / 表格 `table`）
- **（按需，仅双盘报告）** 六维交叉对账 `table` + 冲突清单 `table`（`.mk-same`/`.mk-diff`/`.mk-near` 标记）

**③ 观心金句**（`.back-quote`，放最后）：
- `.line` 命理洞察句（共鸣写作法）
- `.quote` 有出处引用（`.who` 标作者/典籍）
- `.foot-line` 统一收尾

**FOOT**：底图收尾 + 装裱边框 + 四角回纹 + 钤印

> **段序铁律**：命主档案（`.profile`）→ ① 综合分析（1-2 句定论）→ ② 专业分析（按意图模块框架）→ ③ 观心金句，顺序固定不可调换。② 内部的小节由「本次命中的模块」决定，不是写死的八字四柱结构。
> **免责声明只在最末尾出现一次**（③ 观心金句的 `.foot-line`），① 与各专业小节不再重复免责句，避免通篇说教。
> **无英文标题**：这是中式命理，所有 `h2` 分区标题只用中文，不加英文副标（`VERDICT`/`SETUP` 等一律不要）。

---

## 一、完整 CSS 骨架（配色唯一真源，整段照抄进 `<style>`）

```css
:root{
  --paper:#e9e0cb; --paper-hi:#f2ead6; --paper-lo:#ded3ba;
  --ink:#2b2620; --ink-2:#4c453a; --ink-3:#6f6552; --ink-4:#948a72;
  --gold:#a9843c; --gold-hi:#cfa95c; --gold-line:#b9964d;
  --cinnabar:#9a3324; --seal:#a5382c;
  --font-title:"FZQingKeBenYueSongS-B-GB","方正清刻本悦宋简体","Songti SC","STSongti","Noto Serif SC",serif;
  --font-section:"Source Han Serif SC Light","Source Han Serif SC","思源宋体","Noto Serif SC","Songti SC",serif;
  --font-body:"FZFangSong-Z02S","方正仿宋简体","FangSong","STFangsong","仿宋",serif;
  --font-en:"Source Han Sans SC Light","思源黑体","Noto Sans SC","PingFang SC","Helvetica Neue",sans-serif;
  --c-title:#2C2823; --c-text:#4A463F; --c-section-red:#9E2B2B; --c-keyword:#B83232;
}
*{margin:0;padding:0;box-sizing:border-box;-webkit-tap-highlight-color:transparent;}
body{min-height:100vh;padding:30px 14px 60px;
  background:radial-gradient(130% 90% at 50% 0%,#d5cbb2 0%,#c4b99d 60%,#b4a889 100%);
  font-family:var(--font-body);-webkit-font-smoothing:antialiased;
  text-rendering:optimizeLegibility;color:var(--c-text);
  display:flex;justify-content:center;align-items:flex-start;}
.defs{position:absolute;width:0;height:0;overflow:hidden;}
.scene{width:392px;max-width:100%;}
.card{position:relative;width:100%;border-radius:5px;overflow:hidden;background:var(--paper);
  box-shadow:0 1px 2px rgba(60,48,28,.14),0 24px 60px -26px rgba(60,48,28,.5),0 50px 100px -50px rgba(40,30,15,.55);}
.grain{position:absolute;inset:0;filter:url(#paperGrain);opacity:.045;mix-blend-mode:multiply;pointer-events:none;z-index:1;}
.hero{position:relative;height:360px;overflow:hidden;background:linear-gradient(160deg,#efe7d2 0%,var(--paper) 55%,var(--paper-lo) 100%);}
.hero img{position:absolute;top:0;left:0;width:100%;height:100%;object-fit:cover;object-position:center 32%;}
.hero .fade{position:absolute;left:0;right:0;bottom:-1px;height:150px;background:linear-gradient(180deg,transparent,var(--paper) 92%);}
/* 标题贴底锚定：紧靠 hero 与正文交界，无论底图内容多少都不留死白带；标题默认不换行，长题才手动断 */
.hero .title-wrap{position:absolute;z-index:2;left:38px;right:34px;bottom:22px;}
/* 图片加载失败兜底：img 隐藏后 hero/foot 收窄为纯宣纸，不露裂图占位 */
.hero.noimg{height:200px;} .hero.noimg .fade{display:none;}
.body{position:relative;z-index:2;padding:2px 40px 34px;}
.foot{position:relative;height:230px;overflow:hidden;background:linear-gradient(0deg,#efe7d2 0%,var(--paper) 60%);}
.foot img{position:absolute;bottom:0;left:0;width:100%;height:100%;object-fit:cover;object-position:center 68%;}
.foot .fade{position:absolute;left:0;right:0;top:-1px;height:200px;z-index:1;
  background:linear-gradient(0deg,transparent 0%,rgba(233,224,203,.55) 55%,var(--paper) 90%);}
.foot.noimg{height:74px;} .foot.noimg .fade{display:none;}
.frame{position:absolute;inset:13px;border:1px solid rgba(185,150,77,.55);border-radius:2px;z-index:5;pointer-events:none;}
.frame::before{content:"";position:absolute;inset:4px;border:1px solid rgba(185,150,77,.24);}
.huiwen{position:absolute;width:26px;height:26px;z-index:6;pointer-events:none;}
.huiwen.tl{top:9px;left:9px;} .huiwen.tr{top:9px;right:9px;transform:scaleX(-1);}
.huiwen.bl{bottom:9px;left:9px;transform:scaleY(-1);} .huiwen.br{bottom:9px;right:9px;transform:scale(-1);}
.seal-img{position:absolute;z-index:6;width:52px;height:52px;object-fit:contain;
  filter:drop-shadow(0 1px 3px rgba(120,30,20,.3));opacity:.9;pointer-events:none;top:26px;right:26px;transform:rotate(-4deg);}
.overline{font-family:var(--font-section);font-weight:300;font-size:10.5px;letter-spacing:.42em;color:var(--c-text);padding-left:.42em;margin-bottom:16px;text-shadow:0 1px 0 rgba(255,255,255,.5);}
.title{font-family:var(--font-title);font-weight:700;font-size:33px;letter-spacing:.06em;color:var(--c-title);line-height:1.26;text-shadow:0 1px 0 rgba(255,255,255,.5);}
.subtitle{font-family:var(--font-body);font-size:12.5px;letter-spacing:.03em;color:var(--c-text);margin-top:14px;line-height:1.95;text-shadow:0 1px 0 rgba(255,255,255,.4);}
.stars-line b,p b{font-family:var(--font-body);font-weight:700;color:var(--c-keyword);}
h2{font-family:var(--font-section);font-weight:300;font-size:13px;letter-spacing:.14em;color:var(--c-section-red);margin:0 0 12px;}
p{font-family:var(--font-body);font-size:12.5px;line-height:1.95;color:var(--c-text);letter-spacing:.01em;margin-bottom:10px;text-align:justify;}
.note{font-size:11px;line-height:1.85;color:var(--ink-4);margin-top:6px;text-align:justify;letter-spacing:.01em;}
.note b,.zg{color:var(--c-keyword);}
.zg{font-size:10px;font-weight:400;}
/* 命主档案：置于 .body 顶部，命主生辰 + 命盘核心标签并排，让用户一眼确认按其生辰所排 */
.profile{margin:18px 0 6px;padding:13px 15px;background:rgba(185,150,77,.08);border:1px solid rgba(185,150,77,.30);border-radius:3px;}
.profile .who{font-family:var(--font-section);font-size:12px;color:var(--c-title);letter-spacing:.03em;line-height:1.85;}
.profile .who b{color:var(--c-keyword);font-weight:700;}
.profile .tags{display:flex;flex-wrap:wrap;gap:5px 16px;margin-top:9px;padding-top:9px;border-top:1px dotted rgba(111,101,82,.3);font-size:11.5px;color:var(--c-text);line-height:1.75;}
.profile .tags span b{color:var(--c-keyword);font-weight:700;}
.rule{height:1px;border:0;margin:24px 0;background:linear-gradient(90deg,transparent,var(--gold-line) 18%,var(--gold-hi) 50%,var(--gold-line) 82%,transparent);opacity:.5;}
.sec{margin:22px 0;}
.lead{font-family:var(--font-section);font-size:14px;line-height:2;color:var(--c-title);letter-spacing:.02em;margin-bottom:12px;}
.milestones{margin:12px 0;}
.ms{display:flex;gap:10px;font-size:11.5px;line-height:1.8;padding:5px 0;border-bottom:1px dotted rgba(111,101,82,.3);}
.ms .t{color:var(--c-keyword);font-weight:700;white-space:nowrap;min-width:60px;}
.kv{display:flex;justify-content:space-between;font-size:12px;color:var(--c-text);padding:7px 0;border-bottom:1px dotted rgba(111,101,82,.3);}
.kv b{color:var(--c-title);font-weight:700;}
.kv.hl b{color:var(--c-keyword);}
table{width:100%;border-collapse:collapse;font-size:11px;margin:8px 0;table-layout:fixed;}
th,td{border-bottom:1px solid rgba(111,101,82,.22);padding:6px 5px;text-align:left;line-height:1.55;vertical-align:top;word-break:break-word;}
th{color:var(--c-section-red);font-weight:400;font-size:10.5px;white-space:nowrap;}
/* 紧凑四柱盘：手机端一柱一行、干支/十神/藏干竖向分层，避免横向表格被挤爆或需横滚 */
.pillars{margin:10px 0;}
.pillars .pr{display:flex;align-items:baseline;gap:10px;padding:7px 0;border-bottom:1px dotted rgba(111,101,82,.3);}
.pillars .pr.hl{background:rgba(184,68,58,.05);}
.pillars .pr .col{color:var(--ink-4);font-size:11px;min-width:52px;white-space:nowrap;}
.pillars .pr .gz{font-family:var(--font-body);font-size:11px;color:var(--c-title);letter-spacing:.08em;min-width:40px;}
.pillars .pr.hl .gz{color:var(--c-keyword);}
.pillars .pr .meta{flex:1;font-size:11px;color:var(--c-text);line-height:1.55;}
.pillars .pr .meta .zg{color:var(--c-keyword);}
/* 合婚双方分表：用小标题分隔男/女两组 pillars，避免 8 行糊成一片 */
.pillars-group{margin:6px 0 12px;}
.pillars-group .gh{font-family:var(--font-section);font-size:11.5px;color:var(--c-section-red);letter-spacing:.08em;margin:10px 0 2px;}
.mk-same{color:#4f7a4d;} .mk-diff{color:#b8443a;} .mk-near{color:#a98a4a;}
.back-quote{margin-top:8px;}
.back-quote .line{font-family:var(--font-section);font-size:13px;line-height:2;color:var(--c-title);margin-bottom:12px;letter-spacing:.02em;}
.back-quote .quote{font-size:12px;line-height:1.95;color:var(--c-text);}
.back-quote .who{display:block;font-size:10.5px;color:var(--ink-4);margin-top:6px;letter-spacing:.1em;}
.foot-line{font-size:10.5px;color:var(--ink-4);line-height:1.8;margin-top:16px;text-align:center;letter-spacing:.05em;}
```

## 二、页面外壳（固定不变，把三段内容填进 `.body`）

`<head>` 里放 viewport 锁缩放 + 上面的完整 CSS；`<body>` 结构如下，只有 `.body` 内的三段随命局变化，其余（噪点滤镜、hero/foot 底图、装裱边框、四角回纹、钤印）固定照抄：

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>中式命理 · 综合分析立轴（单面·水墨）</title>
<style>/* ← 整段照抄第一节 CSS 骨架 */</style>
</head>
<body>
<svg class="defs" aria-hidden="true">
  <filter id="paperGrain"><feTurbulence type="fractalNoise" baseFrequency="0.72" numOctaves="3" seed="7" stitchTiles="stitch"/>
    <feColorMatrix type="saturate" values="0"/><feComponentTransfer><feFuncA type="linear" slope="0.6"/></feComponentTransfer>
    <feComposite operator="in" in2="SourceGraphic"/></filter>
</svg>

<div class="scene">
  <div class="card">
    <div class="grain"></div>

    <!-- HERO：底图从 assets/basemaps/ 按 manifest 选。.title-wrap 已贴 hero 底部锚定，不留死白带。
         onerror：图片加载失败时隐藏 img 并给 .hero 加 .noimg（收窄为纯宣纸，不露裂图占位） -->
    <div class="hero">
      <img src="assets/basemaps/【底图文件名】.jpg" alt="" onerror="this.style.display='none';this.closest('.hero').classList.add('noimg');">
      <div class="title-wrap">
        <div class="overline">综 · 命理综合分析</div>
        <div class="title">【大格局名】</div>
        <div class="subtitle">【一句副标题】</div>
      </div>
      <div class="fade"></div>
    </div>

    <div class="body">
      <!-- 命主档案：紧接 HERO，命主生辰 + 命盘核心标签，让用户确认按其生辰所排 -->
      <div class="profile">
        <div class="who">【姓名/性别 · 阳历或阴历生辰 · 出生地】</div>
        <div class="tags"><span>日主 <b>【】</b></span><span>用神 <b>【】</b></span><span>月令 <b>【】</b></span></div>
      </div>
      <!-- ← 此处接「三、三段式组件库」组装出的 ①②③ 三段 -->
    </div>

    <!-- FOOT：与 hero 同一张底图；同样 onerror 兜底 -->
    <div class="foot"><div class="fade"></div><img src="assets/basemaps/【同 hero 底图】.jpg" alt="" onerror="this.style.display='none';this.closest('.foot').classList.add('noimg');"></div>

    <div class="frame"></div>
    <svg class="huiwen tl" viewBox="0 0 26 26" fill="none" stroke="#b9964d" stroke-width="1.1"><path d="M2,10 L2,2 L10,2 M6,10 L6,6 L10,6"/></svg>
    <svg class="huiwen tr" viewBox="0 0 26 26" fill="none" stroke="#b9964d" stroke-width="1.1"><path d="M2,10 L2,2 L10,2 M6,10 L6,6 L10,6"/></svg>
    <svg class="huiwen bl" viewBox="0 0 26 26" fill="none" stroke="#b9964d" stroke-width="1.1"><path d="M2,10 L2,2 L10,2 M6,10 L6,6 L10,6"/></svg>
    <svg class="huiwen br" viewBox="0 0 26 26" fill="none" stroke="#b9964d" stroke-width="1.1"><path d="M2,10 L2,2 L10,2 M6,10 L6,6 L10,6"/></svg>
    <img class="seal-img" src="assets/elements/seal-fushou.png" alt="">
  </div>
</div>
</body>
</html>
```

> **底图路径**：在浏览器/文件直接打开卡片时，`assets/...` 相对路径需卡片与 `assets/` 同级；若把卡片输出到别处，改用底图的绝对路径。钤印同理。

## 三、三段式组件库（积木，按需组合填进 `.body`）

段序固定：命主档案 `.profile` → ①→②→③。每段是一个 `.sec`，段间可用 `<hr class="rule">` 分隔。**所有 `h2` 只用中文，不加英文副标。**

### 命主档案（`.profile`，置于 `.body` 最顶，① 之前）

```html
<div class="profile">
  <div class="who">【姓名/性别 · 阳历或阴历生辰含时辰 · 出生地】</div>
  <div class="tags"><span>日主 <b>【】</b></span><span>用神 <b>【】</b></span><span>月令 <b>【】</b></span></div>
</div>
```
> 命主生辰 + 命盘核心标签并排，与 ① 里的日主/用神呼应，让用户第一眼确认"按我的生辰所排"。其他模块换成对应要素（如紫微填命宫主星/五行局；合婚填双方生辰）。

### ① 综合分析（放最前 · 先给 1-2 句定论）

```html
<div class="sec">
  <h2>综合分析</h2>
  <!-- 1-2 句综合分析结果：性格主轴 + 人生主题，让用户一览全局 -->
  <p class="lead">【1-2 句定论】</p>
</div>
<hr class="rule">
```

> ① 只放 1-2 句 `.lead` 定论。**不放免责句**（免责只在 ③ 末尾出现一次）。关键节点时间轴、优势隐忧等**详细内容全部下沉到 ②**。

### ② 专业分析（按本次命中的意图模块框架，自由组合下列积木）

② 不是写死的结构——**照 `SKILL.md` 第三部分对应模块（A 八字 / B 五行 / C 紫微 / F 合婚 / K 相术 …）的分析框架决定放哪些小节**。每个小节 = 一个 `<div class="sec">` + `<h2>` 分区标题 + 下列适配组件之一：

**散文断语（优势/隐忧、主轴阐述等）** — 用 `p`，重点词包 `<b>`；小字口径注释/出处用 `.note`，**`.note` 一律置于本小节主内容（表格/时间轴/散文）的下方**（先主后次，见下方排版铁律）：
```html
<div class="sec">
  <h2>优势 · 隐忧</h2>
  <p><b>优势——【标签】。</b>【专业断语(标典籍)+大白话+生活场景，融成一段自然行文，不贴"断语/白话/场景"标签】</p>
  <p><b>隐忧——【标签】。</b>【同上，融成一段】</p>
</div>
```

**四柱排盘（八字·单人）** — **手机端一律用 `.pillars` 紧凑竖排**（一柱一行：柱名 / 干支 / 十神·藏干），**不要用横向 `table` 排四柱**（列多必被挤爆或需横滚）。日柱加 `.hl` 高亮：
```html
<div class="sec">
  <h2>四柱 · 排盘</h2>
  <div class="pillars">
    <div class="pr"><span class="col">年柱</span><span class="gz">【干支】</span><span class="meta">【十神 · 藏干】</span></div>
    <div class="pr"><span class="col">月柱</span><span class="gz">【干支】</span><span class="meta">【十神 · 藏干】</span></div>
    <div class="pr hl"><span class="col">日柱</span><span class="gz">【干支】</span><span class="meta">日主【】 · 藏干【】</span></div>
    <div class="pr"><span class="col">时柱</span><span class="gz">【干支】</span><span class="meta">【十神 · 藏干】</span></div>
  </div>
  <p class="note">【口径/出处等小字，放在盘下方】</p>
</div>
```

**合婚双方排盘** — **拆成男 / 女两组 `.pillars`**，各带 `.gh` 小标题，**绝不把 8 行男女混排在一张长表里**：
```html
<div class="sec">
  <h2>双方排盘</h2>
  <div class="pillars-group">
    <div class="gh">男 · 【生辰】</div>
    <div class="pillars">
      <div class="pr"><span class="col">年柱</span><span class="gz">【】</span><span class="meta">【十神】</span></div>
      <!-- 月/日(.hl)/时 三行 -->
    </div>
  </div>
  <div class="pillars-group">
    <div class="gh">女 · 【生辰】</div>
    <div class="pillars"><!-- 年/月/日(.hl)/时 四行 --></div>
  </div>
  <p class="note">【口径注释放两表下方】</p>
</div>
```

**键值排盘（五行数据 / 大运流年 / 宫位等）** — 用 `.kv`，需高亮的行（如当前大运）加 `.hl`：
```html
<div class="sec">
  <h2>五行 · 核心数据</h2>
  <div class="kv"><span>身强弱</span><b>【】</b></div>
  <div class="kv hl"><span>调候用神</span><b>【】</b></div>
</div>
```

**关键节点时间轴（大运/流年里程碑）** — 用 `.milestones`，每条 `.ms`；口径注释 `.note` 放时间轴**下方**：
```html
<div class="milestones">
  <div class="ms"><span class="t">【年龄/年份】</span><span>【一句提醒】</span></div>
</div>
```

**表格（六维对账 / 冲突清单，仅双盘按需）** — 用 `table`（已 `table-layout:fixed` + 自动换行，手机可读），印证标记 `.mk-same`/`.mk-near`/`.mk-diff`：
```html
<table>
  <tr><th>维度</th><th>八字观点</th><th>紫微观点</th><th>印证</th></tr>
  <tr><td>事业</td><td>【】</td><td>【】</td><td class="mk-same">同向</td></tr>
</table>
```

> **按模块取舍**：八字盘常用「优势隐忧 `p` + 四柱 `.pillars` + 五行数据 `.kv` + 大运流年 `.ms` + 主轴阐述 `p`」；合婚用双方 `.pillars` 分表；解梦/相术/求签等模块只需相应的 `p` 散文小节，不必硬套四柱。只放该模块框架要求的小节，缺的不硬凑。
> **先主后次排版铁律**：每个小节先出**主内容**（散文断语 / 排盘 `.pillars`·`.kv` / 时间轴 `.ms` / 对账 `table`），**口径说明、起运推算、出处、免责性小字（`.note`）一律排在主内容之后**，绝不放在 `h2` 与主内容之间抢占视线。用户先看结论，再看注解。
> **`.note` 按需出、不是每节标配**：`.note` 只在"用户光看主内容会误解、需要一句口径/边界提醒才不跑偏"时才加（如术语首现的关键澄清、易被当成宿命判决处的"这是倾向不是判决"式边界）。若主内容本身已把话说清、用户读完即懂，**就不要再补 `.note`**——尤其忌讳每个小节都尾随一段灰字注释，逐节累加会把卡片撑长、稀释重点，用户读不下去。全卡 `.note` 宁少勿滥，只留真正必要的那几处。
> 详细内容（含关键节点时间轴）放这一段；② 与 ③ 间用 `<hr class="rule">` 分隔。

### ③ 观心金句（放最后 · 收尾）

```html
<div class="sec back-quote">
  <h2>观心</h2>
  <p class="line">【1 句命理标签洞察句（共鸣写作法）】</p>
  <p class="quote">「【有出处引用】」<span class="who">——【作者/典籍】</span></p>
  <div class="foot-line">命盘描述的是倾向，不是判决；<br>看盘，是为了把选择权拿回自己手里。</div>
</div>
```

> `.foot-line` 是**全卡唯一的免责/收尾句**，① 与 ② 各小节都不再放免责句。
> **金句只放 1 句 `.quote`**，且必须**按本次命中模块的主题**从 `references/quotes-library.md` 第四部分映射表选（合婚/关系→爱·相守·边界类；八字身旺→变化破局类等），**不能仅按单个五行字面挑句**，否则易主题错位（如合婚卡套一句咏水的处世格言）。

---

## 四、组装指南（生成一张新卡的步骤）

1. 复制「二、页面外壳」整段作为骨架，`<style>` 内粘「一、完整 CSS 骨架」。
2. 从 `assets/basemaps/manifest.json` 按测算结果的 `wuxing`/`mood` 匹配一张底图，填入 hero 与 foot 两处 `img src`（同一张）。`.title-wrap` 已贴 hero 底部锚定（`bottom:22px`），底图内容多少都不留死白带，一般无需调位；若底图主体（如左上鸟枝）与文字重叠，只需微调 `.title-wrap` 的 `left/right` 避让。
3. 填 HERO 文案：`.title` 大格局名**默认排一行、不加 `<br>`**；只有格局名确实超过 6 字、一行放不下时才手动断一次行（HERO 内**不放**日主/用神行，避免被底图裁切）。`.subtitle` 副标题一句。
4. `.body` 顶部填**命主档案** `.profile`：命主生辰 + 命盘核心标签（日主/用神/月令）。
5. 往 `.body` 里依次组装 ①②③：① 用综合分析积木（1-2 句 `.lead`，**不含免责**）；② 按本次命中的模块框架从组件库挑小节拼装；③ 用观心积木（洞察句 + 有出处金句 + `.foot-line` 统一收尾，**免责仅此一处**）。
6. 自检：命主档案是否在最顶且生辰正确；段序是否 档案→①→②→③；`h2` 是否**全中文无英文副标**；免责句是否**只在 ③ 末尾出现一次**；② 的小节是否对应命中模块；**全卡正文是否 ≤2000 字**；**每个解读点是否融成一段自然行文（未贴"术语/白话/场景"标签三段式）**；四柱是否用 `.pillars` 竖排（合婚拆男/女两组）而非横向长表；口径/出处 `.note` 是否都在主内容**下方**（先主后次）、且**按需保留（主内容已说清就不加，全卡不逐节堆注释）**；hero/foot 的 `img` 是否都带 `onerror` 兜底；金句是否真实可考（见 `references/quotes-library.md` 第五部分避坑清单）；术语首现是否有大白话；正文**不出现"本盘采用 skill 规定的…""待权威万年历复核"等元话术/存疑话术**。

## 五、变量替换清单（生成新卡时改这些）
| 位置 | class / 标识 | 内容 |
|---|---|---|
| 底图 | `.hero img` / `.foot img` 的 `src` | 从 `assets/basemaps/` 选一张（按 manifest） |
| 格局名/副标题 | `.title` / `.subtitle` | 大格局名 · 一句副标题（HERO 内不放日主行） |
| 命主档案 | `.profile .who` / `.tags` | 命主生辰 + 日主/用神/月令核心标签 |
| ① 综合分析定论 | `.lead` | **1-2 句**综合分析结果（不含免责） |
| ② 各小节 | `.sec` + `h2` + 组件 | 按命中模块框架组合（`p`/`.kv`/`.ms`/`table`/`.note`） |
| 关键节点 | `.milestones .ms` | 年龄/年份 + 一句，置于 ② |
| 四柱 | `.pillars`（单人）/ 双组 `.pillars`（合婚） | 年/月/日/时柱竖排一柱一行（日柱 `.hl`），不用横向长表 |
| 六维对账（按需） | `table` | 6 维 × 八字/紫微/印证标记 |
| ③ 观心洞察 | `.back-quote .line` | 命理标签洞察句（共鸣写作法） |
| ③ 观心金句 | `.back-quote .quote` | **只 1 句**，按命中模块主题从 quotes-library.md 第四部分映射选，须真实出处 |
| ③ 收尾免责 | `.back-quote .foot-line` | 统一收尾（全卡唯一免责句） |

## 红线
- 正常显示姓名与生辰，无需脱敏；命主档案 `.profile` 置于卡片顶部，让用户确认按其生辰所排。
- 专业术语首次出现必须用大白话解释；断语全程"倾向/能量/建议"，禁命定断言。
- **所有 `h2` 分区标题只用中文**，不加任何英文副标（中式命理，英文出现不合适）。
- **免责句全卡只出现一次**，位于 ③ 观心金句的 `.foot-line`；① 与 ② 各小节不重复免责。
- ① 只给 1-2 句定论，详细推导下沉到 ②；② 的小节由命中模块决定，不写死四柱结构；段序 档案→①→②→③ 固定。
- **正文不暴露元话术与存疑话术**：不写"本盘采用 skill 规定的…""按 skill 规则""待权威万年历复核""待流派确认"等；排盘按主流通行法直接给出确定结论，起盘校正只保留对用户有意义的一句结果（如真太阳时校正后时辰），不展开推导过程。
- 双盘印证为按需模块；若启用，不得为求一致而扭曲任一盘，冲突如实标注。
- **图片兜底**：hero 与 foot 的 `img` 必须带 `onerror`（失败时隐藏 img 并给容器加 `.noimg`），底图加载失败也绝不露系统裂图占位；无图时 hero/foot 自动收窄为纯宣纸底、标题上移，版式不塌。
- **表格手机可读**：四柱排盘一律用 `.pillars` 竖排（一柱一行），合婚拆男/女两组分表，禁用横向长表塞四柱；`table` 仅用于对账类且已 `table-layout:fixed`+自动换行。
- **先主后次**：每小节先出主内容（断语/排盘/时间轴/对账），口径说明、起运推算、出处等 `.note` 小字一律排在主内容之后，不得插在 `h2` 与主内容之间。
- **`.note` 按需、宁缺勿滥**：口径/注释小字只在用户不加提醒会误解时才出，主内容已说清就不加；忌每个小节都尾随灰字注释，逐节累加会撑长篇幅、稀释重点。全卡只保留真正必要的几处。
- 逆行/相冲/化忌以"回顾、调整、留意"为纲，不贩卖焦虑。
- 金句必须真实可考，避坑清单见 `references/quotes-library.md` 第五部分。
