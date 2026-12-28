# -*- coding: utf-8 -*-
"""卫戍协议云端权重 → 本地一键接入桥接器（零第三方依赖）。

核心能力：
1. 读取 community/weights_manifest.json，按需从 GitHub Releases / 仓库 / ModelScope
   原子下载社区模型权重，自动复用 Windows WinINet 代理并强制校验官方 SHA-256 / MD5；
2. 自动执行二进制格式指纹探测（识别 AlphaArk 原生 69 张量、ops15 扩展权重、ONNX、PyTorch、.genrs 等）；
3. 针对 alphaark_native_compat 同构权重，支持 mount-alphaark 只读复用本机已有 alphaark_cpu.exe 与
   游戏数据组装独立可运行实例，并发送 {"api":1,"op":"status"} 做真实推理进程握手验证；
4. 针对 onnx_maa_classify 模型，支持 verify-onnx 实测 CPU 推理并产出 MaaFramework 节点配置；
5. 统一导出 local_registry.json 与 LOCAL_MODELS_README.md，并提供可 import 的轻量 Python 接口
   load_local_registry() / get_local_pack() / open_alphaark_session() 供本地脚本或作战台直接接入。
"""

from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
import urllib.request
from typing import Any, Iterator

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_MANIFEST = SCRIPT_DIR / "weights_manifest.json"
DEFAULT_MODELS_DIR = SCRIPT_DIR.parent / "local_models"

# AlphaArk 原版 69 张量标准经济权重长度（字节）
ALPHAARK_NATIVE_ECON_BYTES = 4355592


def detect_proxy(explicit: str | None = None) -> str | None:
    """优先使用显式参数，其次环境变量，最后在 Windows 上读取 WinINet 系统代理。"""
    if explicit is not None:
        return explicit.strip() or None
    for k in ("HTTPS_PROXY", "HTTP_PROXY", "https_proxy", "http_proxy"):
        v = os.environ.get(k)
        if v:
            return v.strip()
    if os.name == "nt":
        try:
            import winreg

            key_path = r"Software\Microsoft\Windows\CurrentVersion\Internet Settings"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path) as key:
                enable, _ = winreg.QueryValueEx(key, "ProxyEnable")
                server, _ = winreg.QueryValueEx(key, "ProxyServer")
                if int(enable) == 1 and server:
                    s = str(server).strip()
                    return s if "://" in s else f"http://{s}"
        except OSError:
            pass
    return None


def safe_relpath(rel: str) -> Path:
    """严防路径穿越，禁止绝对路径、盘符或上级目录引用。"""
    if not rel or rel.startswith(("/", "\\")) or ":" in rel:
        raise ValueError(f"非法相对路径: {rel}")
    parts = Path(rel).parts
    if any(p in ("..", "") for p in parts):
        raise ValueError(f"路径包含禁止片段: {rel}")
    return Path(*parts)


def file_hash(path: Path, algo: str = "sha256") -> str:
    h = hashlib.new(algo)
    with path.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def sniff_binary_format(path: Path) -> str:
    """识别本地模型文件的实际二进制封装类型，防止误装不兼容引擎。"""
    size = path.stat().st_size
    head = path.read_bytes()[:16] if size > 0 else b""
    name = path.name.lower()
    if name.endswith(".json"):
        return "json_metadata"
    if name.endswith(".md"):
        return "markdown_doc"
    if name.endswith(".onnx"):
        return "onnx_protobuf"
    if name.endswith(".genrs"):
        return "alphaark_placement_genrs"
    if name.endswith(".tar.gz") or head[:2] == b"\x1f\x8b":
        return "gzip_tar_archive"
    if head[:4] == b"PK\x03\x04":
        return "pytorch_zip_checkpoint"
    if size == ALPHAARK_NATIVE_ECON_BYTES:
        return "alphaark_econ_v032_native_69tensor"
    if name.endswith(".bin") and size == 4380240:
        return "siracusa_ops15_econ_bin"
    if name == "cur" and size > 6000000:
        return "alphaark_cond_econ_bin"
    return f"binary_{size}B"


def load_manifest(manifest_path: Path = DEFAULT_MANIFEST) -> dict[str, Any]:
    return json.loads(manifest_path.read_text(encoding="utf-8"))


