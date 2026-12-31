# 从一条指令读到整个目标文件

第 151 阶段使用 `.field64 COFF` 和 `.field64 ELF`。这两种文本用同一套 [x86-64 汇编器](../linux/lean-reloc.s)读写。在 [第 150 阶段](TABLES.md) 的 29,004 个对象里，98,303,015 字节仍以 .hex 保存。本阶段将它们分成 1,822,605 块非执行节数据和 708,534 段文件填充，保留每一个字节。可在[验收记录](../tests/payload/results.json)查到分类数字、工具摘要和两个离线包的 SHA-256。

## 先用一个文件试验

完整解压对应包。文件名中的系统表示目标格式，包中同时附上 Windows 和 Linux 宿主程序。选一个可写的短路径并保留 Notices.zip 和 LICENSE。先核对 ZIP 摘要，使用可信输入。在现代浏览器打开 Index.html，输入函数所在的模块名，或选择自己的 .s 或 .o。计算摘要和显示内容都在本机完成。页面内嵌 Mathlib.Data.Bool.Basic，可以在指令、数据、重定位与符号之间跳转。

| 本地包 | 汇编清单 | 建议先看的文件 |
| --- | ---: | --- |
| LeanAsm-Fields-Windows.zip | 16,709 | Modules/07355.s、Frames.html、Frames.tsv |
| LeanAsm-Fields-Linux.zip | 12,295 | Modules/07355.s、Startup/Scrt1.s |

在 Windows x64 双击 Win7-Test.cmd，或把一份受信任的 .s 拖到 Rebuild.cmd。检查新目录里的 Report.txt 或 SHA256.txt。命令行操作不需要现代浏览器。Windows 7 SP1 x64 的两个程序通过 PE 静态检查，尚待真实系统运行。请在目标机保留 Report.txt 和退出码。Windows 7 不在本阶段 Python 辅助脚本的验收范围内。

在 Linux x86-64 可用 `sh Linux.sh`，若文件系统未保留权限，请先运行 `chmod +x Tools/Linux/lean-fields`。包内样例在 Windows 和隔离的 Linux 客体均已通过。也可在解压目录逐项操作，输出名须空闲。

```bat
Tools\Windows\lean-fields.exe build Modules\07355.s Sample.o
Tools\Windows\lean-fields.exe check Sample.o Modules\07355.s
Tools\Windows\lean-fields.exe dump Sample.o Copy.s
fc /b Modules\07355.s Copy.s
```

```sh
Tools/Linux/lean-fields build Modules/07355.s Sample.o
Tools/Linux/lean-fields check Sample.o Modules/07355.s
Tools/Linux/lean-fields dump Sample.o Copy.s
cmp Modules/07355.s Copy.s
```

`build` 从文本生成目标，`check` 对照目标与文本。工具还支持[分帧批处理](TABLES.md)。本项目的 .s 包含专用记录，请使用对应的汇编器。输出 .o 是可重定位目标，仍需相应平台的链接器、库、启动代码与其他模块。

## 为什么要保留栈展开记录

打开 Frames.html，选 Bool.ofNat 的装箱入口。三条序言指令依次保存 RSI、RBX，再分配 40 字节。与进入函数时相比，RSP 减少 56 字节。返回地址在这三条指令之前已经存在。Windows 版 Modules/07355.s 中相应字节如下。

```text
00000653	.payload 00000007 0000000c	# .xdata$lp_mathlib_Bool_ofNat___boxed
00000653	.unwind 01 00 06 03 00 00
00000657	.uwop 06 ALLOC_SMALL 04
00000659	.uwop 02 PUSH_NONVOL 03
0000065b	.uwop 01 PUSH_NONVOL 06
```

