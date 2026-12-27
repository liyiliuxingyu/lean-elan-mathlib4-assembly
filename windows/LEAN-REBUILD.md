# 从汇编重建 Windows 版 Lean

第 89 阶段的[独立包](LINK-SOURCES.md)包含 12,326 份汇编。用 `Link-Sources` 目录可识别这个版本，另有 `--check-inputs` 和 `--inputs` 命令。第 87 阶段的[手写汇编链接器](COFF-LINK.md)版本带有 `Plan/*.layout` 和 32 份预编译链接输入。第 85 阶段的整合包带有 `Plan/*.rsp` 和 LLVM 链接器。三个版本都支持以下基本操作。

在现代 64 位 Windows 上，把 `Lean-Rebuild-Windows-x64.zip` 解压到短的、可写的本地路径，例如 `E:\Lean-Rebuild`。如果已有[整合包](COMPLETE.md)，直接打开其中的 `Lean-Rebuild`。双击 [Build-Lean.cmd](Build-Lean.cmd)。等待最后的成功提示，再进入新建的 `Run-xxxxxxxx-xxxxxxxx` 目录。文件 [MATCH.txt 的写入逻辑](rebuild.s)只在所有请求的文件都匹配以后执行。

在新目录运行以下命令。第一条会显示 `4.39.0-nightly-2026-12-19`，提交 `d633083e56e123dccdbeb6ca4e392fa47ad54e5a`。第二条运行导入了 Mathlib 的示例，第一行应为 `65 65 true false false true`。

```powershell
.\lean.exe --version
.\Everything.exe 65 42 0
```

| 在 Lean-Rebuild 目录执行 | 作用 |
|---|---|
| `.\LeanRebuild.exe --check` | 核对控制文件、工具和许可，在内存中回编全部输入。无需创建输出目录。 |
| `.\LeanRebuild.exe --lean` | 新建目录，重建四个库、十二个目标文件和 `lean.exe`，核对 17 个摘要。 |
| `.\LeanRebuild.exe --all` | 生成全部九个程序，核对 25 个摘要。无参数时相同。 |
| `.\Build-Lean.cmd --batch` | 执行完整重建，结束后返回退出码，免按键。 |

只用来自可信渠道并核对过外部 SHA-256 的完整 ZIP。运行时保持输入目录不变。父目录最多 128 个 UTF-16 编码单元。独立包解压和第一次全量运行建议留出 10 GB 空间。失败时保留日志，忽略不完整的 Run 目录。重试会使用新目录。启动器不会覆盖之前的结果，也不会运行刚生成的 EXE。

## 生成了什么

| 目录或程序 | 来源和用途 |
|---|---|
| `Native` | [手写建库器](../tools/PACK.md)读取 12,120 份模块汇编，核对目标文件，生成带符号索引的 `libLeanAsm.a` 和五个程序入口。 |
| `Support` | 174 份规范化目标文件汇编。41 个内核、34 个运行时、92 个求解器成员组成三个库，另有 7 个独立对象。 |
| `lean.exe`、`LakeMain.exe` | 前端和 Lake。配套工具链按 `bin\lean.exe`、`bin\lake.exe` 的名字安装它们。 |
| `LeanChecker.exe`、`LeanExport.exe`、`LeanIR.exe`、`Leanc.exe` | 检查导出结果、导出声明、处理 IR 和调用外部 C 编译器。 |
| `Everything.exe`、`Solver.exe`、`ReplayModules.exe` | Mathlib 程序、增量求解器测试和上游内核证明复核。 |

## 第 85 阶段的 LLVM 参考版本

[手写 x64 驱动](rebuild.s)通过宽字符 Win32 API 定位自己的目录，建立独立的子进程环境。它核对 [固定输入](lean-rebuild.json)与九份链接计划，然后直接调用包中的 `lean-pack.exe` 和 LLVM `ld.lld.exe`。检查器将生成文件的 SHA-256 与[原先验证过的模块及程序](../tests/export/PACKED-WINDOWS.json)和[支持库](../tools/image-inputs.json)比较。开发测试会[从原报告重新推导 25 个参考值](../tests/export/lean_rebuild_check.py)。

运行重建不需要安装 Lean、Python、Clang、Rust 或 Git。输入没有预制的 `libLeanAsm.a` 或九个成品程序。包里带有 LLVM 链接器、启动对象、系统库和第三方依赖。规范化表示包含可还原的指令、数据字节、符号和重定位信息，来源包含上游 Lean、C++ 和其他语言。上游内核的复核与[手写汇编检查器](../tests/v5/proofs.md)分别计数。声明类型、证明体和导入关系需要相同版本的 `.olean` 配套文件。要编译新源码，用[整合包里的工具链](BUILDER.md)。只要测试 Windows 7 x64，用[便携包](README.md)的 `Win7-Test.cmd`。

## 开发者重新制作第 85 阶段参考包

在独立的工作副本操作。准备编译便携工具所用的 MinGW GNU as/ld、Python、[Windows 模块与运行时汇编包](../tools/RECOVERY.md)、[Lean-Builder](BUILDER.md) 和 [--shell 产生的 frontend.def](link_assembly.py)。按本地工作区调整路径。`--builder` 只取 LLVM 链接依赖和许可，`--packer` 应使用[此版清单](lean-rebuild.json)指定的程序，示例取自第 85 阶段的原版包。不要混用工具链版本。

```powershell
python -B windows/lean_rebuild.py --create ..\staging\Lean-Rebuild `
  --modules ..\assembly\LeanAsm-Windows-x64-PortableRecovery.zip `
  --support ..\assembly\Windows-Runtime-Images.zip `
  --builder ..\drop\Lean-Builder --exports ..\programs\shell\frontend.def `
  --packer ..\reference\Lean-Rebuild\bin\lean-pack.exe --zip ..\Lean-Rebuild-Windows-x64.zip
python -B tests/export/lean_rebuild_check.py --kit ..\staging\Lean-Rebuild
..\staging\Lean-Rebuild\Build-Lean.cmd --batch
$r = Get-ChildItem -Directory ..\staging\Lean-Rebuild\Run-* | Sort-Object LastWriteTime | Select-Object -Last 1
python -B tests/export/lean_rebuild_check.py --run $r.FullName
```

`--kit` 和 `windows/lean_rebuild.py --verify` 用于原始目录，在运行重建前执行。制作时还会核对两个输入 ZIP，核对所有汇编路径和内容汇总，读回最终 ZIP 并重算全部文件摘要。`--run` 用于核对输出，单独生成 Lean 时再加 `--lean-only`。更改输入版本时先重做参考导出、组装和链接，重新验收并更新对应清单。不要用待检查的输出替换参考值。