def download_verified(
    url: str,
    dest: Path,
    *,
    expected_sha256: str = "",
    expected_md5: str = "",
    proxy: str | None = None,
    force: bool = False,
) -> dict[str, Any]:
    """原子下载云端权重并校验哈希；已存在且校验通过则直接复用。"""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.is_file() and not force:
        cur_sha = file_hash(dest, "sha256")
        cur_md5 = file_hash(dest, "md5")
        sha_ok = (not expected_sha256) or (cur_sha == expected_sha256.lower())
        md5_ok = (not expected_md5) or (cur_md5 == expected_md5.lower())
        if sha_ok and md5_ok:
            return {
                "status": "cached_verified",
                "size_bytes": dest.stat().st_size,
                "sha256": cur_sha,
                "md5": cur_md5,
                "format": sniff_binary_format(dest),
            }

    handlers = []
    if proxy:
        handlers.append(urllib.request.ProxyHandler({"http": proxy, "https": proxy}))
    opener = urllib.request.build_opener(*handlers)
    req = urllib.request.Request(url, headers={"User-Agent": "arknights-stronghold-models-bridge/1.0"})

    tmp = dest.with_suffix(dest.suffix + ".part")
    if tmp.exists():
        tmp.unlink()
    try:
        with opener.open(req, timeout=120) as resp, tmp.open("wb") as out:
            while chunk := resp.read(256 * 1024):
                out.write(chunk)
        got_sha = file_hash(tmp, "sha256")
        got_md5 = file_hash(tmp, "md5")
        if expected_sha256 and got_sha != expected_sha256.lower():
            raise ValueError(
                f"SHA-256 校验失败 ({dest.name}): 期望 {expected_sha256.lower()} 实际 {got_sha}"
            )
        if expected_md5 and got_md5 != expected_md5.lower():
            raise ValueError(
                f"MD5 校验失败 ({dest.name}): 期望 {expected_md5.lower()} 实际 {got_md5}"
            )
        tmp.replace(dest)
    except Exception:
        if tmp.exists():
            tmp.unlink()
        raise

    return {
        "status": "downloaded_verified",
        "size_bytes": dest.stat().st_size,
        "sha256": got_sha,
        "md5": got_md5,
        "format": sniff_binary_format(dest),
    }


def safe_extract_targz(archive_path: Path, out_dir: Path) -> list[str]:
    """安全解压 .tar.gz（阻止路径穿越和外部链接）。"""
    out_dir.mkdir(parents=True, exist_ok=True)
    root_resolved = out_dir.resolve()
    extracted: list[str] = []
    with tarfile.open(archive_path, "r:gz") as tf:
        for member in tf.getmembers():
            if member.issym() or member.islnk():
                continue
            rel = safe_relpath(member.name)
            target = (out_dir / rel).resolve()
            if not target.is_relative_to(root_resolved):
                raise ValueError(f"压缩包存在越界路径: {member.name}")
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
            elif member.isfile():
                target.parent.mkdir(parents=True, exist_ok=True)
                src = tf.extractfile(member)
                if src is not None:
                    with src, target.open("wb") as dst:
                        shutil.copyfileobj(src, dst)
                    extracted.append(rel.as_posix())
    return extracted


