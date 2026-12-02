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

```mermaid
flowchart LR
  classDef ar fill:#e8f1ff,stroke:#3b82f6,color:#1e3a8a
  classDef init fill:#fff4e5,stroke:#f59e0b,color:#78350f
  classDef post fill:#eafaf0,stroke:#10b981,color:#064e3b
  classDef plug fill:#f3e8ff,stroke:#8b5cf6,color:#4c1d95,stroke-dasharray:4 3
  classDef ghost fill:transparent,stroke:transparent,color:transparent
  classDef note fill:#fafafa,stroke:#d4d4d4,color:#374151,text-align:left

  subgraph S1["① AR 基座训练：历史上下文怎么构造（同栏选一）"]
    direction TB
    TF["Teacher Forcing<br/>干净真值历史"]
    DF["Diffusion Forcing<br/>逐 token 独立噪声级"]
    RSF["Resampling Forcing<br/>自重采样历史 · 免老师"]
    NF["Neighbor Forcing<br/>同扩散步邻居"]
  end

  subgraph S2["② 少步学生初始化（同栏选一）"]
    direction TB
    SFI["Self Forcing 原配 ODE 初始化<br/>双向老师轨迹"]
    CF["Causal Forcing<br/>AR 老师 + 因果 ODE"]
    CFPP["Causal Forcing++<br/>因果一致性蒸馏"]
  end

  subgraph S3["③ 自回放 + DMD 后训练（同栏选一个主干）"]
    direction TB
    SF["Self Forcing<br/>短 rollout + 视频级 DMD"]
    SFPP["Self-Forcing++<br/>长 rollout + 抽短窗 DMD"]
    ROLL["Rolling Forcing<br/>滑窗递增噪声联合去噪"]
  end

  subgraph S4["④ 可拆插件：KV / 记忆（多数可叠加）"]
    direction TB
    SINK["Attention Sink<br/>出自 Rolling Forcing"]
    RKV["训推一致 Rolling KV<br/>出自 Self-Forcing++"]
    CKV["ConvKV 记忆压缩<br/>出自 Neighbor Forcing"]
    HR["History Routing top-k<br/>出自 Resampling Forcing"]
  end

  S1 --> S2
  S2 --> S3
  S3 --> S4

  TF ==>|"推广：历史也加噪"| DF
  TF ==>|"warmup"| RSF
  TF ==>|"Stage 1"| CF
  SFI ==>|"改用 AR 老师"| CF
  CF ==>|"仅替换 Stage 2"| CFPP
  SF ==>|"长 rollout + 抽窗"| SFPP
  SF ==>|"滑窗联合去噪"| ROLL

  CF -.->|"✔ Stage 3 沿用"| SF
  CFPP -.->|"✔ Stage 3 沿用"| SF
  NF -.->|"✔ 跳过②，直接 rollout-DMD"| SF

  CFPP -.->|"? 待验证"| SFPP
  RSF -.->|"? 作 Stage 1 老师"| CF

  NF x--x|"✖ 噪声步对齐 vs 窗内递增噪声"| ROLL
  ROLL -.-|"⚠ 放宽因果 vs 逐帧严格因果"| CFPP
  DF -.->|"思想同源：多噪声级"| ROLL

  %% ===== 图例：放在所有边之后，保证上面 linkStyle 0–17 的编号不变 =====
  subgraph LEG["图例"]
    direction LR
    RULE["<b>读图规则</b><br/>• 同一栏 = 同一槽位，栏内择一<br/>• 跨栏默认正交，可组合<br/>• 紫色虚框 = 可拆插件，可跨主干复用<br/>• 只画例外关系，未连线即默认"]
    La1[" "] ==>|"基于 / 继承（原文明确）"| La2[" "]
    Lb1[" "] -.->|"✔ 已组合（原文流水线）"| Lb2[" "]
    Lc1[" "] -.->|"? 正交，可能正收益（推测）"| Lc2[" "]
    Ld1[" "] x--x|"✖ 机制冲突，只能择一"| Ld2[" "]
    Le1[" "] -.-|"⚠ 目标有张力，非硬冲突"| Le2[" "]
    Lf1[" "] -.->|"思想同源（概念联系）"| Lf2[" "]
    Lg1[" "] -->|"流水线阶段顺序"| Lg2[" "]
  end

  S4 ~~~ LEG

  class TF,DF,RSF,NF ar
  class SFI,CF,CFPP init
  class SF,SFPP,ROLL post
  class SINK,RKV,CKV,HR plug
  class La1,La2,Lb1,Lb2,Lc1,Lc2,Ld1,Ld2,Le1,Le2,Lf1,Lf2,Lg1,Lg2 ghost
  class RULE note

  linkStyle 0,1,2 stroke:#bbbbbb,stroke-width:1px
  linkStyle 3,4,5,6,7,8,9 stroke:#2563eb,stroke-width:2.5px
  linkStyle 10,11,12 stroke:#059669,stroke-width:2px
  linkStyle 13,14 stroke:#059669,stroke-width:1.5px,stroke-dasharray:3 4
  linkStyle 15 stroke:#dc2626,stroke-width:2.5px
  linkStyle 16 stroke:#f59e0b,stroke-width:2px,stroke-dasharray:6 4
  linkStyle 17 stroke:#93c5fd,stroke-width:1.5px,stroke-dasharray:2 3

  linkStyle 18 stroke:#2563eb,stroke-width:2.5px
  linkStyle 19 stroke:#059669,stroke-width:2px
  linkStyle 20 stroke:#059669,stroke-width:1.5px,stroke-dasharray:3 4
  linkStyle 21 stroke:#dc2626,stroke-width:2.5px
  linkStyle 22 stroke:#f59e0b,stroke-width:2px,stroke-dasharray:6 4
  linkStyle 23 stroke:#93c5fd,stroke-width:1.5px,stroke-dasharray:2 3
  linkStyle 24 stroke:#bbbbbb,stroke-width:1px
```



## 我的提问

### Q1：流式生成为什么让当前块从纯噪声开始，而不是在上一帧基础上加噪去噪？Tesla FSD v15 Reality View就是这么做的。

热启动可以做，但加噪少会锁住结构（动作僵、口型跟不上），加噪多又省不了步数。它还会把上一块的伪影直接带进下一块，不利于长时程恢复，而且和少步学生从 t=1 开始的训练时间表不一致。

Tesla FSD v15 的 Reality View（约 1B 参数，条件 mean-flow 模型）用的正是"上一帧加噪再去噪"，因为它以 UVE 视觉特征为条件，当前场景几乎已经确定，任务接近 video-to-video 渲染。

数字人由音频驱动，是一对多的生成，需要噪声提供自由度。更合适的折中是流水线式去噪（Diffusion Forcing、Rolling Diffusion、MAGI-1 等）：新帧从纯噪声进入，去噪步数在窗口滑动中分摊。

## 局限与疑问

## 我的判断

## 下次只看这些
