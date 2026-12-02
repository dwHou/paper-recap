---
title: "Causal Forcing: Autoregressive Diffusion Distillation Done Right for High-Quality Real-Time Interactive Video Generation"
display_title: "Causal Forcing"
paper_url: "https://arxiv.org/abs/2602.02214"
authors: "Hongzhou Zhu et al."
venue: "ICML"
published: "2026"
read_date: "2026-12-01"
read_at: "2026-12-01T17:38:29+08:00"
status: "待读"
tags: ["Video Generation", "Autoregressive Generation", "Diffusion Models", "Knowledge Distillation", "Training & Optimization"]
search_terms: ["Causal Forcing", "Causal ODE Distillation", "Asymmetric DMD", "Teacher Forcing", "Frame-level Injectivity", "因果蒸馏"]
one_liner: "三阶段：先用 Teacher Forcing 训练因果扩散老师，再用因果 ODE 轨迹初始化少步学生，最后用双向老师做 DMD 提升质量。"
---

## 研究问题

为什么把双向扩散老师的 ODE 轨迹直接交给因果学生，会产生模糊和不一致？

老师生成当前帧时能看未来，学生却看不到；在学生可见的信息下，监督终点可能不唯一，MSE 回归会趋向条件均值。论文将其归结为帧级单射性（frame-level injectivity）不满足。[来源：论文 §3.2](https://arxiv.org/html/2602.02214v5)。

## 核心方法

### Causal Forcing

**AR diffusion → causal ODE distillation → asymmetric DMD。**

> a three-stage method that sequentially consists of teacher forcing autoregressive diffusion training, causal ODE distillation, and asymmetric DMD.

相对 [CausVid](2026-11-04-causvid.md) / [Self Forcing](2026-11-04-self-forcing.md) 的“ODE 初始化 → DMD”，增加第一阶段，因果扩散训练，并改用因果老师生成 ODE 配对数据。

1. **AR Diffusion——先封住老师的“天眼”：** 用 Teacher Forcing 训练多步 AR 扩散模型：当前块只能看干净历史和当前带噪块，先适配因果结构，再考虑压缩采样步数。这里的干净训练视频不必来自真实拍摄；论文实现使用双向模型合成的数据。
2. **Causal ODE——盲人教盲人，规矩全对齐：** 固定同一段干净历史，用 AR 老师生成当前块的 PF-ODE 轨迹，学生学习“带噪中间状态（比如 t = 1000/750/500/250 ） → 同轨迹干净终点”。默认继承第一阶段 AR 权重，获得少步生成的起点。
3. **Asymmetric DMD——最后再请双向大神来拔高画质：** 沿用 Self Forcing 的 Self-Rollout DMD 流程；此时做分布对齐，无需逐样本复现双向老师的轨迹，可以重新使用强双向模型作为 real-score 老师。它提供的是 score 指导，不是简单的真假分类器。[来源：论文 §3.3、附录 D](https://arxiv.org/html/2602.02214v5)。

### Causal Forcing++

> [!NOTE]
>
> **Causal Forcing++** 是原班人马（清华朱军、李崇轩团队等）针对原版 Causal Forcing 在工程落地时**最恶心、最烧钱的痛点（第二阶段）**做的一次“外科手术式升级”。很多开源世界模型（如 Matrix-Game 3.5/4.0、DreamX-World 等）直接用上了这套方案。

原版 Causal Forcing 的三阶段是：`Stage 1 (AR Diffusion) → Stage 2 (Causal ODE) → Stage 3 (Asymmetric DMD)`。 虽然它在数学上修好了前作的 Bug，但 **Stage 2（Causal ODE 蒸馏）在工程上太笨重了**：

1. **造数据极慢、极占硬盘**：为了让 4 步学生学 50 步 AR 老师的轨迹，你必须先让 AR 老师在几万个视频上**从头到尾跑完完整的 50 步采样**，把中间那几个固定步数 `[1000, 750, 500, 250]` 和终点 `0` 的潜变量全存进硬盘里（Offline Data Curation）。
2. **很难往极致低延迟（逐帧 1~2 步）扩展**：原版做的是 **Chunk-wise**（每块3个latent帧）且需要 4 步。实时游戏这类场景，需要**Frame-wise（**每次 1 个 latent 帧，响应更快）且只跑 1~2 步。在这种极限设置下，逐帧去跑 50 步离线 ODE 轨迹不仅算力爆炸，而且步数压到 1~2 步后，训练起点全部集中在高噪声端，学生要从高噪声状态（1 步时就是纯噪声）一步跳到轨迹终点，跨度大，优化难度也更大。

Causal Forcing++的Stage 1 和 Stage 3 完全不变！仅仅把 Stage 2 的 `Causal ODE Distillation` 替换成了 `Causal CD (Causal Consistency Distillation，因果一致性蒸馏)`！

还是拿生成**第 3 块**举例：两版都固定真实、干净的第 1、2 块，也都用 AR teacher。区别是**谁给终点标签**。

|                                 | 第二阶段怎么训练                                             |
| ------------------------------- | ------------------------------------------------------------ |
| **Causal Forcing：Causal ODE**  | 老师提前跑完整条去噪轨迹，存下若干带噪状态 $x_t$ 和最终成品 $x_0$。学生从 $x_t$ 直接回归老师跑出来的 $x_0$。 |
| **Causal Forcing++：Causal CD** | 训练时先给真实第 3 块加噪得到 $$x_t$$，老师只在线走一个 ODE 小步，得到 $$\hat{x}_{t-\Delta t}$$。让学生从 $$x_t$$ 预测的终点，和学生的 EMA 副本从 $$\hat{x}_{t-\Delta t}$$ 预测的终点一致。 |

## 关键发现

待读：实验结论、关键数字和消融结果待补充。

## 我的提问

### Q1：第一阶段同时做了哪两件事？

主要是**造出能生成因果 ODE 配对数据的老师**，同时给学生提供已经适配因果结构的初始权重。两者都存在，但论文附录 C.3 的对照表明，主要收益来自配对数据的构造，不能把它全归功于更好的权重初始化。

### Q2：为什么向“Frame-wise + 1~2 步”演进时，必须把 Causal ODE 换成 Causal CD？

1. **算力与存储账算不过来（Costly to scale）**：从按块（Chunk）变成逐帧（Frame），串行的单位数变成原来的好几倍，每个单位都要完整走几十步 ODE，可并行度下降，造数据更慢。

2. **逐帧放大误差，对初始化要求更高（Harder to optimize）**：

   - 逐帧生成失去了块内多帧的双向纠错，且自回归滚动次数剧增（如 21 次），粒度越细，自回归的次数越多，误差累积越严重。
   - 单帧在 1~2 步下的微小误差会被剧烈放大。Causal ODE 要求学生从高噪声状态直接回归到轨迹终点，跨度太大。步数越少，每一步要跨的距离越大，回归误差也越大；

   而 Causal CD 通过**对齐相邻时间步的局部一致性**，优化难度大幅降低。实验上 CD 的效果和 ODE 持平或略好，主要优势在于第二阶段成本降到约 1/4，而且不需要存储轨迹。

## 局限与疑问

- **初步代价判断：** 多了 AR 扩散训练和因果 ODE 轨迹生成，流程更复杂。
- **成本口径需区分：** 论文把初始化预算分为 2K 步 AR 训练＋1K 步 ODE 蒸馏，与基线 3K 步初始化对齐。不能仅凭“多一个阶段”断言总训练成本必然增加；轨迹采样开销与端到端成本仍待核对。[来源：论文附录 D](https://arxiv.org/html/2602.02214v5)。
- 其他局限与疑问待补充。

## 我的判断

初步理解：先对齐因果可见性，再压缩采样步数，最后通过 DMD 提升质量。可信度、复现价值及与当前工作的关系待精读后补充。

## 下次只看这些

1. 三阶段：AR diffusion → causal ODE distillation → asymmetric DMD。
2. 第一阶段主要为 ODE 蒸馏提供因果配对数据；继承 AR 权重是另一作用。
3. 继续核对帧级单射性、初始化消融和完整成本口径。