def install_pack(
    pack: dict[str, Any],
    models_dir: Path,
    *,
    proxy: str | None = None,
    allow_unlicensed: bool = False,
    force: bool = False,
) -> dict[str, Any]:
    """下载单个云端权重包到本地目录并生成标准化 bridge_config.json。"""
    pack_id = pack["pack_id"]
    if not pack.get("auto_download_default", True) and not allow_unlicensed:
        return {
            "pack_id": pack_id,
            "status": "skipped_unlicensed",
            "reason": "原仓库未声明开源许可证，默认跳过；如需本地测试请显式传 --allow-unlicensed",
        }

    pack_dir = (models_dir / pack_id).resolve()
    pack_dir.mkdir(parents=True, exist_ok=True)

    file_records: list[dict[str, Any]] = []
    extracted_files: list[str] = []

    for fspec in pack.get("files", []):
        rel = safe_relpath(fspec["local_relpath"])
        dest = pack_dir / rel
        info = download_verified(
            fspec["url"],
            dest,
            expected_sha256=fspec.get("sha256", ""),
            expected_md5=fspec.get("md5", ""),
            proxy=proxy,
            force=force,
        )
        file_records.append(
            {
                "role": fspec.get("role", ""),
                "local_relpath": rel.as_posix(),
                "local_abspath": str(dest),
                "url": fspec["url"],
                "expected_sha256": fspec.get("sha256", ""),
                "expected_md5": fspec.get("md5", ""),
                **info,
            }
        )
        if fspec.get("auto_extract") and dest.name.endswith(".tar.gz"):
            extracted_files = safe_extract_targz(dest, pack_dir / "extracted")

    bridge_cfg = {
        "schema": 1,
        "pack_id": pack_id,
        "name": pack["name"],
        "source_repo": pack["source_repo"],
        "source_url": pack["source_url"],
        "release_tag": pack.get("release_tag", ""),
        "integration_mode": pack["integration_mode"],
        "code_license": pack.get("code_license", ""),
        "weights_license": pack.get("weights_license", ""),
        "game_version": pack.get("game_version", ""),
        "runtime_notes": pack.get("runtime_notes", ""),
        "local_dir": str(pack_dir),
        "installed_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "files": file_records,
        "extracted_files": extracted_files,
        "alphaark_mount": pack.get("alphaark_mount"),
        "onnx_spec": pack.get("onnx_spec"),
        "custom_runtime": pack.get("custom_runtime"),
    }
    cfg_path = pack_dir / "bridge_config.json"
    cfg_path.write_text(json.dumps(bridge_cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {
        "pack_id": pack_id,
        "status": "installed",
        "local_dir": str(pack_dir),
        "file_count": len(file_records),
        "bridge_config": str(cfg_path),
    }


def mount_alphaark_pack(
    pack_id: str,
    models_dir: Path,
    base_dir: Path,
    *,
    run_handshake: bool = True,
) -> dict[str, Any]:
    """将 alphaark_native_compat 云端权重与本机 alphaark_cpu.exe 组装成独立可运行目录。

    只读复制 base_dir 的推理引擎与公共数据，绝不修改 base_dir 任何原文件。
    """
    pack_dir = (models_dir / pack_id).resolve()
    cfg_path = pack_dir / "bridge_config.json"
    if not cfg_path.is_file():
        raise FileNotFoundError(f"未找到 {cfg_path}，请先执行 install {pack_id}")
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    if cfg.get("integration_mode") != "alphaark_native_compat":
        raise ValueError(
            f"{pack_id} 的接入模式为 {cfg.get('integration_mode')}，并非 AlphaArk 原生 69 张量同构格式，禁止强行挂载到 alphaark_cpu.exe"
        )

    mount_spec = cfg.get("alphaark_mount") or {}
    econ_src = pack_dir / safe_relpath(mount_spec["econ_file"])
    econ_json_src = pack_dir / safe_relpath(mount_spec["econ_meta_file"])
    place_src = pack_dir / safe_relpath(mount_spec["placement_file"])

    expected_bytes = int(mount_spec.get("expected_econ_bytes") or ALPHAARK_NATIVE_ECON_BYTES)
    if econ_src.stat().st_size != expected_bytes:
        raise ValueError(
            f"经济权重尺寸不符：{econ_src.stat().st_size} B != 期望 {expected_bytes} B"
        )

    base_resolved = base_dir.resolve()
    engine_exe = base_resolved / "alphaark_cpu.exe"
    if not engine_exe.is_file():
        raise FileNotFoundError(f"基准目录缺少 alphaark_cpu.exe: {base_resolved}")

    mount_dir = (models_dir / "_mounted_alphaark" / pack_id).resolve()
    mount_dir.mkdir(parents=True, exist_ok=True)

    # 1. 只读复制基准目录中的引擎、评分器、静态表与数据目录（不含旧权重与旧 manifest）
    copy_files = [
        "alphaark_cpu.exe",
        "placement-scorer-v0.1.0.bin",
        "tables_v3_1_1.json",
        "diy_v3_1_1.json",
        "LICENSE",
        "NOTICE.md",
    ]
    for name in copy_files:
        src = base_resolved / name
        if src.is_file():
            shutil.copy2(src, mount_dir / name)

    for sub in ("data", "training"):
        src_sub = base_resolved / sub
        dst_sub = mount_dir / sub
        if src_sub.is_dir():
            if dst_sub.exists():
                shutil.rmtree(dst_sub)
            shutil.copytree(src_sub, dst_sub)

    # 2. 放入云端校验过的经济权重与摆位权重
    shutil.copy2(econ_src, mount_dir / "econ-v0.3.2")
    shutil.copy2(econ_json_src, mount_dir / "econ-v0.3.2.json")
    shutil.copy2(place_src, mount_dir / "placement-v0.2.0.genrs")

    # 3. 计算全量 SHA-256 并生成兼容本地规范的 manifest.json
    sha_map: dict[str, str] = {}
    for p in sorted(mount_dir.rglob("*")):
        if p.is_file() and p.name != "manifest.json":
            rel = p.relative_to(mount_dir).as_posix()
            sha_map[rel] = file_hash(p, "sha256")

    manifest_obj = {
        "api": 1,
        "variant": f"community_{pack_id}",
        "source_repo": cfg["source_repo"],
        "release_tag": cfg["release_tag"],
        "mounted_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sha256": sha_map,
    }
    (mount_dir / "manifest.json").write_text(
        json.dumps(manifest_obj, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    # 4. 可选：拉起 alphaark_cpu.exe 执行真实 JSON-lines 协议握手验证
    handshake_result: dict[str, Any] = {"checked": False}
    if run_handshake and os.name == "nt" and platform.machine().lower() in {"amd64", "x86_64"}:
        proc = subprocess.Popen(
            [str(mount_dir / "alphaark_cpu.exe")],
            cwd=mount_dir,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        try:
            assert proc.stdin is not None and proc.stdout is not None
            proc.stdin.write(b'{"api":1,"op":"status"}\n')
            proc.stdin.flush()
            line = proc.stdout.readline()
            reply = json.loads(line.decode("utf-8"))
            if reply.get("api") != 1 or reply.get("error") or not isinstance(reply.get("result"), dict):
                raise RuntimeError(f"alphaark_cpu.exe 握手异常: {reply}")
            handshake_result = {"checked": True, "ok": True, "reply": reply["result"]}
        finally:
            try:
                if proc.stdin:
                    proc.stdin.close()
            except OSError:
                pass
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=3)

    cfg["mounted_alphaark"] = {
        "mount_dir": str(mount_dir),
        "manifest_path": str(mount_dir / "manifest.json"),
        "base_dir_used": str(base_resolved),
        "file_count": len(sha_map),
        "handshake": handshake_result,
    }
    cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return cfg["mounted_alphaark"]


def verify_onnx_pack(pack_id: str, models_dir: Path) -> dict[str, Any]:
    """校验 ONNX 视觉分类模型（如商店卡面识别）并生成 MaaFramework 合并片段。"""
    pack_dir = (models_dir / pack_id).resolve()
    cfg_path = pack_dir / "bridge_config.json"
    if not cfg_path.is_file():
        raise FileNotFoundError(f"未找到 {cfg_path}，请先执行 install {pack_id}")
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    spec = cfg.get("onnx_spec") or {}
    model_path = pack_dir / safe_relpath(spec["model_relpath"])
    if not model_path.is_file():
        raise FileNotFoundError(f"缺少 ONNX 文件: {model_path}")

    result: dict[str, Any] = {
        "model_path": str(model_path),
        "sha256": file_hash(model_path, "sha256"),
        "size_bytes": model_path.stat().st_size,
        "runtime_check": "skipped_no_onnxruntime",
    }
    try:
        import numpy as np  # type: ignore
        import onnxruntime as ort  # type: ignore

        sess = ort.InferenceSession(str(model_path), providers=["CPUExecutionProvider"])
        inp = sess.get_inputs()[0]
        out = sess.get_outputs()[0]
        dummy = np.zeros(spec["input_shape"], dtype=np.float32)
        pred = sess.run([out.name], {inp.name: dummy})[0]
        if list(pred.shape) != list(spec["output_shape"]):
            raise ValueError(f"输出维度不符: 期望 {spec['output_shape']} 实际 {list(pred.shape)}")
        if bool(np.isnan(pred).any()):
            raise ValueError("ONNX 虚拟推理输出包含 NaN")
        result["runtime_check"] = "passed_cpu_inference"
        result["input_tensor"] = {"name": inp.name, "shape": list(spec["input_shape"])}
        result["output_tensor"] = {"name": out.name, "shape": list(pred.shape)}
    except ImportError:
        result["runtime_check"] = "skipped_no_onnxruntime"

    cfg["onnx_verified"] = result
    cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result


def export_registry(models_dir: Path, manifest_path: Path = DEFAULT_MANIFEST) -> dict[str, Any]:
    """汇总所有已落盘社区权重，输出统一机读 local_registry.json 与说明文档。"""
    models_dir = models_dir.resolve()
    models_dir.mkdir(parents=True, exist_ok=True)
    manifest = load_manifest(manifest_path)

    installed_packs: dict[str, Any] = {}
    for p in manifest.get("packs", []):
        pid = p["pack_id"]
        cfg_file = models_dir / pid / "bridge_config.json"
        if cfg_file.is_file():
            installed_packs[pid] = json.loads(cfg_file.read_text(encoding="utf-8"))

    registry = {
        "schema": 1,
        "exported_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "models_dir": str(models_dir),
        "manifest_pack_count": len(manifest.get("packs", [])),
        "installed_pack_count": len(installed_packs),
        "packs": installed_packs,
    }
    reg_path = models_dir / "local_registry.json"
    reg_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # 同步输出简洁可读的本地接入清单
    lines = [
        "# 本地已接入卫戍协议社区权重总览",
        "",
        f"> 更新时间：`{registry['exported_at_utc']}` · 本地目录：`{models_dir}` · 已落盘权重包：**{len(installed_packs)} / {len(manifest.get('packs', []))}**",
        "",
        "| 模型包 ID | 来源仓库 | 接入模式 | 许可证 | 本地校验与挂载状态 |",
        "|---|---|---|---|---|",
    ]
    for pid, info in installed_packs.items():
        state_bits = [f"{len(info.get('files', []))} 文件已校验"]
        ma = info.get("mounted_alphaark") or {}
        if (ma.get("handshake") or {}).get("ok"):
            state_bits.append("AlphaArk 进程握手通过")
        ov = info.get("onnx_verified") or {}
        if ov.get("runtime_check") == "passed_cpu_inference":
            state_bits.append("ONNX CPU 推理自检通过")
        if info.get("extracted_files"):
            state_bits.append(f"已安全解压 {len(info['extracted_files'])} 文件")
        lines.append(
            f"| `{pid}` | [{info['source_repo']}]({info['source_url']}) | `{info['integration_mode']}` | {info['weights_license']} | {' · '.join(state_bits)} |"
        )
    lines.extend([
        "",
        "## Python 代码两行本地接入示例",
        "",
        "```python",
        "from community.local_bridge import load_local_registry, open_alphaark_session",
        f'reg = load_local_registry(r"{models_dir}")',
        'print(list(reg["packs"].keys()))',
        f'with open_alphaark_session("archettto_alphaark_v032", r"{models_dir}") as rt:',
        '    print(rt.request("status"))',
        "```",
        "",
    ])
    md_text = "\n".join(lines).replace("~", "–")
    (models_dir / "LOCAL_MODELS_README.md").write_text(md_text, encoding="utf-8")
    return registry


def load_local_registry(models_dir: str | Path = DEFAULT_MODELS_DIR) -> dict[str, Any]:
    """供外部 Python 脚本直接导入：读取本地已接入模型注册表。"""
    reg_path = Path(models_dir).resolve() / "local_registry.json"
    if not reg_path.is_file():
        raise FileNotFoundError(f"未找到本地注册表 {reg_path}，请先运行 local_bridge.py sync-all 或 export-registry")
    return json.loads(reg_path.read_text(encoding="utf-8"))


def get_local_pack(pack_id: str, models_dir: str | Path = DEFAULT_MODELS_DIR) -> dict[str, Any]:
    """按 pack_id 获取本地已校验权重包的完整路径与适配配置。"""
    reg = load_local_registry(models_dir)
    if pack_id not in reg.get("packs", {}):
        raise KeyError(f"本地尚未安装模型包 {pack_id}")
    return reg["packs"][pack_id]


class _LocalAlphaArkSession:
    """与本地 AlphaArk 原生挂载目录通信的轻量 JSON-lines 会话封装。"""

    def __init__(self, mount_dir: Path, timeout: float = 20.0):
        self.mount_dir = mount_dir
        self.timeout = timeout
        self._proc = subprocess.Popen(
            [str(mount_dir / "alphaark_cpu.exe")],
            cwd=mount_dir,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )

    def request(self, op: str, state: dict[str, Any] | None = None) -> dict[str, Any]:
        assert self._proc.stdin is not None and self._proc.stdout is not None
        payload = json.dumps({**(state or {}), "api": 1, "op": op}, ensure_ascii=False).encode("utf-8") + b"\n"
        self._proc.stdin.write(payload)
        self._proc.stdin.flush()
        line = self._proc.stdout.readline()
        if not line:
            raise BrokenPipeError("alphaark_cpu.exe 进程已提前退出")
        reply = json.loads(line.decode("utf-8"))
        if reply.get("error"):
            raise RuntimeError(f"AlphaArk 返回错误: {reply['error']}")
        return reply["result"]

    def close(self) -> None:
        if self._proc.poll() is None:
            try:
                if self._proc.stdin:
                    self._proc.stdin.close()
            except OSError:
                pass
            try:
                self._proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self._proc.kill()
                self._proc.wait(timeout=2)


@contextmanager
def open_alphaark_session(pack_id: str, models_dir: str | Path = DEFAULT_MODELS_DIR) -> Iterator[_LocalAlphaArkSession]:
    """打开已通过 mount-alphaark 组装好的本地推理会话。"""
    pack = get_local_pack(pack_id, models_dir)
    mount_info = pack.get("mounted_alphaark") or {}
    mount_dir = Path(mount_info.get("mount_dir") or "")
    if not (mount_dir / "alphaark_cpu.exe").is_file():
        raise FileNotFoundError(f"{pack_id} 尚未执行 mount-alphaark 组装，缺少 {mount_dir / 'alphaark_cpu.exe'}")
    sess = _LocalAlphaArkSession(mount_dir)
    try:
        yield sess
    finally:
        sess.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="卫戍协议云端权重 → 本地一键接入桥接器")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST, help="weights_manifest.json 路径")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list", help="查看全部云端权重包与本地安装状态")
    p_list.add_argument("--models-dir", type=Path, default=DEFAULT_MODELS_DIR)

    p_inst = sub.add_parser("install", help="下载并校验指定或全部云端权重包")
    p_inst.add_argument("pack_ids", nargs="*", help="指定一个或多个 pack_id")
    p_inst.add_argument("--all", action="store_true", help="安装清单中所有默认允许下载的模型包")
    p_inst.add_argument("--mode", default="", help="按接入模式批量安装（如 alphaark_native_compat / onnx_maa_classify）")
    p_inst.add_argument("--models-dir", type=Path, default=DEFAULT_MODELS_DIR)
    p_inst.add_argument("--proxy", default=None, help="显式 HTTP/HTTPS 代理，省略时自动读取系统代理")
    p_inst.add_argument("--allow-unlicensed", action="store_true", help="允许拉取原仓库未声明 LICENSE 的实验权重")
    p_inst.add_argument("--force", action="store_true", help="强制重新下载")

    p_mnt = sub.add_parser("mount-alphaark", help="将 AlphaArk 原生同构权重与本机引擎组装为可执行目录")
    p_mnt.add_argument("pack_id")
    p_mnt.add_argument("--base-dir", type=Path, required=True, help="本机已有含 alphaark_cpu.exe 与 data/ 的原版目录（只读复制）")
    p_mnt.add_argument("--models-dir", type=Path, default=DEFAULT_MODELS_DIR)
    p_mnt.add_argument("--no-handshake", action="store_true", help="跳过 alphaark_cpu.exe 进程握手测试")

    p_onnx = sub.add_parser("verify-onnx", help="校验 ONNX 模型并跑一次虚拟 CPU 推理自检")
    p_onnx.add_argument("pack_id")
    p_onnx.add_argument("--models-dir", type=Path, default=DEFAULT_MODELS_DIR)

    p_reg = sub.add_parser("export-registry", help="生成统一本地注册表 local_registry.json 与文档")
    p_reg.add_argument("--models-dir", type=Path, default=DEFAULT_MODELS_DIR)

    p_sync = sub.add_parser("sync-all", help="合并后一键全闭环：拉取校验 -> 组装 AlphaArk -> 校验 ONNX -> 导出注册表")
    p_sync.add_argument("--models-dir", type=Path, default=DEFAULT_MODELS_DIR)
    p_sync.add_argument("--base-alphaark-dir", type=Path, default=None, help="可选：用于自动组装原生同构权重并握手的本机 AlphaArk 基准目录")
    p_sync.add_argument("--proxy", default=None)
    p_sync.add_argument("--allow-unlicensed", action="store_true")
    p_sync.add_argument("--force", action="store_true")

    args = parser.parse_args(argv)
    manifest = load_manifest(args.manifest)
    packs = manifest.get("packs", [])
    by_id = {p["pack_id"]: p for p in packs}

    if args.cmd == "list":
        models_dir = args.models_dir.resolve()
        for p in packs:
            pid = p["pack_id"]
            cfg_file = models_dir / pid / "bridge_config.json"
            state = "已本地接入" if cfg_file.is_file() else ("待拉取" if p.get("auto_download_default", True) else "未声明许可·默认跳过")
            print(f"- {pid:36s} | {p['integration_mode']:28s} | {state:14s} | {p['name']}")
        return 0

    if args.cmd == "install":
        proxy = detect_proxy(args.proxy)
        selected: list[dict[str, Any]] = []
        if args.all:
            selected = list(packs)
        elif args.mode:
            selected = [p for p in packs if p.get("integration_mode") == args.mode]
        else:
            for pid in args.pack_ids:
                if pid not in by_id:
                    parser.error(f"未知 pack_id: {pid}")
                selected.append(by_id[pid])
        if not selected:
            parser.error("请指定 pack_id、--all 或 --mode")
        results = []
        for p in selected:
            print(f"[拉取] {p['pack_id']} ({p['source_repo']}) ...", flush=True)
            res = install_pack(
                p,
                args.models_dir,
                proxy=proxy,
                allow_unlicensed=args.allow_unlicensed,
                force=args.force,
            )
            results.append(res)
            print(f"  -> {res['status']}", flush=True)
        export_registry(args.models_dir, args.manifest)
        print(json.dumps(results, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "mount-alphaark":
        res = mount_alphaark_pack(
            args.pack_id,
            args.models_dir,
            args.base_dir,
            run_handshake=not args.no_handshake,
        )
        export_registry(args.models_dir, args.manifest)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "verify-onnx":
        res = verify_onnx_pack(args.pack_id, args.models_dir)
        export_registry(args.models_dir, args.manifest)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "export-registry":
        reg = export_registry(args.models_dir, args.manifest)
        print(f"已导出本地注册表: {args.models_dir.resolve() / 'local_registry.json'}（已接入 {reg['installed_pack_count']} 个包）")
        return 0

    if args.cmd == "sync-all":
        proxy = detect_proxy(args.proxy)
        summary: dict[str, Any] = {"proxy": proxy, "installed": [], "mounted_alphaark": [], "verified_onnx": [], "errors": []}
        for p in packs:
            pid = p["pack_id"]
            try:
                print(f"[同步] {pid} ...", flush=True)
                r = install_pack(
                    p,
                    args.models_dir,
                    proxy=proxy,
                    allow_unlicensed=args.allow_unlicensed,
                    force=args.force,
                )
                summary["installed"].append(r)
                if r["status"] != "installed":
                    continue
                if p["integration_mode"] == "alphaark_native_compat" and args.base_alphaark_dir:
                    m = mount_alphaark_pack(pid, args.models_dir, args.base_alphaark_dir, run_handshake=True)
                    summary["mounted_alphaark"].append({"pack_id": pid, **m})
                elif p["integration_mode"] == "onnx_maa_classify":
                    v = verify_onnx_pack(pid, args.models_dir)
                    summary["verified_onnx"].append({"pack_id": pid, **v})
            except Exception as exc:
                summary["errors"].append({"pack_id": pid, "error": str(exc)})
                print(f"  [失败] {pid}: {exc}", flush=True)
        reg = export_registry(args.models_dir, args.manifest)
        summary["registry_path"] = str(args.models_dir.resolve() / "local_registry.json")
        summary["installed_pack_count"] = reg["installed_pack_count"]
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 1 if summary["errors"] else 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
