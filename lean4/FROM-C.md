# 从 Lean 输出的 C 直接生成 x86-64

本页保留第 120 阶段的 UInt64 直线计算。第 121 阶段的 [Mathlib 标量编译](SCALAR.md)另有真实模块、窄整数、分支和多目标文件链接。

目标是从官方编译器生成的 C 文件中选取一个无装箱的 UInt64 函数，脱离外部 C 编译器、链接器和 Lean 运行时生成可运行程序。解析、变量表、指令生成、目标文件和程序头都由手写汇编完成。完整的上游 Lean 仍负责把原始模块编译到 C。[独立示例](../tests/uint64/from-c/Guide.txt)已保存该步骤的输出。

## 先运行

解压 `LeanAsm-From-C.zip`。Windows x64 双击 `Win7-Test.cmd`，Linux x86-64 执行 `sh Test-C.sh`。Windows 自测先调用三个随包汇编工具重建编译器并核对 3 个 COFF 与 1 个 PE，再用新编译器执行下面的测试。两端都比较四个程序，结果放在独立的 `Check-*` 目录。

| 函数 | 参数 | 十进制结果 |
| --- | --- | --- |
| `l_mix` | 7 2 | 22 |
| `l_mix`，在生成的 C 里把 3ULL 改为 5ULL | 7 2 | 32 |
| `l_six` | 2 3 5 7 11 13 | 133 |
| `l_quotient` | 17 3 或 17 0 | 7 或 17 |

在包内打开 Windows 命令提示符，用新的文件名试验。Linux 可把程序路径改为 `./Linux/lean-c-u64` 和 `./Linux/lean` 并用 `cmp` 比较。

```bat
Windows\lean-c-u64.exe --asm l_mix Example\Arith.c > Direct.s
Windows\lean-c-u64.exe --object l_mix Example\Arith.c Direct.o
Windows\lean.exe --disassemble-u64-o Direct.o > Recovered.s
Windows\lean.exe --assemble-u64 Recovered.s Rebuilt.o
fc /b Direct.s Recovered.s
fc /b Direct.o Rebuilt.o
Windows\lean.exe --link-u64-o Rebuilt.o FromObject.exe
Windows\lean-c-u64.exe --program l_mix Example\Arith.c Direct.exe
fc /b Direct.exe FromObject.exe
FromObject.exe 7 2
```

`--asm` 向标准输出写 GNU Intel 汇编。`--object` 和 `--program` 只创建新文件，输出路径为 `-` 时写二进制标准输出。输入路径为 `-` 时从标准输入读取。程序直接返回 0 表示成功，1 表示不支持输入，2 表示命令行或读写错误。命令提示符的 `>` 会由 shell 打开输出，请自行选用空闲文件名。

## 同一个函数，哪些文件应该相同

[Arith.lean](../tests/uint64/from-c/Arith.lean) 的 `mix` 计算 `(x - y) * 3 + x`。从 Lean 源码直接编译和从生成的 C 编译，临时变量可能不同。两条路线以运行结果和官方 Lean 结果为准。每条路线内部还可以验证字节。这里的手写工具共用规范汇编片段，所以 `Direct.s` 与 `Recovered.s` 相同，两个目标文件相同，两个 EXE 也相同。换用 Clang 时，汇编文本的标签、布局和伪指令会不同。参见[真实模块的三条路线](../windows/DISTRIBUTION.md)。

程序导出的入口为 `lean_u64_eval`，按目标平台使用 Windows x64 或 System V AMD64 调用约定。函数计算与定理检查分开。请保留 Lean 源码和模块分片，用[内核实验](../tests/v5/HISTORY.md)复验证明。

## 输入范围

[手写读取器](uint64-c.inc)处理受信任的 Lean 4.39 生成文件，按完整名称选择同一个 `l_` 声明与定义。入口和参数均为 `uint64_t`，允许 1 至 6 个参数、最多 512 个临时量、单次赋值、十进制 `ULL` 常量和返回已绑定的值。支持加、减、乘、无符号除法与取余、按位与或异或、左右移、取负和按位取反。除零得到 0，模零得到被除数，移位量取模 64。文件上限 1 MiB，标识符上限 127 字节。

工具只解析选中的导出及约定的文件结构，不检查同文件内其他函数的语义。它没有通用 C 预处理器、指针模型或对象管理器。不支持额外的宏、装箱包装器、调用其他用户函数、条件分支或循环。保留固定版本的文件头、声明、块结构和尾部。不要用该工具检查任意 C 的正确性。输入必须可信。

## 从源码构建与独立复验

从仓库根目录运行。Windows 构建使用 Python 3 和 MinGW-w64 binutils。输出目录必须是新路径。

```console
python -B windows/build.py --tests --with-linker --out build/windows
python -B windows/build_c_u64.py --tools build/windows/bin --out build/from-c
python -B tests/uint64/from-c/c_output.py build/from-c/lean-c-u64.exe build/windows/bin/lean.exe --toolchain Lean-4.39 --scratch build --export build/Example
```

最后一步将 `--toolchain` 指向实际的完整工具链目录，使用 `d633083e56e123dccdbeb6ca4e392fa47ad54e5a`。它重新生成 C 与 64 组参考结果，对照整数模型，再让两个汇编编译器各执行 13 × 64 次。已有随包 `Example` 时，可用 `--sample 路径` 代替 `--toolchain`，省略 `--export`。离线方式重用已生成的结果。Linux 使用相同的 [测试](../tests/uint64/from-c/c_output.py)。

```sh
make -C linux c-u64
make -C linux test-c-u64 C_SAMPLE=/path/to/Example
```

两端另测 75 个反例、一个含 512 次赋值的函数、BOM 和 CRLF、管道和写入保护。打包时用[打包脚本](../tests/uint64/from-c/package.py)的 `--win` 指向 `build/from-c`、`--tools` 指向 Windows 工具目录、`--linux` 指向含两个 Linux 程序的目录、`--sample` 指向样例，并用 `--out` 指定新 ZIP。
