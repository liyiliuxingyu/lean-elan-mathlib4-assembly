# 直接提取 Lean 模块的汇编、目标文件和指令清单

`lean-module` 是手写的 x86-64 汇编程序。运行时只需要工具本身和一个配套 ZIP。Windows 和 Linux 版都能处理两个平台的模块。先用随包提供的 `Example.zip` 做自测，再任选第 102 阶段的一个模块包。

## 先运行一个小例子

Windows x64 请先解压到可写目录，双击 `Win7-Test.cmd`。希望直接查看文件时，双击 `Extract-Demo.cmd`。在命令提示符中也可以运行以下命令。

```bat
lean-module.exe --find Example.zip mo.u
lean-module.exe --verify Example.zip Demo.Unit
lean-module.exe --verify-all Example.zip
lean-module.exe --extract Example.zip m000000 Demo
```

在 Linux x86-64 上进入解压目录，运行以下命令。自测脚本使用标准 shell、`cmp` 和 `mktemp`，提取器本身不需要 libc。

```sh
sha256sum -c SHA256SUMS
sh Test-Module.sh
./lean-module --extract Example.zip Demo.Unit Demo
```

小例子包含 7 条指令和 2 项重定位。新目录中，`Code.s` 可以编辑并重新汇编，`Listing.txt` 适合查看偏移量和机器码，`Module.o` 是原始目标文件。需要在 Windows 上编辑 ELF 时，可配合 `lean-elf.exe` 使用。三种文件均按字节写出。

## 从完整模块包提取

在 Windows 上用 `lean-module.exe`，在 Linux 上用 `./lean-module`。路径带空格时请加双引号。

```sh
./lean-module --find LeanAsm-Modules-Windows-x64.zip Mathlib.Data.UInt
./lean-module --verify LeanAsm-Modules-Linux-x64.zip m007978
./lean-module --extract LeanAsm-Modules-Windows-x64.zip Mathlib.Data.UInt WinUInt
./lean-module --extract LeanAsm-Modules-Linux-x64.zip m007978 LinuxUInt
```

查询结果用制表符分为四列，依次为模块名、编号、指令数和重定位数。`--find` 对名称或编号做子串查询，只对 ASCII 英文字母忽略大小写。`--verify` 和 `--extract` 精确匹配完整名称或编号，区分大小写。五个程序的编号就是程序名，例如 `Leanc`。没有匹配项、参数错误、输出目录已存在、输入损坏或读写失败均返回 1，成功返回 0。

## 用一个命令核对包内所有文件

```bat
lean-module.exe --verify-all LeanAsm-Modules-Windows-x64.zip
lean-module.exe --verify-all LeanAsm-Modules-Linux-x64.zip
```

Linux 用 `./lean-module` 替换程序名。每个模块包包含 12,120 组三件套和 23 个附加文件，共 36,383 个文件。程序读完整个包，解压后的数据约 14 GB，只在内存中处理，运行可能需要几分钟。成功时输出 `MATCH - all 36383 files verified (SHA-256).` 并返回 0。随包示例有 4 个文件。

[共用的核验代码](../../lean4/module-audit.inc)先比对 `SHA256SUMS.txt` 和程序内固定的 SHA-256，再检查清单中的每一个文件。示例只有四项，清单直接编入程序。目录只扫描一次，按完整文件名比较同一散列桶中的各项。所有成员复用同一个 64 MiB 解压缓冲区。此操作不写文件，不执行其中的任何代码。

文件内容全部通过校验时，压缩级别、ZIP 内记录顺序等仍可能不同。需要核对 ZIP 本身是否逐字节相同时，再使用发布目录中的 `SHA256SUMS.txt`。新导出的包如果更新了清单或索引，需要独立复核后更新程序中的固定值。

## 验证范围

- 支持第 102 阶段随项目发布的两个原始 ZIP 和随工具提供的示例。文件名、目录记录、压缩方式与数据描述符必须符合该导出格式。普通 ZIP 和重新压缩的模块包可能无法使用。
- `--find` 检查目录结构和索引的固定 SHA-256。`--verify` 额外核对选定的三个成员，逐项验证解压大小、CRC-32 和索引中记录的 SHA-256。未选中的文件可用 `--verify-all` 一并核对。
- 两个完整索引各含 12,120 行数据。文件内的偏移使用无符号数，支持本项目 Windows 包尾部大于 2 GiB 的偏移及相应 ZIP64 扩展。输入总长上限为 4 GiB 减 1 字节，目录上限 8 MiB，每个成员压缩后上限 16 MiB，解压上限 64 MiB。
- 提取器只写入预先指定的三个文件名。三个成员全部验证成功后才新建输出目录。请使用自己控制的可写目录。若磁盘写入中断，请换一个新目录重试。提取过程中不会加载或执行目标文件。
- Windows 目标为 x64，PE 子系统版本为 6.1，静态检查列在 `Win7-PE.txt`。Windows 7 实机测试仍待完成。

## 在源码仓库复现

使用 Python 3.12 和对应的 GNU binutils。Windows 使用 MinGW-w64 版本。已有输出请改用新路径。

```bat
python -B windows/module_tools.py --out build\reader --zip build\LeanModule-Windows-x64.zip
build\reader\LeanModule-Windows-x64\Win7-Test.cmd --batch
python -B tests/export/module_check.py build\reader\LeanModule-Windows-x64\lean-module.exe
```

```sh
sh linux/build-module.sh
python3 -B tests/export/module_check.py build/linux-module/lean-module
python3 -B linux/module_package.py build/linux-module/lean-module build/LeanModule-Linux-x64.tar.gz
```

要核对两个模块包中的搜索和提取结果，在 `module_check.py` 命令末尾追加 `--catalogs 目录`。再追加 `--complete` 可对两个包各做一次完整内容校验。程序会按 Python 的 ZIP 解码结果比较两个平台的全部搜索行，并在每个平台各做 5 次提取，包括名称和编号指向同一模块的情况。默认的小例子测试有 133 次命令调用。52 个损坏输入分别送到 `--extract` 和 `--verify-all`，另有重新排列目录记录的正例。边界测试包括压缩数据截断、重复记录、校验和不符、改写成员后重新计算 CRC 以及已有目录保护。
