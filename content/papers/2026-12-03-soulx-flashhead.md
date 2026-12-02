---
title: "SoulX-FlashHead: Oracle-guided Generation of Infinite Real-time Streaming Talking Heads"
display_title: "SoulX-FlashHead"
paper_url: "https://arxiv.org/abs/2602.07449"
authors: "Tan Yu et al."
venue: "arXiv"
published: "2026"
read_date: "2026-12-03"
read_at: "2026-12-03T01:51:42+08:00"
status: "待读"
tags: ["Digital Humans", "Lip Sync", "Streaming Video", "Autoregressive Generation", "Knowledge Distillation"]
search_terms: ["SoulX-FlashHead", "Oracle-Guided Bidirectional Distillation", "Temporal Audio Context Cache", "VividHead", "音频驱动说话人生成"]
one_liner: "通过流式音频上下文缓存与 Oracle 引导的双向蒸馏，兼顾音频驱动说话人视频生成的低延迟和长时稳定性。"
---

## 研究问题

这篇论文试图解决什么问题？为什么重要？

## 核心方法

- 方法的关键机制
- 与已有方法最本质的区别

可选：插入一至三张真正帮助回忆的关键图。图片存放在 `content/media/<paper-slug>/`，正文使用相对于当前笔记文件的 `../media/<paper-slug>/...` 路径，便于 Typora 直接预览；标题中注明图号、来源和许可：

```markdown
![方法总览](../media/example-paper/method-overview.webp "论文 Figure 2：方法总览。来源：作者论文，CC BY 4.0。")
```

行内公式使用 `$x_t = f(x_{t-1})$`。独立公式使用：

$$
\mathcal{L}(\theta) = \mathbb{E}_{x \sim p_{\mathrm{data}}}\left[\ell(f_\theta(x), y)\right]
$$

## 关键发现

- 最重要的实验结论与必要数字
- 什么证据真正支持作者的主张

## 我的提问

### Q1：我问 Agent 的问题

凝练后的回答，以及它如何改变了我的理解。

## 局限与疑问

- 论文已知局限
- 我仍不确定或不同意的地方

## 我的判断

是否可信、是否值得复现、与当前工作的关系。

## 下次只看这些

1. 最值得快速回忆的点
2. 第二个关键点
3. 需要采取的行动或后续阅读
