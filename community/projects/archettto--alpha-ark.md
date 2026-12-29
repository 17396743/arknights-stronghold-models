# AlphaArk（上游核心 RL 引擎与双网络训练）

> 仓库：[Archettto/alpha-ark](https://github.com/Archettto/alpha-ark) · 分类：强化学习决策模型与训练框架 · 最近巡检：2026-12-29

## 基本信息

| 字段 | 内容 |
|---|---|
| GitHub 仓库 | [Archettto/alpha-ark](https://github.com/Archettto/alpha-ark) |
| 分类 | 强化学习决策模型与训练框架 |
| 主要语言 | `Rust` |
| GitHub Stars / Forks | 69 / 10 |
| 代码许可证 | `GPL-3.0` |
| 模型/权重许可说明 | CC BY-NC 4.0（严禁商用） |
| 适配赛季与口径 | 卫戍协议：盟约 / 规程 20（V3_1_1 实机敌人增益口径） |
| 最近推送时间 | `2026-12-28` |
| 最新 Release | [v0.3.2](https://github.com/Archettto/alpha-ark/releases/tag/v0.3.2)（2026-12-23） |

## 项目简介

卫戍协议：盟约（规程 20）标杆强化学习项目，内置 Rust 高速对局/战斗引擎 sh_env、注意力经济网络（PPO）与两阶段站位生成器。

## 模型架构与训练方法

- **模型/系统架构**：注意力经济网络（AttnNet，约 4.15 MB 推理权重）+ 生成式站位网络（placement .genrs，约 9.12 MB）+ 可选站位评分器。
- **训练/优化方案**：Rust 多线程高速仿真采样（PPO 每轮约 1 万局 15 回合真实战斗含隐藏核心分支）+ 站位生成器先模仿学习再真实战斗 RL 微调。
- **接口与输入输出协议**：原生 Rust sh_env（CPU 推理或独立 GPU 推理服务），经济权重为二进制 econ-v0.3.x / PyTorch .pt，站位权重为 .genrs / .pt，配套 SHA256SUMS。

## 关键亮点与实证记录

- 目前社区应用最广泛的 AlphaArk 架构上游，配套 v0.3.2 经济权重与 placement-v0.2.0 站位权重。
- 经济规则与 JS 参考环境逐步对齐，固定种子与网络下 Linux/macOS 测试结果逐局可复现；近期主干已合入 PR #22（release/bands6）、PR #23（SH_CALIBRATION=full 地面阻挡校准测试）与 PR #24（Windows x86-64 MSVC 编译耗时优化）。
- 本模型库多个实机变体均基于其 Rust 引擎与 69 张量推理格式扩展。

## 权重、Release 与外部资源链接

- **Release [v0.3.2](https://github.com/Archettto/alpha-ark/releases/tag/v0.3.2)**（2026-12-23）
  - [`econ-v0.3.2`](https://github.com/Archettto/alpha-ark/releases/download/v0.3.2/econ-v0.3.2)（4.15 MB）
  - [`econ-v0.3.2.json`](https://github.com/Archettto/alpha-ark/releases/download/v0.3.2/econ-v0.3.2.json)（2 KB）
  - [`econ-v0.3.2.pt`](https://github.com/Archettto/alpha-ark/releases/download/v0.3.2/econ-v0.3.2.pt)（4.18 MB）
  - [`placement-v0.2.0.genrs`](https://github.com/Archettto/alpha-ark/releases/download/v0.3.2/placement-v0.2.0.genrs)（9.12 MB）
  - [`placement-v0.2.0.pt`](https://github.com/Archettto/alpha-ark/releases/download/v0.3.2/placement-v0.2.0.pt)（8.80 MB）
  - [`SHA256SUMS`](https://github.com/Archettto/alpha-ark/releases/download/v0.3.2/SHA256SUMS)（1 KB）
- **Release [v0.3.1](https://github.com/Archettto/alpha-ark/releases/tag/v0.3.1)**（2026-12-19）
  - [`econ-v0.3.1`](https://github.com/Archettto/alpha-ark/releases/download/v0.3.1/econ-v0.3.1)（4.15 MB）
  - [`econ-v0.3.1.json`](https://github.com/Archettto/alpha-ark/releases/download/v0.3.1/econ-v0.3.1.json)（2 KB）
  - [`econ-v0.3.1.pt`](https://github.com/Archettto/alpha-ark/releases/download/v0.3.1/econ-v0.3.1.pt)（4.18 MB）
  - [`placement-v0.2.0.genrs`](https://github.com/Archettto/alpha-ark/releases/download/v0.3.1/placement-v0.2.0.genrs)（9.12 MB）
  - [`placement-v0.2.0.pt`](https://github.com/Archettto/alpha-ark/releases/download/v0.3.1/placement-v0.2.0.pt)（8.80 MB）
  - [`SHA256SUMS`](https://github.com/Archettto/alpha-ark/releases/download/v0.3.1/SHA256SUMS)（1 KB）
- **Release [v0.3.0](https://github.com/Archettto/alpha-ark/releases/tag/v0.3.0)**（2026-12-15）
  - [`econ-v0.3.0`](https://github.com/Archettto/alpha-ark/releases/download/v0.3.0/econ-v0.3.0)（4.15 MB）
  - [`econ-v0.3.0.json`](https://github.com/Archettto/alpha-ark/releases/download/v0.3.0/econ-v0.3.0.json)（2 KB）
  - [`econ-v0.3.0.pt`](https://github.com/Archettto/alpha-ark/releases/download/v0.3.0/econ-v0.3.0.pt)（4.18 MB）
  - [`placement-scorer-v0.1.0.bin`](https://github.com/Archettto/alpha-ark/releases/download/v0.3.0/placement-scorer-v0.1.0.bin)（3.13 MB）
  - [`placement-scorer-v0.1.0.pt`](https://github.com/Archettto/alpha-ark/releases/download/v0.3.0/placement-scorer-v0.1.0.pt)（3.15 MB）
  - [`placement-v0.1.0.genrs`](https://github.com/Archettto/alpha-ark/releases/download/v0.3.0/placement-v0.1.0.genrs)（8.65 MB）
  - [`placement-v0.1.0.pt`](https://github.com/Archettto/alpha-ark/releases/download/v0.3.0/placement-v0.1.0.pt)（8.47 MB）
  - [`SHA256SUMS`](https://github.com/Archettto/alpha-ark/releases/download/v0.3.0/SHA256SUMS)（1 KB）

## 仓库关键训练/模型文件线索

- `engine/Cargo.toml`
- `engine/src/econ/policy.rs`
- `engine/src/sim/content/kits/batch_a/supports.rs`
- `engine/tests/support`
- `engine/tests/support/mod.rs`
- `engine/tests/training_rules.rs`
- `engine/tools/bench_teach.sh`
- `training`
- `training/demo`
- `training/demo/upeval.mjs`
- `training/demo/upeval.sh`
- `training/demo/upeval_ai.mjs`

## 合规与来源声明

- 本资料卡仅记录公开仓库元信息、技术路线与原始发布链接，**不包含**上游源码副本、模型权重或游戏原始数据。
- 《明日方舟》及「卫戍协议」相关名称、角色与数据版权归原权利人所有；具体代码与权重使用范围请以原仓库 `LICENSE` / `NOTICE` 为准。

[返回社区项目总览](../INDEX.md)
