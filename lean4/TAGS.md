# 把返回小自然数的辅助函数编译成汇编

`Mathlib.Tactic.DepRewrite.CastMode` 有两个构造器。`proofs` 的编号为 0，`all` 的编号为 1。判断 `a ≤ b` 时，Lean 生成的 C 两次调用 `CastMode_toNat`，随后用 `lean_nat_dec_le` 比较结果，再释放两个临时值。

| 左值 | 右值 | 返回 |
| --- | --- | --- |
| proofs | proofs | 1 |
| proofs | all | 1 |
| all | proofs | 0 |
| all | all | 1 |

## 先运行原生程序

完整解压 `LeanAsm-Cast.zip`。在 Windows 上双击 `Win7-Test.cmd`，程序从三个工具和三份可组装的文本重建编译器，再从 1,537,790 字节的完整 C 文件提取这个导出。可用 `Windows\CastMode.exe 1 0` 看一次输出。Linux x86-64 上用 `sh Test-Cast.sh`。两个脚本都会比较原始目标文件、回读汇编、重新组装的目标文件和链接后的程序。

在现代 Windows 的命令提示符中，从实验包根目录运行 `Full.cmd "D:\Full-128\LeanAsm"`，路径替换成[完整离线包](../windows/DISTRIBUTION.md)的实际目录。它会在新目录重新编译原始模块，核对 C 以及 .olean、.olean.private、.olean.server、.ilean、.ir 和 .ir.sig 六项产物，再从含有所有依赖的 SDK 导入相同模块，验证 [Oracle.lean](../tests/uint64/scalar/cast/Oracle.lean) 的证明和四项答案。

在 `Modules/Windows/DepRewrite` 和 `Modules/Linux/DepRewrite` 内，`Direct.o` 含整个模块。`Clang.s` 是编译器发出的汇编，`Code.s` 是项目工具从对象中还原的汇编。`Listing.txt` 带偏移、字节和重定位说明。两份可组装的汇编在各自平台上都可恢复与 Direct.o 相同的字节。`Selected` 里还保存了手写编译器只处理比较函数和所需辅助函数的结果。

## 编译器边界

[汇编读取器](c-scalar.inc)的 `C_TAGS` 构建额外识别 `LEAN_EXPORT lean_object* ` 返回声明。公开入口仍只接受无符号标量参数和结果。在同一文件内处理被调用函数时，只有每个返回位置都已被推断为立即数范围内的自然数才会生成内部调用。可作为来源的值包括不超过 32 位的无符号数、小常量和已验证的上游小自然数结果。类型信息经比较、分支和局部引用检查。已释放的值不能再次读取。

内部接口传递未装箱的数值。不能将其直接当作 Lean 运行时的对象接口调用。堆对象、任意精度自然数、未知外部函数和闭包均不在支持范围。独立 `lean-c-scalar`、`lean-c-flow` 和 `lean-c-pair` 的原入口仍保留。

## 从仓库重跑

Windows 构建需要已有的 MinGW x64 工具和 Python。下列目录应为新目录。在仓库根目录运行

```console
python -B windows/build_c_u64.py --tags --out build/tags
python -B tests/uint64/scalar/check_tags.py build/tags/lean-c-tags.exe build/windows/bin/lean.exe --out build/test-tags
```

Linux 上运行 `make -C linux test-c-tags TAGS_OUT=build/tag-tests`。边界测试包含 13 个正例、117 个输入结果，39 个反例各自检查三种输出方式。不允许拒绝后留下残缺的目标文件或可执行程序。

[真实模块测试](../tests/uint64/scalar/check_tags.py)可加 `--ir` 指定含有 `Mathlib/Tactic/DepRewrite.c` 的目录，并用 `--cc`、`--include` 和 `--objcopy` 指定编译器、Lean 头文件目录和对象工具。可重复指定 `--ir`。加 `--pair` 指向跨模块编译器时还需提供[全部既有模块](PAIRS.md)。Windows 和 Linux 分别保留完整对照数据。

- 单独对照原 C 函数时，测试覆盖两字节的 65,536 种输入。实际的 Lean 构造器只有两个。非零字节走的是相同的 C 分支，命令行传入的 UInt64 会先取低八位。
- 固定的 216 个标量导出中，两个构建方式合计通过 205 个，涉及 81 个模块，其中 Mathlib 的 62 个模块通过 158 个。每个平台与另外编译的 C 函数对照 106,647,835 次。
- 这组数字仅描述经过筛选的标量导出。整模块的二进制还原、Lean 源级证明和选中函数的机器码测试分别验收。Windows 7 x64 仍待目标系统实测。
