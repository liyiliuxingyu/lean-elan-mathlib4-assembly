# 生成调用、引用释放和外部符号重定位

[汇编入口](../lean4/lean-c-call.s) · [Windows 构建程序](../windows/build_call.py) · [验收数据](../tests/call/results.json)

函数可以重排参数，调用另一个对象函数，按原顺序释放输入并返回结果。两个平台分别写入 591,290 条调用重定位。沿调用关系继续链接，16,058 条路径可以实际执行到第 160 阶段生成的叶函数。

本阶段覆盖 6,924 个模块中的 199,504 个函数，包括 84,883 个 Mathlib 函数。与前面各阶段的函数按索引去重，累计 217,060 个。固定输入共有 12,120 个模块和 517,741 个 C 函数定义。函数数目不代表可独立运行的模块数，也不衡量 Lean 证明覆盖率。

## 在本地选一个函数

完整解压 LeanAsm-Calls.zip 到可写的短路径。Windows 双击 Pick.cmd，直接回车选择编号 114648。打开 Index.html 可以搜索和查看已存的 C、对象文件及对应指令。查看页需要支持 DecompressionStream 的现代浏览器。命令行自测无需浏览器。

下面另选一个样例。请在刚解压的包内使用 Windows 命令提示符，确认输出文件尚不存在。

```bat
Windows\lean-c-call.exe --pick 472 C\C0223.batch Input.c
Windows\lean-c-call.exe --coff Input.c First.o
Windows\lean-c-call.exe --recover First.o Recovered.s
Windows\lean-c-call.exe --assemble Recovered.s Again.o
Windows\lean-c-call.exe --asm-coff Input.c Direct.s
fc.exe /b First.o Again.o
fc.exe /b Direct.s Recovered.s
```

两次比较均应相同。改用 ELF 时，将 `--coff` 和 `--asm-coff` 改为 `--elf` 和 `--asm-elf`，并另取未使用的输出名。Linux 在包内使用 `./Linux/lean-c-call` 和 `cmp`，路径用斜线。

`--recover` 读取本工具生成的 .o，`--asm-coff` 和 `--asm-elf` 直接读取 C。指定目标格式决定 ABI，文件后缀不决定格式。恢复的指令无法还原原始 Lean 证明、源代码和注释。编译器仅覆盖下述语法，不接收任意 C 或其他编译器的任意对象。

## 实现和运行测试

只处理一次目标调用以及把结果返回给调用方的对象函数。编译器保存跨调用存活的参数，按目标 ABI 安排寄存器和栈参数，并为外部调用生成重定位。每个函数使用固定的 568 字节栈帧。输入包括 391,786 次引用释放，区分 lean_dec 和 lean_dec_ref。

先用受控目标检查参数、释放顺序和结果，每个构建执行 1,197,024 次。再从真实函数中取 15,905 条直接路径和 153 条两次调用的路径，连接到 15,753 个不同叶函数。普通测试每个构建检查 64,232 次。Windows 另用 Lean 运行库检查 80,290 次。其余目标未在这些路径中执行。

[调用图](../tests/call/close_calls.py)确定哪些路径在当前集合中闭合。[运行检查](../tests/call/run_chain.py)对比返回值、寄存器和引用计数，离线包不包含实际 Lean DLL。

这里的运行测试将直接生成的对象与 GNU as 重组结果对照。Windows 还与 Clang 和 GCC 编译的 C 比较执行结果。这些对照不要求不同编译器输出相同的机器码。

## 从源码构建

使用 Python 3.11、GNU Binutils 和目标系统的 x86-64 构建工具。Windows 使用 MinGW。先在仓库根目录执行相应命令，使用全新输出目录。

### Windows x64

```text
python -B windows/build.py --tests --with-linker --out win-base
python -B windows/build_reloc.py --fieldview --out win-view
python -B windows/build_call.py --out win-call --view win-view/lean-fieldview.exe --linker win-base/bin/lean-link.exe
```

### Linux x86-64

```sh
make -C linux -j2 call-fields
```

## 复验完整输入

只验证本地包时，Windows 运行 `Win7-Test.cmd --batch --full`，Linux 运行 `sh Linux.sh`。两端各有 8 行 PASS，且退出码为 0。Windows 7 SP1 x64 已检查 PE 头和导入表，仍待实机确认。

从原始索引复验时，还需准备固定版本的 C 文件树和清单。IR 下有 LeanSDK-index、Packages-index、Mathlib-index 三个目录。INDEX 存放 Functions.tsv 与 Modules.tsv。大体积输入独立保留，仓库含生成、校验工具与[摘要](../tests/call/results.json)。以下例子使用 Windows 构建，Linux 可换成 python3 和 build/lean4/lean-c-call。

```text
python -B tests/leaf/cases.py IR INDEX Leaves
python -B tests/call/cases_call.py IR INDEX Leaves/Leaf.tsv Calls
python -B tests/call/verify_call.py win-call/lean-c-call.exe Calls ObjectTests
python -B tests/call/limits_call.py win-call/lean-c-call.exe Calls Limits
```

共 390 批，两种目标格式各自比较原始对象与重组对象的全部字节。两个宿主的结果清单一致。边界测试含 13 个有效用例和 203 个负例。另对离线查看页核对 399,008 组 C、对象、汇编和 13,960,151 条显示的指令。
