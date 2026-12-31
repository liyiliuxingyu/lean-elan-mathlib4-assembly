# 从汇编还原 COFF 和 ELF 符号表

第 149 阶段提供 `lean-symbol`。它把符号索引、名称、所属节和辅助记录写成能回装的汇编。目标为 AMD64 COFF 和 ELF64 小端可重定位文件。任一宿主均可处理这两种目标。初始输入来自既有的 Lean、Elan、Mathlib、链接库和启动对象。

## 用一个调用观察符号表的作用

解压已核对[校验值](../tests/symbols/results.json)的 **LeanAsm-Symbols-Full.zip**。Windows x64 双击 `Win7-Test.cmd`，Linux x86-64 运行 `sh Linux.sh`。每次使用新的可写目录，保留原始输入。请连同 Notices.zip 和 LICENSES 一起保存。旧的 LeanAsm-Symbols.zip 仅保留为早期构建记录。完整包还含有离线 Index.html 与 933 份署名和许可文件。

打开 Index.html。选择目标系统和输入的三个布尔值。两种版本的调用者都引用 `lp_mathlib_Bool_xor3`。链接前的 call 位移为零，链接器通过重定位和符号定义找到该函数。Original.s 和 Swapped.s 中的两行符号定义互换了名称在字符串表里的位置，同时更新了对应注释。函数体、定义的代码地址和 Main.o 的重定位没有改变。对照 [symbol_demo.py](../tools/symbol_demo.py) 可观察交换和逆变换。

| 目标 | .o 的文件偏移与字节变动（十六进制） | 链接后的 call |
| --- | --- | --- |
| Windows | 182 处 04 → 19，194 处 19 → 04 | E8 39 00 00 00 → E8 5F 00 00 00 |
| Linux | C8 处 01 → 16，E0 处 16 → 01 | E8 2D 00 00 00 → E8 53 00 00 00 |

链接后，两边的调用目标均向后移动了 38 字节。程序遍历三位输入 0 到 7，把每次结果放入对应位。异或和位得到 150（0x96），进位得到 232（0xE8）。这两个退出值是实验的预期结果，自测脚本在全部验证成功后退出 0。两字节的结论仅指交换前后的函数目标文件，链接器还会改变其他位置。Basic.s 是第 146 阶段 C 编译实验产生的完整 Mathlib.Data.Bool.Basic 对象，Original.s 使用从中单独提取的两个函数。这里只在隔离样例中交换名称。

## 从仓库构建工具

在仓库根目录运行下列命令。分别使用 [Windows 构建环境](../windows/README.md)和 [Linux 构建环境](README.md)。目标目录和输出文件应当不存在。Git 源码与大型本地验收包分别保存。

```bat
python -B windows/build_reloc.py --symbol --out symbol-win
python -B tests/symbols/check_symbols.py symbol-win\Native\lean-symbol.exe
symbol-win\Native\lean-symbol.exe dump input.o part.s
symbol-win\Native\lean-symbol.exe build part.s restored.o
symbol-win\Native\lean-symbol.exe check input.o part.s
fc /b input.o restored.o
```

```sh
make -C linux test-symbol
build/lean4/lean-symbol dump input.o part.s
build/lean4/lean-symbol build part.s restored.o
build/lean4/lean-symbol check input.o part.s
cmp input.o restored.o
python3 -B tests/symbols/verify_symbols.py input.o part.s --previous reloc.s
```

独立的 Python 检查器直接解读原始二进制结构。`--previous` 可省略。若提供上一版 `.reloc64` 的同一对象，检查器还会按顺序对照指令和修正说明。成功返回 0，输入或比对失败返回非零。输入应来自可信来源。单个对象上限 32 MiB，清单上限 96 MiB，压缩调试节的展开上限为 16 MiB。更大的文件、其他 CPU、PE 可执行映像和归档不能作为单个对象传给本命令。归档可使用[第 148 阶段的拆分方式](../windows/LIBRARY.md)。

## 读懂一行符号记录

首行是 `.typed64 COFF` 或 `.typed64 ELF`。行首为文件偏移，数值字段使用固定宽度十六进制。指令与 [重定位记录](RELOC.md)沿用旧布局。新命令只读自己的格式，保留旧命令处理早期的源文件。

```asm
00000e61    .coffsym 00000000 0001 STATIC NONE 00000000 01 =.text
00000e73    .auxsect 00000001 00000000 0000 0000 00000000 0001 NONE 0000
000005e8    .elfsym 00000001 0000059d LOCAL FILE DEFAULT fff1 0000000000000000 0000000000000000    # input.c
```

