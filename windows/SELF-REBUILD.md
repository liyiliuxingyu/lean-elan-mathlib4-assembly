# 从 Intel 汇编重新构建 Windows 工具

## 先验证一份目标文件

完整解压可信的 `LeanAsm-Self-Rebuild.zip`。进到 `LeanAsm-Self-Rebuild`，在命令提示符执行以下命令。文件名必须空闲。

```bat
bin\lean-assemble.exe Sources\lean4-core-check.s core.o
bin\lean-object.exe --image core.o recovered.s
fc.exe /b Sources\lean4-core-check.s recovered.s
```

打开 `Sources\lean4-core-check.s` 可查看内核代码。每条指令前的数字是文件偏移，`# fixup` 注释说明链接时还要修改的位置。用 `bin\lean-assemble.exe --check recovered.s core.o` 比较整个 COFF 文件。已知目标文件的 SHA-256 时，可用 `--expect` 加上 64 位小写十六进制摘要、输入名、新输出名。程序先在内存中组装和核对摘要，成功后才创建文件。

双击 `Win7-Test.cmd` 可以一次重组全部 160 个目标文件，包括汇编器自身的代码、Lean 内核、Elan、Mathlib 工具和测试。核对目标文件的 SHA-256 后，脚本再次提取汇编，逐字节比较。每轮创建新目录并写入 `Build.log`，全部通过才写入 `MATCH.txt`。这个步骤不需要 Python、GNU as、Lean 或网络。包里不附原始目标文件。请先对照独立的发布摘要检查整个 ZIP，包内清单用于检查传输和重组结果。

## 开发机复现从目标文件到程序的过程

以下命令在仓库根目录执行，需要 Python 3.10+ 和 MinGW-w64 x64 的 GNU binutils。先按 [Windows 构建说明](README.md)配置环境。每次实验使用新目录。第一步从原始手写汇编构建，第二步提取并核对这批目标文件的汇编。

```bat
python -B windows/build.py --tests --jobs 2 --out build/reference
python -B windows/tool_images.py --build build/reference --scratch build --out build/LeanAsm-Self-Rebuild.zip
python -m zipfile -e build/LeanAsm-Self-Rebuild.zip build/self
```

用同一套 GNU ld 和导入库链接。第二次构建从包内的 160 个 `.s` 开始。它使用包内的 `lean-assemble.exe`，无需 GNU as、nm、objcopy 以及 `ld -r`。最后一步覆盖独立程序的行为测试。

```bat
set "KIT=build/self/LeanAsm-Self-Rebuild"
python -B tests/export/self_archive_check.py build/reference/bin/lean-object.exe build/reference/bin/lean-assemble.exe %KIT% --objects build/reference/obj
python -B windows/build.py --tests --jobs 2 --out build/relinked --from-images %KIT%
python -B windows/check.py --out build/relinked
```

`OBJECTS.tsv` 记录 160 个目标文件和对应汇编的大小、摘要、行数。`PROGRAMS.txt` 记录 37 个程序和 7 个 Elan 别名的完整摘要。构建脚本会校验程序，换用不同版本的链接器或导入库可能改变字节。本次基准使用 GNU ld 2.47.20260726。四份中间目标文件也从汇编恢复，其中有两份已做私有符号改名。此实验没有用项目自己的工具从头执行可重定位链接和符号改名。

## 边界和回归测试

- `.image64 COFF` 保留精确文件布局。代码段用 Intel 指令表示，头、数据、重定位、符号表与填充以原始字节保留。这个格式供项目汇编器读写，无法直接交给 GNU as。修改代码须保持同一布局。扩展和重排函数请编辑仓库中的原始汇编。
- 新增字符串操作、`leave`、内存 `pop`，以及用 `{noimm8s}` 保留小立即数的宽编码。编译器生成跳转时才填位移，七个不完整的跳转头移到了只读数据。对上一版的三个文件只在整份 SHA-256 和位置都匹配时允许相应内联数据。
- `lean4-nat-arith-test.o` 的数据节有 113,005 条重定位。读取器按 [PE/COFF 规范](https://learn.microsoft.com/en-us/windows/win32/debug/pe-format#section-flags)识别扩展计数，检查标记、大小、边界、目标符号和修补位置。当前扩展计数仅用于受支持的非执行数据节和 64 位地址重定位。
- [指令测试](../tests/export/self_image_check.py)覆盖 48 条指令样例、可编辑立即数、三组大表、损坏输入与禁止覆盖。Windows 下的 `windows/check.py` 会运行该测试。加 `--gas as` 可用支持相应指令的 GNU as 独立核对机器码。
- [整包测试](../tests/export/self_archive_check.py)在 Windows 或 Linux 中以本平台程序处理相同的 160 份汇编。可用 `--previous` 指定固定的第 114 阶段 GNU 构建的 `obj` 目录，还会检查旧版三个特殊文件的时间戳变动能否被双向拒绝。
- 便携程序按 Windows 7 x64 的 PE 版本和导入表做静态检查。请在目标系统上运行包内自测。开发用的 Python、GNU 工具和完整上游 SDK 不在这一兼容性承诺内。
