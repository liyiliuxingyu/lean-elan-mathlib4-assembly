# 同一个模块在 Windows 和 Linux 上的三份文件

以 Lean 4.39 工具链导出的 `Mathlib.Data.UInt` 为例，两个平台的索引都保留编号 `m007978`。文件夹前缀是 `modules/m0079/m007978`。在解压后的 `index.html` 输入模块名或编号，可以打开以下三种文件。

| 文件 | 用法 |
| --- | --- |
| `.s` | 规范的 Intel 汇编。复制一份后编辑，再用对应平台的汇编器生成新的目标文件。 |
| `.o` | Windows 使用 AMD64 COFF，Linux 使用 x86-64 ELF。链接时还需要相应的依赖。 |
| `.txt` | 阅读指令所在节、节内偏移、文件偏移、机器码、重定位和目标符号。 |

## 这些汇编从哪里来

对通用 Lean 模块，可以用官方前端生成 C，再由 C 编译器生成目标文件。项目里的手写汇编工具从受支持的目标文件还原 `.s`，并核对重新组装后的字节。另有[直接写目标文件的 UInt64 编译器](../../lean4/UINT64-COMPILER.md)，接受的 Lean 定义范围较窄。

两个流程都能得到汇编，起点和验证内容有差别。C 编译器可能优化掉源代码中的表达式，Lean 编译运行时代码时通常会擦除证明。恢复 `.s` 能核对目标文件，无法从中恢复任意 Lean 源码和证明项。证明检查情况见[声明检查报告](../v5/proofs.md)。

## 在 Windows 检查两个目标格式

解压 `LeanELF-Windows-x64.zip`。双击 `Win7-Test.cmd` 做离线自测，或把本项目导出的 Linux ELF 模块拖到 `Inspect-ELF.cmd`。使用命令行时，可把本目录和 [LeanInspect](../../windows/README.md) 解压目录加入当前会话的 PATH。在一个空文件夹里执行以下命令，分别用两个平台的目录替换示例路径。

```bat
lean-elf.exe --listing Linux\Module.o Linux.txt
lean-elf.exe --recover Linux\Module.o Linux.s
lean-elf.exe --check Linux.s Linux\Module.o
lean-elf.exe Linux.s Linux.o
fc /b Linux.o Linux\Module.o

lean-object.exe --listing Windows\Module.o Windows.txt
lean-object.exe Windows\Module.o Windows.s
lean-assemble.exe --check Windows.s Windows\Module.o
lean-assemble.exe Windows.s Windows.o
fc /b Windows.o Windows\Module.o
```

ELF 的 `--check` 会核对每一个字节。COFF 工具将时间戳规范为 0，普通 `--check` 可以忽略这个字段。这里的 COFF 样本本身已使用零时间戳，两次 `fc /b` 都应完全相同。工具要求输出使用新文件名。请只处理已知来源的项目导出物。

## 在 Linux 读 ELF

```sh
bin/lean-object --listing examples/Demo.o listing.txt
bin/lean-object --listing examples/Demo.o -
bin/lean-object examples/Demo.o Demo.s
bin/lean-assemble --check Demo.s examples/Demo.o
```

[样例清单](Demo-ELF.txt)中，第一个 `test` 位于节内偏移 0，文件偏移 0x40。读到文件偏移 0x4c 的 `lea` 时，可在 `Demo.s` 的副本里把 `4*rax` 改为 `2*rax`。本例重组后只改变文件偏移 0x4f 的一个字节，从 0x87 变为 0x47。原来的跳转和两个重定位项都保留。RELA 一栏显示原有的有符号十进制加数，例如引用 `worker@PLT` 的加数为 -4。

## 查找与提取

[原生提取器](EXTRACT.md)可以直接从一个 ZIP 中取出三个文件。下面的 Python 脚本也可交互选择模块，一次导出两个平台的六个文件。

把两个模块包放在同一个目录。可用 Python 3.12 从 ZIP 直接取出两个平台的六个文件，目标目录须是新路径。

```sh
python -B tests/export/pick_module.py packages --find m007978
python -B tests/export/pick_module.py packages --extract Mathlib.Data.UInt --out Compare
```

