---
title: "“Forcing”家族"
display_title: "“Forcing”家族"
paper_url: ""
authors: "Devonn Hou"
venue: "个人总结"
published: "2026"
read_date: "2026-12-02"
read_at: "2026-12-02T16:43:16+08:00"
status: "整理中"
tags: ["Video Generation", "Autoregressive Generation", "Streaming Video", "Knowledge Distillation", "Training & Optimization"]
search_terms: ["Forcing", "Teacher Forcing", "Diffusion Forcing", "Self Forcing", "Self-Forcing++", "Causal Forcing", "Causal Forcing++", "Rolling Forcing", "Neighbor Forcing", "Resampling Forcing", "曝光偏差", "KV cache", "因果蒸馏"]
one_liner: "把 Forcing 家族记成三道题：训练时看谁的历史，少步学生怎么学，长视频如何越画越稳。"
---

## 研究问题

## 核心方法

| 方法 | 核心操作 | 解决什么 | 一句话记忆 |
| --- | --- | --- | --- |
| **A · AR 训练** | **上下文怎么构造** | | |
| **Teacher Forcing** | 用干净真值历史训练当前帧。 | 提供明确的因果条件监督。 | **看满分成品练画**；推理时却要接着自己的画继续。 |
| **[Diffusion Forcing](https://arxiv.org/abs/2407.01392)** | 各时序 token 独立采样噪声级。 | 学会处理不同脏度的上下文，灵活滚动生成。 | **看随机弄脏的作品练画**；加噪真值仍不等于自己的错误。 |
| **[Self Forcing](https://arxiv.org/abs/2506.08009)** | 训练时用自己的历史 rollout，再做视频级监督。 | 缩小真值历史训练与生成历史推理的差异。 | **上场实战，接着自己画**；短片练过，不代表长片也稳。 |
| **[Neighbor Forcing](https://arxiv.org/abs/2603.11746)** | 传播同一扩散步的历史 latent／KV 表征。 | 减轻跨噪声状态失配；作者配置可省 ODE 初始化。 | **草稿看草稿，第 t 步看第 t 步**；长时生成还靠 ConvKV 记忆。 |
| **[Resampling Forcing](https://arxiv.org/abs/2512.15702)** | 当前模型重采样加噪真值历史，再用帧级扩散目标训练。 | 模拟自身错误，提供无需外部老师的训练路线。 | **把真值交给自己返工，再接着练**；不依赖老师，仍需要数据。 |
| **B · 少步蒸馏** | **初始化与蒸馏目标** | | |
| **[Causal Forcing](https://arxiv.org/abs/2602.02214)** | 先训 AR 老师，再做因果 ODE 初始化与非对称 DMD。 | 避免因果学生硬学依赖未来的双向老师轨迹。 | **老师也关掉“天眼”，再教学生走轨道。** |
| **[Causal Forcing++](https://arxiv.org/abs/2605.15141)** | 用在线相邻步的因果一致性蒸馏替换 ODE 初始化。 | 省去离线完整轨迹，面向逐帧 1–2 步生成。 | **相邻步在线搭桥**；约 4 倍降本指第二阶段。 |
| **C · 长视频** | **稳定性与记忆** | | |
| **[Self-Forcing++](https://self-forcing-pp.github.io/)** | 长 rollout 后随机抽取短窗做 DMD，配合滚动 KV 与噪声回注。 | 让短时老师纠正长视频后段的累积退化。 | **学生跑马拉松，老师抽查短切片**；仍不保证长期记忆。 |
| **[Rolling Forcing](https://kunhao-liu.github.io/Rolling_Forcing_Webpage/)** | 滑窗内按递增噪声级联合去噪，保留初始帧 KV 锚点。 | 减少误差传递，稳定长时外观与场景。 | **几页草稿一起改，卷首留个参照**；窗口内放宽严格因果。 |

## 关键发现

## 我的提问

## 局限与疑问

## 我的判断

## 下次只看这些
