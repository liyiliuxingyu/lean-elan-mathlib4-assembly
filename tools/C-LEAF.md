# 将 Lean 生成的 C 叶函数直接编译成目标文件

[汇编入口](../lean4/lean-c-leaf.s) · [Windows 构建程序](../windows/build_leaf.py) · [验收数据](../tests/leaf/results.json)

新编译器识别直接返回、装箱、读取构造器字段及增加引用计数。输入一段 Lean 生成的 C，可以先生成目标文件再恢复指令，也可以直接输出汇编。两条路径在已支持样本上得到相同汇编，重组后逐字节复原目标文件。

本阶段覆盖 2,876 个模块中的 17,556 个函数，包括 13,936 个 Mathlib 函数。固定输入共有 12,120 个模块和 517,741 个 C 函数定义。函数数目不代表可独立运行的模块数，也不衡量 Lean 证明覆盖率。

## 在本地选一个函数

完整解压 LeanAsm-Leaf.zip 到可写的短路径。Windows 双击 Pick.cmd，直接回车选择编号 3620。打开 Index.html 可以搜索和查看已存的 C、对象文件及对应指令。命令行自测无需浏览器。

下面另选一个样例。请在刚解压的包内使用 Windows 命令提示符，确认输出文件尚不存在。

```bat
Windows\lean-c-leaf.exe --pick 926 Library.bin Input.c
Windows\lean-c-leaf.exe --coff Input.c First.o
Windows\lean-c-leaf.exe --recover First.o Recovered.s
Windows\lean-c-leaf.exe --assemble Recovered.s Again.o
Windows\lean-c-leaf.exe --asm-coff Input.c Direct.s
fc.exe /b First.o Again.o
fc.exe /b Direct.s Recovered.s
```

两次比较均应相同。改用 ELF 时，将 `--coff` 和 `--asm-coff` 改为 `--elf` 和 `--asm-elf`，并另取未使用的输出名。Linux 在包内使用 `./Linux/lean-c-leaf` 和 `cmp`，路径用斜线。

`--recover` 读取本工具生成的 .o，`--asm-coff` 和 `--asm-elf` 直接读取 C。指定目标格式决定 ABI，文件后缀不决定格式。恢复的指令无法还原原始 Lean 证明、源代码和注释。编译器仅覆盖下述语法，不接收任意 C 或其他编译器的任意对象。

## 实现和运行测试

输入是单个返回对象的定义，最多 64 个对象参数。支持直接返回、lean_box 的非负 31 位常量、最多 32 层 lean_ctor_get 和末尾一次 lean_inc 或 lean_inc_ref。输入来自固定工具链，字段范围和对象所有权由上游保证。

所有入选函数按 Windows x64 和 System V AMD64 各输出一次。Windows 上分别执行直接生成的对象、GNU as 重组的对象，以及 Clang 和 GCC 编译的原始 C。Linux 执行前两种。每个构建检查 245,232 次返回值和引用计数。测试参数由程序构造。

这里的运行测试将直接生成的对象与 GNU as 重组结果对照。Windows 还与 Clang 和 GCC 编译的 C 比较执行结果。这些对照不要求不同编译器输出相同的机器码。

## 从源码构建

使用 Python 3.11、GNU Binutils 和目标系统的 x86-64 构建工具。Windows 使用 MinGW。先在仓库根目录执行相应命令，使用全新输出目录。

### Windows x64

```text
python -B windows/build.py --tests --with-linker --out win-base
python -B windows/build_reloc.py --fieldview --out win-view
python -B windows/build_leaf.py --out win-leaf --view win-view/lean-fieldview.exe --linker win-base/bin/lean-link.exe
```

### Linux x86-64

```sh
make -C linux -j2 leaf-fields
```

## 复验完整输入

只验证本地包时，Windows 运行 `Win7-Test.cmd --batch`，Linux 运行 `sh Linux.sh`。两端各有 8 行 PASS，且退出码为 0。Windows 7 SP1 x64 已检查 PE 头和导入表，仍待实机确认。

从原始索引复验时，还需准备固定版本的 C 文件树和清单。IR 下有 LeanSDK-index、Packages-index、Mathlib-index 三个目录。INDEX 存放 Functions.tsv 与 Modules.tsv。大体积输入独立保留，仓库含生成、校验工具与[摘要](../tests/leaf/results.json)。以下例子使用 Windows 构建，Linux 可换成 python3 和 build/lean4/lean-c-leaf。

```text
python -B tests/leaf/cases.py IR INDEX Leaves
python -B tests/leaf/verify.py win-leaf/lean-c-leaf.exe Leaves ObjectTests
python -B tests/leaf/limits.py win-leaf/lean-c-leaf.exe Leaves Limits
```

共 35 批，两种目标格式各自比较原始对象与重组对象的全部字节。两个宿主的结果清单一致。边界测试含 14 个有效用例和 91 个负例。另对离线查看页核对 35,112 组 C、对象、汇编和 263,812 条显示的指令。
