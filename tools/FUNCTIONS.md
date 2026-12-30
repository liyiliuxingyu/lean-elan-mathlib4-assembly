# 离线对照同一函数的 C、汇编和机器码

把 LeanAsm-Functions.zip 或小样版完整解压，使用支持 DecompressionStream 和 Web Crypto 的现代浏览器打开 `Index.html`。不需要服务器。打开的是本机网页，数据文件也在本机。清单和归档的可信来源仍需独立核对。Windows 7 x64 请用另附的[便携命令行工具](../lean4/SPAN.md)自测。

## 看两个文件究竟哪里不同

1. 打开默认示例 `Mathlib.Data.Bool.Basic` 中的 `lp_mathlib_Bool_xor3`。在“生成 C”中看第 76 行起的实际函数体。Lean 模块页显示原始模块全文。生成的辅助入口不一定对应某行 Lean 源码。
2. 在“指令与字节”中点选一行。第一列从函数起点开始，下方显示该指令在整个 .o 中的位置。两个目标的第一条指令分别为 `84 d2` 与 `85 f6`。指令操作数与 ABI 有关。两边的首条指令都从函数内偏移 0 开始，文件偏移分别为 1631 和 208。
3. 切换“从 .o 恢复”和“编译器 .s”。前者是项目工具读取目标文件后重建的汇编，后者是编译器输出。分支标签、伪指令和排版可能不同。点击“保存原文件”获得未截断的 .s、.o、.lean、C 或反汇编文件，不对换行做转换。
4. 在 Windows 上用第 132 阶段的工具独立复验。假设把同一平台的恢复汇编、目标文件分别保存为 Demo.s 与 Demo.o。使用新文件名输出，不能用一段函数预览代替整个 .s。

```bat
Windows\lean-assemble.exe Demo.s NewWindows.o
fc.exe /b Demo.o NewWindows.o
Windows\lean-span.exe --show lp_mathlib_Bool_xor3 NewWindows.o
```

如果保存的是 Linux 版本，改用 `Windows\lean-elf.exe Demo.s NewLinux.o` 再与 Linux 原始目标逐字节比较。完整对照包含两平台各 12,120 个模块，不限于代码节。用于显示的表中有 517,741 对公开函数标签，包括初始化、装箱、入口及其它辅助函数。代码摘要的范围限于链接前的指令字节。它不覆盖重定位目标和运行时状态，也不能用来判断两个函数的语义等价。

## 构建输入和复验

[对象重组脚本](span_replay.py) 需要固定版本的 `EXPORT` 目录，包含第 132 阶段的六个模块导出目录及每个平台的 `LeanAsm-平台名-x64-PortableRecovery.zip`。同时准备[成对索引](span_catalog.py)生成的 Functions.tsv 和配套的 Modules.tsv，把两张表放在 `INDEX` 目录下。两个工具参数指向便携版内的 Windows 工具和 lean-elf.exe。

```console
python -B tools/span_replay.py --root EXPORT --index INDEX --tools Windows --elf Windows/lean-elf.exe --out Objects --demo
python -B tools/span_data.py --root EXPORT --index INDEX --recovered Objects --out Functions --demo
```

两个命令都去掉 `--demo` 并使用新的输出目录即可生成全量版本。首条命令直接读取每一份 .o，恢复完整汇编，重组后分别比对原目标和已归档的恢复汇编。第二条命令按模块压缩数据，逐块重新解压、校验，并保留许可文件。页面只在需要时读入模块，下载原文件前核对相应数据块的 SHA-256。

预览中只显示选定函数的代码。完整文件另含节定义、符号表相关指令、常量和依赖。所有原始文件及偏移基于 Lean 4.39.0-nightly-2026-12-19 快照。浏览器查看器不执行用户输入、编译目标或定理证明。