不加查询参数则进入交互选择。程序分别核对两个固定版本的 `INDEX.tsv` 与选中的六个 SHA-256。导出文件固定为 `Windows/Code.s`、`Windows/Module.o`、`Windows/Listing.txt` 以及对应的 `Linux/` 文件。每份包也可以独立解压，使用随包网页或 TSV 表查找，无需额外脚本。网页只读取内嵌索引。

## 从导出包重做目录

输入需要包含 `NATIVE.json`、`ASSEMBLY.json`、`MODULES.tsv`、`LICENSES/` 和规范的 `src/`。源码仓库不附带完整工具链和数 GB 的产物。在仓库根目录下运行下列命令，程序路径按本机解压位置填写。

```bat
python -B windows/elf_tools.py --out build\elf --zip build\LeanELF-Windows-x64.zip
python -B tests/export/elf_listing_check.py build\elf\LeanELF-Windows-x64\lean-elf.exe

python -B tests/export/module_catalog.py build LeanAsm-Windows-Complete-x64.zip LeanAsm-Modules-Windows-x64.zip LeanInspect\lean-object.exe LeanInspect\lean-assemble.exe --prefix LeanAsm/Lean-Rebuild/Modules/
python -B tests/export/module_catalog.py build LeanAsm-Linux-x64-PortableRecovery.zip LeanAsm-Modules-Linux-x64.zip build\elf\LeanELF-Windows-x64\lean-elf.exe
python -B tests/export/module_catalog.py check LeanAsm-Modules-Windows-x64.zip
python -B tests/export/module_catalog.py check LeanAsm-Modules-Linux-x64.zip
```

构建 Windows 工具需要 MinGW-w64 GNU as 和 ld，静态导入检查由 `windows/audit.py` 执行。也可在 Linux 用 `bin/lean-object bin/lean-assemble` 作为 Linux 模块包构建命令的最后两个参数。每个模块的命令行测试会启动三个子进程。大规模验证时建议使用本地固态盘作为 `--scratch` 指定的临时目录。把两份压缩包放到同一个解压目录时，预计需要约 29 GB 可用空间，另计压缩包和文件系统开销。

## 全部模块的核验范围

每个平台有 12,115 个库成员和 5 个独立程序。包括 8,803 个 Mathlib 模块、2,890 个 SDK 模块和 427 个依赖包模块。项目索引中有 5 个独立程序名，使用 `programs/` 下的名字。不能把表中行号直接当成目标文件编号。

| 逐模块合计 | Windows x64 | Linux x86-64 |
| --- | ---: | ---: |
| 模块 | 12,120 | 12,120 |
| 汇编源码字节 | 3,138,609,032 | 3,039,784,085 |
| 目标文件字节 | 995,065,429 | 1,085,340,712 |
| 清单字节 | 9,927,401,945 | 9,974,061,607 |
| 指令 | 83,353,896 | 84,051,520 |
| 重定位记录 | 16,308,189 | 15,058,036 |

本次批量测试在 Windows 主机以内存调用方式运行相同的手写汇编逻辑。COFF 入口在每次调用前清空节表，以重现单个程序启动时的状态。逐模块核对组装结果的原始摘要、反向恢复的源码和清单。独立的 [COFF](native_listing_check.py) 与 [ELF](elf_listing_check.py) 检查程序按目标文件的节、符号表和重定位记录复算清单，并逐行还原普通汇编。还用独立命令行复验了样例与 `Mathlib.Data.UInt`。Linux 交叉测试通过 GNU as 和 LLVM 两条构建路径。没有执行导入的目标文件。

| 平台 | INDEX.tsv 的 SHA-256 |
| --- | --- |
| Windows | `639b73427e316a57ee6f4dd80b9af489251fabb57e453248fbc0dd1b7bbf87ac` |
| Linux | `5153454f63a6c8d5e61c5654e825e302f4aa5df722c2fca3226b845be13506d0` |

`module_catalog.py check` 回读 ZIP 内部校验表和所有文件，检查文件数量、索引摘要及统计值。独立核对来源时还需使用可信版本的整包摘要或上面的索引摘要。
