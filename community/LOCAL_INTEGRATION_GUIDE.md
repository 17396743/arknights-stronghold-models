# 云端权重本地一键接入指南

本指南用于将 [community/weights_manifest.json](weights_manifest.json) 收录的各社区云端权重（托管在 GitHub Releases、原项目仓库与 ModelScope），通过仓库内置的零第三方依赖桥接器 [community/local_bridge.py](local_bridge.py) 安全拉取、校验并接入本机环境。

> **隔离与合规原则**：本工具默认将云端权重落盘到独立本地目录，绝不覆盖主程序受保护的既有原版权重目录；原仓库未声明开源许可证（`NONE`）的实验权重默认跳过，仅在显式指定 `--allow-unlicensed` 时才会拉取。

## 一、快速上手（一键同步全部合法云端权重）

在仓库根目录执行（Windows 会自动读取 WinINet 系统代理，无需手动配置环境变量）：

```powershell
# 1. 查看全部云端可接入模型包及本地状态
python -X utf8 community/local_bridge.py list --models-dir D:\StrongholdCommunityModels

# 2. 一键同步全部带明确开源/非商用许可的云端权重，校验哈希并导出统一本地注册表
python -X utf8 community/local_bridge.py sync-all `
  --models-dir D:\StrongholdCommunityModels `
  --base-alphaark-dir E:\一堆代码\欧耶耶\何忆卫\stronghold_maa\models\alphaark
```

执行完成后，目标目录下会自动产出：
- `<pack_id>/bridge_config.json`：每个模型的本地绝对路径、二进制格式指纹、哈希校验状态与接入方式；
- `_mounted_alphaark/<pack_id>/`：对所有 `alphaark_native_compat` 同构权重自动组装好的独立可执行目录（含全量 SHA-256 `manifest.json`，并自动完成 `alphaark_cpu.exe` 进程 `status` 握手自检）；
- `local_registry.json` 与 `LOCAL_MODELS_README.md`：供任意本地工作台或评测脚本读取的统一总注册表。

## 二、按接入层级分类说明

| 接入模式（`integration_mode`） | 本地接入方式 | 代表模型包 |
|---|---|---|
| `alphaark_native_compat` | 与本机 `alphaark_cpu.exe` 69 张量格式字节级同构；`mount-alphaark` 只读复制本机引擎与数据后即可通过 JSON-lines 协议直接推理 | `archettto_alphaark_v032` |
| `onnx_maa_classify` | 按 MaaFramework 资源规范落盘至 `model/classify/shop_faces.onnx`，并附 `labels.json` 与 `SHOP_FACES.json`；`verify-onnx` 自动用 `onnxruntime` 实测 CPU 推理 | `arkharness_shop_recognition_onnx` |
| `alphaark_custom_rust_runtime` | 定制扩展版 Rust 引擎权重（例如 `siracusa-v23.bin` / `victoria-v1.bin` 为 4,380,240 字节 `ops15_env` 布局），落盘校验后记录对应引擎编译与启动入口 | `jayzili_siracusa_v23`、`jayzili_victoria_v1` |
| `alphaark_cond_runtime` | 多条件注意力权重（3000 条件），官方 SHA-256 强校验并配套 `placement-v0.2.0.genrs` | `jiyideshenke_alphaark_cond_v031` |
| `pytorch_checkpoint` | PyTorch `.pt` 权重包，官方 SHA-256 强校验并写入统一注册表供 Python 评测/推理脚本按 `pack_id` 加载 | `bmryggdrasil_alphastronghold_v1`、`carlosdjy_garrison_rl_sp3` |
| `js_bundle` | 纯 JS 单核 CPU 推理模型包，校验 MD5 后自动安全解压到 `extracted/` 供 Node.js 复刻版直接加载 | `stardust_stronghold_rl_mlp70m` |

## 三、Python 本地代码两行直接接入

任意本地脚本无需硬编码路径，只需导入 `community/local_bridge.py`：

```python
from community.local_bridge import get_local_pack, load_local_registry, open_alphaark_session

# 1. 读取统一注册表，查询所有已校验本地模型
registry = load_local_registry(r"D:\StrongholdCommunityModels")
print("已接入模型：", list(registry["packs"].keys()))

# 2. 获取商店卡面 ONNX 识别模型本地路径
shop_pack = get_local_pack("arkharness_shop_recognition_onnx", r"D:\StrongholdCommunityModels")
onnx_path = shop_pack["files"][0]["local_abspath"]

# 3. 直接调起已通过握手校验的本地 AlphaArk 原生推理会话
with open_alphaark_session("archettto_alphaark_v032", r"D:\StrongholdCommunityModels") as rt:
    print(rt.request("status"))
```

## 四、按需单项操作命令

```powershell
# 只拉取单个权重包（例如仅接入叙拉古 V23 或商店卡面 ONNX）
python -X utf8 community/local_bridge.py install jayzili_siracusa_v23 arkharness_shop_recognition_onnx --models-dir D:\StrongholdCommunityModels

# 单独组装并实测某个 AlphaArk 原生同构权重
python -X utf8 community/local_bridge.py mount-alphaark archettto_alphaark_v032 `
  --models-dir D:\StrongholdCommunityModels `
  --base-dir E:\一堆代码\欧耶耶\何忆卫\stronghold_maa\models\alphaark

# 单独校验 ONNX 视觉模型 CPU 推理
python -X utf8 community/local_bridge.py verify-onnx arkharness_shop_recognition_onnx --models-dir D:\StrongholdCommunityModels
```
