# Arknights Stronghold AI（本模型库对应主程序与 RL 训练框架）

> 仓库：[bluenight258/arknights-stronghold-ai](https://github.com/bluenight258/arknights-stronghold-ai) · 分类：强化学习决策模型与训练框架 · 最近巡检：2026-12-29

## 基本信息

| 字段 | 内容 |
|---|---|
| GitHub 仓库 | [bluenight258/arknights-stronghold-ai](https://github.com/bluenight258/arknights-stronghold-ai) |
| 分类 | 强化学习决策模型与训练框架 |
| 主要语言 | `Python` |
| GitHub Stars / Forks | 29 / 3 |
| 代码许可证 | `AGPL-3.0` |
| 模型/权重许可说明 | 模型权重按本库 Releases 与 NOTICE.md（CC BY-NC 4.0 / 非商用）分发 |
| 适配赛季与口径 | 卫戍协议：盟约 / 规程 2.8.01（V3_1_1，单人 + 多人终极模拟） |
| 最近推送时间 | `2026-12-28` |
| 最新 Release | [v0.8.38-2.8.01](https://github.com/bluenight258/arknights-stronghold-ai/releases/tag/v0.8.38-2.8.01)（2026-12-28） |

## 项目简介

本模型库配套主仓库，集成 AlphaArk 实机适配、MetaV3/血狼版/V4 特化模型训练、多盟约分支训练与 MaaFramework/PySide6 实机工作台。

## 模型架构与训练方法

- **模型/系统架构**：AlphaArk 双网（经济 + 站位）与扩展注意力网络、MetaV3 统一大脑、规则专家引擎及按需下载模型库客户端。
- **训练/优化方案**：基于定制 Rust sh_env 的离线 PPO 强化学习、多策略兜底/速杀/高叠层/V4 阿米娅与复奏特化训练及实机回执闭环。
- **接口与输入输出协议**：实机端通过 model_library.py 读取本仓库 catalog.json / v4/catalog.json / v5/catalog.json 与 community/ 清单校验并安装各版本模型组件。

## 关键亮点与实证记录

- 本仓库（arknights-stronghold-models）的直接主程序与训练代码上游。
- 包含完整实机 OCR/抓包工作台、离线评估套件以及多套特化 AlphaArk/MetaV3 训练管线；v0.8.38（PR #39）新增 ONNX 视觉 AI（商店卡面/棋盘/装备/数字）、stdio MCP 接管桥、本地 BM25 攻略检索及 R4 MetaV3-Split D2 模型发布。

## 权重、Release 与外部资源链接

- [本仓库 R4 最新模型发布（v5 MetaV3-Split D2）](https://github.com/bluenight258/arknights-stronghold-models/releases/tag/models-v0.8.38-2.8.01-r4)
- [本仓库 R3 模型发布（V4 阿米娅 / 复奏）](https://github.com/bluenight258/arknights-stronghold-models/releases/tag/models-v0.8.37-2.8.01-r3)
- [本仓库 R2 基础组件发布（V8.3.5.4）](https://github.com/bluenight258/arknights-stronghold-models/releases/tag/models-v8.3.5.4-2.8.01-r2)
- **Release [v0.8.38-2.8.01](https://github.com/bluenight258/arknights-stronghold-ai/releases/tag/v0.8.38-2.8.01)**（2026-12-28）
  - [`StrongholdAI-V0.8.38-FullExperience-Portable-win64.zip`](https://github.com/bluenight258/arknights-stronghold-ai/releases/download/v0.8.38-2.8.01/StrongholdAI-V0.8.38-FullExperience-Portable-win64.zip)（949.64 MB）
  - [`StrongholdAI-V0.8.38-FullExperience-Portable-win64.zip.sha256`](https://github.com/bluenight258/arknights-stronghold-ai/releases/download/v0.8.38-2.8.01/StrongholdAI-V0.8.38-FullExperience-Portable-win64.zip.sha256)（1 KB）
  - [`StrongholdAI-V0.8.38-OnDemand-Setup-win64.exe.sha256`](https://github.com/bluenight258/arknights-stronghold-ai/releases/download/v0.8.38-2.8.01/StrongholdAI-V0.8.38-OnDemand-Setup-win64.exe.sha256)（1 KB）
- **Release [v8.3.6.0-2.8.01](https://github.com/bluenight258/arknights-stronghold-ai/releases/tag/v8.3.6.0-2.8.01)**（2026-12-27）
  - [`StrongholdAI-V8.3.6.0-OnDemand-Portable-win64.zip`](https://github.com/bluenight258/arknights-stronghold-ai/releases/download/v8.3.6.0-2.8.01/StrongholdAI-V8.3.6.0-OnDemand-Portable-win64.zip)（418.52 MB）
  - [`StrongholdAI-V8.3.6.0-OnDemand-Portable-win64.zip.sha256`](https://github.com/bluenight258/arknights-stronghold-ai/releases/download/v8.3.6.0-2.8.01/StrongholdAI-V8.3.6.0-OnDemand-Portable-win64.zip.sha256)（1 KB）
  - [`StrongholdAI-V8.3.6.0-OnDemand-Setup-win64.exe.sha256`](https://github.com/bluenight258/arknights-stronghold-ai/releases/download/v8.3.6.0-2.8.01/StrongholdAI-V8.3.6.0-OnDemand-Setup-win64.exe.sha256)（1 KB）
- **Release [v0.8.37-2.8.01](https://github.com/bluenight258/arknights-stronghold-ai/releases/tag/v0.8.37-2.8.01)**（2026-12-27）
  - [`StrongholdAI-V0.8.37-OnDemand-Portable-win64.zip`](https://github.com/bluenight258/arknights-stronghold-ai/releases/download/v0.8.37-2.8.01/StrongholdAI-V0.8.37-OnDemand-Portable-win64.zip)（418.51 MB）
  - [`StrongholdAI-V0.8.37-OnDemand-Portable-win64.zip.sha256`](https://github.com/bluenight258/arknights-stronghold-ai/releases/download/v0.8.37-2.8.01/StrongholdAI-V0.8.37-OnDemand-Portable-win64.zip.sha256)（1 KB）
  - [`StrongholdAI-V0.8.37-OnDemand-Setup-win64.exe.sha256`](https://github.com/bluenight258/arknights-stronghold-ai/releases/download/v0.8.37-2.8.01/StrongholdAI-V0.8.37-OnDemand-Setup-win64.exe.sha256)（1 KB）

## 仓库关键训练/模型文件线索

- `nana_placement/alphaark_bloodwolf/attn_model_ext.py`
- `nana_placement/alphaark_bloodwolf/build_p2_sh_env.py`
- `nana_placement/alphaark_bloodwolf/build_relocatable_sh_env.py`
- `nana_placement/alphaark_bloodwolf/eval_alphaark_bloodwolf.py`
- `nana_placement/alphaark_bloodwolf/eval_damaztic.py`
- `nana_placement/alphaark_bloodwolf/train_alphaark_bloodwolf.py`
- `nana_placement/alphaark_bloodwolf/train_damaztic.py`
- `nana_placement/alphaark_bloodwolf/train_lose_small_win_big.py`
- `nana_placement/alphaark_bloodwolf/train_speedkill.py`
- `nana_placement/alphaark_bloodwolf/train_superstack.py`
- `nana_placement/bench_diag_dev.py`
- `nana_placement/bench_harness.py`

## 合规与来源声明

- 本资料卡仅记录公开仓库元信息、技术路线与原始发布链接，**不包含**上游源码副本、模型权重或游戏原始数据。
- 《明日方舟》及「卫戍协议」相关名称、角色与数据版权归原权利人所有；具体代码与权重使用范围请以原仓库 `LICENSE` / `NOTICE` 为准。

[返回社区项目总览](../INDEX.md)
