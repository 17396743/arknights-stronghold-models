# 卫戍协议助手 · 模型库

[主程序与训练代码](https://github.com/bluenight258/arknights-stronghold-ai) · [下载组件](https://github.com/bluenight258/arknights-stronghold-models/releases/tag/models-v8.3.5.4-2.8.01-r2) · [校验清单](SHA256SUMS)

从作战台打开 **模型库**，点击 **检查更新**，选中一个模型并安装。已安装的模型可离线使用。此入口需要带模型管理功能的新版客户端。原版 V8.3.5.4 安装程序仍可独立使用。

本库只维护模型目录和发布记录。权重、推理组件、配套数据、许可和对应源码存放在 Releases 中。多个模型共用的文件只下载一次。**请勿把单个 ZIP 解压覆盖原安装目录**，同一模型所需的文件可能分布在多个组件中。

## 当前模型目录

当前目录提供 7 个模型包、8 个作战台配置。MetaV3 一次安装即可选择上限版或兜底版。本地通用 ONNX 仍可通过客户端单独导入。

所有文件均提取自[公开的 V8.3.5.4 安装程序](https://github.com/bluenight258/arknights-stronghold-ai/releases/tag/v8.3.5.4-2.8.01)，适配 2.8.01。安装程序的 SHA-256 记录在 [release.json](release.json)。

| 作战台选项 | 模型 ID | 首次下载约 MB |
|---|---|---:|
| AlphaArk 原版 | `alphaark` | 33.65 |
| AlphaArk 低换位版 | `alphaark_stable` | 33.65 |
| AlphaArk 血狼版 | `alphaark_bloodwolf` | 34.54 |
| 上限版与 V6.1 兜底版 | `unified_metav3` | 59.83 |
| 兜底 V2 IT20 | `alphaark_carry_v2` | 22.67 |
| 四策略兜底 V2.3 IT64 | `alphaark_carry_v23` | 22.67 |
| 幻雨之秋高叠层版 | `alphaark_rain_hs5` | 30.34 |

安装 AlphaArk 原版后再选低换位版时，客户端会复用已经校验过的组件。实际下载量取决于本机缓存。

## 离线安装

1. 将[当前版本](https://github.com/bluenight258/arknights-stronghold-models/releases/tag/models-v8.3.5.4-2.8.01-r2)的 `catalog.json` 和所有 ZIP 下载至同一新目录，保留文件名。可按 `SHA256SUMS` 检查。
2. 在支持模型库的主程序源码根目录运行下列命令。首次离线使用需提供客户端内置摘要匹配的目录，后续也可使用曾在线校验的目录。

```powershell
python -X utf8 stronghold_maa/model_library.py install alphaark_carry_v23 --from-dir D:\StrongholdModels
```

## 目录与发布约定

- [catalog.json](catalog.json) 的 `models` 按 ID 描述适配器、版本和每个安装路径对应的 SHA-256。`parts` 记录每个 ZIP 的发布标签、大小、摘要和内部文件索引。
- 同一模型 ID 的一个版本只对应一份确定的文件清单。更新时保留旧 Release，递增目录序号。更换原生可执行文件需要先在主程序审查并加入受信任的引擎。
- 请将模型说明、来源、许可、输入输出协议和测试结果随提案提交。请勿直接提交权重、训练检查点、动态库或本地数据库。

## 来源与使用范围

本项目免费，未经游戏官方或上游项目背书。[AlphaArk](https://github.com/Archettto/alpha-ark) 与 [Stronghold-Protocol](https://github.com/sganggs/Stronghold-Protocol) 的引擎代码遵循各自的 GPL-3.0-or-later 声明。AlphaArk 原模型及评测报告适用 [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)，未经授权禁止商用。游戏数据及素材权利归原权利人所有。

请保留[上游声明](NOTICE.md)和每个组件的随附文件。各版本的源码、补丁、许可与署名可单独下载 [sources-and-notices.zip](https://github.com/bluenight258/arknights-stronghold-models/releases/download/models-v8.3.5.4-2.8.01-r2/sources-and-notices.zip)，也可获取[对应主程序源码](https://github.com/bluenight258/arknights-stronghold-ai/tree/v8.3.5.4-2.8.01)。
