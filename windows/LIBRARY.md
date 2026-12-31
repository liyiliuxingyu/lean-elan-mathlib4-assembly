# 第 148 阶段 · 从汇编重建链接库

第 147 阶段已能从汇编重建模块和运行时。它还依赖 32 份包含旧格式成员的链接输入。现在 Windows 和 Linux 上的 `lean-library` 都能从新的文本重新组装这 32 份输入。输出始终对应指定的 Windows AMD64 工具链。

## 离线使用

- `LeanAsm-Libraries.zip` 是跨平台自测包。在可写目录完整解压，Windows x64 运行 [Win7-Test.cmd](../tests/libraries/Win7-Test.cmd)，Linux x86-64 运行 [sh Linux.sh](../tests/libraries/Linux.sh)。每次写入新的 Libraries-* 目录。Report.txt 记录四项验收。Windows 端生成五个 PE 和三个 ELF，Linux 端生成三个 ELF。两端各用两个起始程序。
- `LeanAsm-Library-Members.zip` 便于查汇编。解压后用现代浏览器打开 Index.html。可搜索成员、DLL 导入、预览片段与摘要。Members 下的编号对应 MEMBERS.tsv 的数据行，从 1 开始。重复的同名成员各有独立文件。原始偏移采用库内字节偏移，单个启动对象从 0 开始。
- `LeanAsm-Library-Windows-x64.zip` 用于现代 Windows x64。解压后留出约 22 GB 空间。双击 Build.cmd 或运行 `Build.cmd --batch`。在 Boot-* 的 MATCH.txt 检查五行 PASS。可用 `--tools` 只做两代工具，`--check` 再检查输入。详细步骤见[包内说明](Bootstrap-Library.txt)。

运行程序之前，请先从[验收表](../tests/libraries/results.json)核对压缩包的 SHA-256。三个离线包由源码和指定输入在本地生成。Git 仓库只存源码、验收记录和清单。请保留附件里的许可证。不要从不可信的来源加载或执行二进制文件。

Windows 7 SP1 x64 目前仅有跨平台自测包的静态证据。两个起始程序与五个重建的 PE 通过 6.1 版本、导入项和映像标志检查。需在目标机运行自测并保存 Report.txt 和返回码。完整 Lean、Lake 和 Elan 需要现代 Windows。Linux 端已在无磁盘、无网络的 QEMU x86-64 环境重建并逐文件对照。

## 原始字节怎样回来

```text
.library UNIT 00000000
.member 000015ed 000054a1 crt2.o
.reloc64 COFF
```

这里是文件前缀。后面的对象正文共 0x54a1 字节，组装后为 0x15ed 字节。正文里有以下片段。

```text
00000367	call	0	# fixup 00000368 REL32 __tmainCRTStartup
00000675	.reloc 00000001 0000000c 00000036 REL32	# __tmainCRTStartup
```

指令的四字节位移在目标文件里仍为零。第二行来自重定位表，列出节编号、节内偏移、符号编号和类型。代码节从 0x35c 开始，0x35c 加 0xc 就是 0x368。成员正文结束后还有归档的 `.end`。只抄下 `call 0` 会丢掉链接目标。

| 输入 | 数量 | 本阶段检查 |
| --- | ---: | --- |
| 含指令的对象 | 3,041 | 逐指令回装，保留原位置和重定位 |
| 数据对象 | 589 | 与代码对象共用 .reloc64 COFF，检查非代码重定位 |
| DLL 短导入 | 10,371 | 保留 .import 的提示值、类型、符号、DLL 和可选别名 |
| 重定位 | 374,868 | 代码 234,639 条，其他 140,229 条 |

32 份输入含 28 个 COFF 库、一个 GNU 库和三个独立启动对象。组装得到 66,062,337 字节。最大的 ICU 数据成员有 33,107,590 字节，超过原工具的 16 MiB 限制。新工具上限为对象 32 MiB、单成员文本 96 MiB、整库文本 128 MiB。普通 lean-reloc 保留原上限。

## 从源码复验

从仓库根目录运行。生成目录和输出文件必须是新路径。Windows 使用 GNU binutils 和 Python 3.11 或更高版本。可加 `--tools` 指定第 141 阶段的 Windows 工具目录进行独立回装。

```powershell
python -B windows/build_reloc.py --library --out library-win
python -B tests/libraries/check_library.py library-win/lean-library.exe
```

```sh
make -C linux test-library
build/lean4/lean-library --help
```

`dump INPUT.o NEW.s`、`build INPUT.s NEW.o` 和 `check INPUT.o INPUT.s` 处理单个 .reloc64 成员。短导入由 `archive SIZE8 SHA256 INPUT.s NEW.a` 随库处理。SIZE8 是八位小写十六进制字节数，第二项是原始文件的 SHA-256。在自测包的 Libraries.txt 找到输入对应的两项值。目标已存在、规范文本不符、摘要不符均应失败。

### 重做完整包

先按[第 147 阶段说明](../tools/REPACK.md)产生旧 Windows 目录。用旧驱动的 `--inputs` 导出 32 份二进制到新的 Run-*。下例 Raw 指向该目录，OldSources 指向旧驱动的 Link-Sources。OldKit 指向解压后的 LeanAsm-Repack。产物的清单与 [link-reloc.json](link-reloc.json) 逐项对照。

```powershell
python -B windows/link_reloc.py --inputs Raw --previous OldSources --tool library-win/lean-library.exe --out Library --jobs 4
python -B windows/bootstrap_library.py --old OldKit --libraries Library --engine library-win --out LeanAsm-Library
python -B tools/repack_zip.py --library LeanAsm-Library LeanAsm-Library-Windows-x64.zip
python -B tools/library_index.py --library Library --licenses OldKit/Inputs/Lean-Rebuild/LICENSES --output LeanAsm-Library-Members.zip
```

制作跨平台包时，Tools 下的 Windows 和 Linux 两个子目录包含[工具清单](../tests/libraries/tools.json)规定的起始程序和基础 .s。从第 147 阶段的跨平台样本中分别复制 Windows、Linux 下的起始程序，再把 Sources/Windows 和 Sources/Linux 下的基础 .s 分别放入 Tools/Windows 和 Tools/Linux。另将 Linux 生成的 library.o 放在 LinuxBuild 目录。

```powershell
python -B tools/library_package.py --tools Tools --windows library-win --linux LinuxBuild --library Library --licenses OldKit/Inputs/Lean-Rebuild/LICENSES --output LeanAsm-Libraries.zip
```

## 验收与缺口

完整包从 lean-reloc.exe 和 lean-link.exe 组装 45 个对象、链接 10 个程序，再用新工具重复一次。两代逐字节一致。先单独生成 32 份输入并比较，之后由 LeanRebuild.exe 在实际链接时重新从文本组装。25 个 Lean 结果和 179 个 Elan 结果与旧版一致。两种等价证明的公开模块、检查表、C 和 IR 相同，私有及编辑器分片有差异。错误证明被拒绝。另行检查 Everything.exe 的 264 条数值结果和一次无效参数。

汇编是固定 AMD64 构建的可逆表示。部分数据、节头、符号表和字符串表仍使用 .hex。现有检查覆盖固定的工具链与输入集合。后续可以把符号及辅助记录改为显式字段，继续以逐字节回装为验收条件。