上面截取了两个目标的片段，空格仅用于展示。实际导出使用制表符和 LF。重新装配时保留精确格式，工具会再次导出并核对注释及大小写。

* `.coffsym` 保存原始槽号、节号、存储类别、类型、值、辅助槽数和名称。`=` 后为内联名称，`@` 引用字符串表的原始偏移。节号 FFFE、FFFF 与 0000 分别表示调试、绝对和未定义等特殊取值。
* `.auxsect` 保留长度、重定位数、行号数、校验字段、节关联及 COMDAT 选择方式。`.auxweak` 保存弱符号指向的主槽与搜索方式。`.auxfunc` 保留函数记录。`.auxfile1` 至 `.auxfile3` 把一至三个连续的 18 字节槽表示为一条文件名记录。
* `.elfsym` 保存索引、st_name、绑定、类型、可见性、节号、值与大小。名称为零的节符号从原始节名表获取显示名称。第零号空符号和绝对节号 FFF1 均保留。
* 2,613,451 处名称引用复用了其他字符串的后缀。12 条 COFF 文件辅助记录引用长名称，58 处特殊首字节以 `\x7f` 显示。2,793 条辅助节长度与节头数值不同，回装时分别保存两个值。

## 核验范围和打包

[验收表](../tests/symbols/results.json)列出宿主、摘要、逐组统计和负例。[预期清单](../tests/symbols/expected.json)固定工具对象、可执行文件、样例和演示的摘要。Windows 逐件处理全部 29,004 个普通对象，每个都经过导出、回装和原件比较。独立检查器还逐件核对符号和上一版指令。Linux 在无磁盘和网络的 QEMU 客体内核对 19 份跨宿主样例，运行完整自测包与现有回归。单独的 10,371 个 Windows 短导入成员由 lean-library 的 `.import` 处理，未重复计入普通对象。

自测从每个宿主的两个初始工具开始，先由六份旧格式材料装配两边的 lean-symbol，再由 13 份新格式工具源文件和 24 份样例检查第二代工具及调用结果。Windows 可生成两种目标的程序，只执行 Windows 示例。Linux 执行 Linux 示例。Windows 7 SP1 x64 仅作静态 PE 和导入检查，实际运行需在目标机执行 Win7-Test.cmd。验证只覆盖包内工具和样例。

复建完整包需要原始参考输入。工具目录的 Windows 和 Linux 子目录按 expected.json 的 tools 放置链接器、汇编器、工具程序与具名 .o。样例目录按 examples 放置同名 .o。演示目录按 demo 分为两个平台，每个目录提供第 146 阶段的 Sum.o、Functions.o 和 Basic.o，前两个分别命名为 Main.o、Original.o。可按如下方式重建页面和包。

1. 用 lean-symbol 导出三个对象。运行 `python -B tools/symbol_demo.py Original.s Swapped.s`，再回装 Swapped.o。在两个平台的子目录中分别链接 Main.o 与 Original.o、Main.o 与 Swapped.o，入口为 win_start 或 _start，输出摘要见 demo 下的 apps。正确的文件名见 [Windows 自测](../tests/symbols/Win7-Test.cmd)。把 expected.json 放到演示目录根，用同一演示目录同时作为下列命令中的 kit 和 results。也可分别使用已解压的完整包和一次成功的 Windows 结果目录。
2. 使用第 148 阶段 Windows 和第 147 阶段 Linux 完整 ZIP 重收许可文件。licenses 指向 Windows 完整包中 Lean-Rebuild 的 LICENSES 目录。参考构建采用 LF 源码换行，所有输出都新建。
3. 解压后按本页开头复验。核对 SHA256SUMS.txt 和外层 ZIP 的校验值。记录中的 .s 为本项目专用汇编，直接使用配套汇编器。

```sh
python -B tools/symbol_view.py --kit Demo --results Demo --out View.html
python -B tools/native_notices.py --windows LeanAsm-Library-Windows-x64.zip --linux LeanAsm-Repack-Linux-x64.zip --out LeanAsm-Notices.zip
python -B tools/symbol_package.py --tools Tools --demo Demo --samples Samples --licenses LICENSES --notices LeanAsm-Notices.zip --view View.html --output LeanAsm-Symbols-Full.zip
```

尚需处理的内容包括文件头、节表、字符串表及其余数据区。保留所有字节可以得到同一个目标文件，仍无法仅凭目标文件恢复 Lean 的定义和证明源文。