左列为十六进制文件偏移。展开码按指令结束偏移从大到小排列。按 [Microsoft 的 x64 展开记录说明](https://learn.microsoft.com/en-us/cpp/build/exception-handling-x64?view=msvc-170)，ALLOC_SMALL 对应 `8 × (参数 + 1)` 字节。参数 4 还原 40 字节，两个 PUSH_NONVOL 各还原 8 字节。拖动页面中的进度条，可以观察执行到不同位置需要撤销的操作。

反例使用同一文件中较短的 Bool.ofNat。把偏移 0x5eb 的 0x42 改成 0x52，工具可以重建这份格式正确的对象，实际机器指令仍然只分配 40 字节，记录却要求恢复 48 字节。[静态检查](stack_frames.py)能发现这一个差异。[演示生成脚本](frame_view.py)在临时目录复现了恰好一字节变化，不链接或执行反例。

## 每类记录覆盖什么

- `.payload` 给出节索引与连续字节数，`.pad` 给出节间零填充长度。没有文件内容的节由节表描述。既有指令、重定位、符号、节表和字符串记录沿用先前约定。
- Windows 的 505,359 个 `.pdata` 范围各有三个 ADDR32NB 修正项。5 个额外引用共享记录，实际有 505,354 个 `.unwind` 头。展开操作分为两字节、四字节和六字节格式。样本中共有 2,186,849 个操作，合计占 2,215,159 个两字节槽位，另有 8,216 个处理器字段。保留一个末尾没有完整对齐填充的记录。
- 按函数范围展开共享记录后共检查 2,186,886 个操作。其中 2,186,404 个与单条指令直接对应，364 个结合探栈调用、压栈分配或相对寻址核对。111 个零偏移项和 7 个依赖入口寄存器的项仍需额外信息。此检查不能代替完整的异常分发或实际的栈回溯测试。
- 两个平台共 1,435,637 个 `.uleb128` 地址显著性索引。保留 167 个未指向主符号的原值。ELF 有 2,155 个节组和 4,558 个成员索引。压缩节按原格式保存头和压缩字节。另有三个初始化指针。
- `.fix32`、`.fix64` 表示由重定位覆盖的值。其余数据用零串、可打印字符串和小端整数字面量表达。整数宽度只说明文件布局，不能推导原始变量类型或原始 Lean 源码。没有遗留的 .hex 行也不意味着已经理解所有数据的用途。
- 10,371 个短导入成员使用[第 148 阶段](../windows/LIBRARY.md)的专门记录，不属于这 29,004 个普通对象。

## 批量恢复与独立检查

在仓库根目录使用 Python 3.10 或更新版本。以下以解压目录名 Windows 和 Linux 为例。完整恢复还可使用 `windows\Restore-Tables.cmd Windows NewWin` 或 `sh linux/Restore-Tables.sh Linux NewLinux`。程序同时识别第 150 与 151 阶段的清单，核对目录中的工具和输入。选定新目录后，恢复同一批任务时才追加 --resume。工具会重建并对照已有文件，冲突时停止。

```sh
python -B tools/table_restore.py Windows One --only Mathlib.Data.Bool.Basic
python -B tools/table_restore.py Windows One --only Mathlib.Data.Bool.Basic --resume
python -B tools/table_restore.py Windows NewWin --jobs 2
python -B tools/table_restore.py Linux NewLinux --jobs 2
python -B tests/payload/verify_fields.py NewWin/Modules/07355.o Windows/Modules/07355.s
python -B tools/stack_frames.py Windows/Modules/07355.s NewWin/Modules/07355.o
python -B tools/stack_frames.py Windows NewWin --out NewReport
```

[独立验证器](../tests/payload/verify_fields.py)从原始目标重新解析所有数据行，并生成上一版的投影。可追加 `--previous Older/Modules/07355.s` 核对 .table64 文本。全量验收覆盖 189 批，两个宿主都从对象重新导出相同的汇编，并把批量恢复结果与输入逐字节对照。另从压缩包恢复了完整目录。每套对象目录里的 SHA256SUMS.txt 应与上一阶段完全相同。

| 目标 | SHA256SUMS.txt 的 SHA-256 |
| --- | --- |
| Windows | `66511454fdde6bfba2d9ca209c5046706167da8492f77ab423073b215f902104` |
| Linux | `9eebe4932cbc45c2c127fac3826cab5a9ac1158011751bad26d4dec9a7d43231` |

## 从仓库源码生成工具和离线包

```bat
python -B windows/build_reloc.py --fields --out fields-win
python -B tests/payload/check_fields.py fields-win\lean-fields.exe
```

```sh
make -C linux test-fields
```

离线包由固定输入在本地生成。Git 中包含汇编源码、脚本与结果清单。下例在 Windows 端运行，需准备第 150 阶段两套解压目录和恢复对象，以及第 149 阶段的 LeanAsm-Notices.zip。Toolkit 的 Windows 子目录放置经过核验的 lean-fields.exe、VerifyAssembly.exe，Linux 子目录放置 lean-fields，使用[固定版本](field_package.py)。发布用的 Windows 版本由构建脚本追加 `--tools` 指向第 141 阶段工具目录再次组装。

```bat
mkdir Fields-151
python -B tools/field_export.py Tables-150/Windows Objects-150/Windows Toolkit/Windows/lean-fields.exe Fields-151/Windows --jobs 2
python -B tools/field_export.py Tables-150/Linux Objects-150/Linux Toolkit/Windows/lean-fields.exe Fields-151/Linux --jobs 2
python -B tools/frame_view.py Toolkit/Windows/lean-fields.exe Fields-151/Windows/Modules/07355.s FrameDemo.html
python -B tools/stack_frames.py Fields-151/Windows Objects-150/Windows --out Stack
python -B tools/field_package.py index --root Fields-151 --tools Toolkit --notices LeanAsm-Notices.zip --frames FrameDemo.html --stack Stack --prefix Fields-151/
python -B tools/field_package.py zip Fields-151/Windows LeanAsm-Fields-Windows.zip
python -B tools/field_package.py zip Fields-151/Linux LeanAsm-Fields-Linux.zip
```

合并页使用相对路径。将 Fields-151/Index.html 复制到 Fields-151 的同级目录再打开。两个单平台包的 Index.html 直接在各自目录里打开。
