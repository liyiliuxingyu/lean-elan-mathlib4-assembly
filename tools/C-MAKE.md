# 构造 Lean 对象并通过闭包调用真实函数

[汇编入口](../lean4/lean-c-make.s) · [Windows 构建程序](../windows/build_make.py) · [验收数据](../tests/make/results.json)

编译器现在可以直接构造 8,184 个闭包和 2,574 个构造器对象。298 个闭包可沿着已编译的包装函数调用叶函数。Windows 上还使用实际 Lean 运行库复验了对象分配、共享引用、部分应用和回收。

本阶段覆盖 2,000 个模块中的 10,758 个函数，包括 8,557 个 Mathlib 函数。与前面各阶段的函数按索引去重，累计 227,818 个。固定输入共有 12,120 个模块和 517,741 个 C 函数定义。函数数目不代表可独立运行的模块数，也不衡量 Lean 证明覆盖率。

## 在本地选一个函数

完整解压 LeanAsm-Make.zip 到可写的短路径。Windows 双击 Pick.cmd，直接回车选择编号 4559。打开 Index.html 可以搜索和查看已存的 C、对象文件及对应指令。查看页需要支持 DecompressionStream 的现代浏览器。命令行自测无需浏览器。

下面另选一个样例。请在刚解压的包内使用 Windows 命令提示符，确认输出文件尚不存在。

```bat
Windows\lean-c-make.exe --pick 463 C\C008.batch Input.c
Windows\lean-c-make.exe --coff Input.c First.o
Windows\lean-c-make.exe --recover First.o Recovered.s
Windows\lean-c-make.exe --assemble Recovered.s Again.o
Windows\lean-c-make.exe --asm-coff Input.c Direct.s
fc.exe /b First.o Again.o
fc.exe /b Direct.s Recovered.s
```

两次比较均应相同。改用 ELF 时，将 `--coff` 和 `--asm-coff` 改为 `--elf` 和 `--asm-elf`，并另取未使用的输出名。Linux 在包内使用 `./Linux/lean-c-make` 和 `cmp`，路径用斜线。

`--recover` 读取本工具生成的 .o，`--asm-coff` 和 `--asm-elf` 直接读取 C。指定目标格式决定 ABI，文件后缀不决定格式。恢复的指令无法还原原始 Lean 证明、源代码和注释。编译器仅覆盖下述语法，不接收任意 C 或其他编译器的任意对象。

## 实现和运行测试

这些函数只分配一个对象。编译器按固定布局写入对象头、字段、回调地址和闭包参数。共写入 17,658 个字段，有 124 次额外保留引用。Windows x64 和 Linux x86-64 均使用本次验证的 Lean 4.39 非 mimalloc 布局。不要与其他分配器配置混用。

构造器按该运行库要求保留分配前缀，并计入心跳。闭包使用 lean_alloc_object 的分配约定。分配检查每次构建运行 64,548 次。使用真实 Lean DLL 的 Windows 版本每次检查 75,306 次。

[调用测试](../tests/make/invoke_make.py)通过真实代码指针进入 75 个包装目标，再调用前两阶段生成的函数。对 298 个闭包，每次构建运行 1,192 次，使用真实 Lean DLL 时运行 2,086 次。其余 7,886 个闭包只验证了分配、布局和地址。

[ELF 链接器](../linux/elf-link-layout.inc)调整了页边界处的布局。两个宿主各完成 460 项 GNU 对照和 31 项错误输入检查。

这里的运行测试将直接生成的对象与 GNU as 重组结果对照。Windows 还与 Clang 和 GCC 编译的 C 比较执行结果。这些对照不要求不同编译器输出相同的机器码。

## 从源码构建

使用 Python 3.11、GNU Binutils 和目标系统的 x86-64 构建工具。Windows 使用 MinGW。先在仓库根目录执行相应命令，使用全新输出目录。

### Windows x64

```text
python -B windows/build.py --tests --with-linker --out win-base
python -B windows/build_reloc.py --fieldview --out win-view
python -B windows/build_make.py --out win-make --view win-view/lean-fieldview.exe --linker win-base/bin/lean-link.exe
```

### Linux x86-64

```sh
make -C linux -j2 make-fields
```

## 复验完整输入

只验证本地包时，Windows 运行 `Win7-Test.cmd --batch --full`，Linux 运行 `sh Linux.sh`。两端各有 8 行 PASS，且退出码为 0。Windows 7 SP1 x64 已检查 PE 头和导入表，仍待实机确认。

从原始索引复验时，还需准备固定版本的 C 文件树和清单。IR 下有 LeanSDK-index、Packages-index、Mathlib-index 三个目录。INDEX 存放 Functions.tsv 与 Modules.tsv。大体积输入独立保留，仓库含生成、校验工具与[摘要](../tests/make/results.json)。以下例子使用 Windows 构建，Linux 可换成 python3 和 build/lean4/lean-c-make。

```text
python -B tests/leaf/cases.py IR INDEX Leaves
python -B tests/call/cases_call.py IR INDEX Leaves/Leaf.tsv Calls
python -B tests/make/cases_make.py IR INDEX Leaves/Leaf.tsv Calls/Calls.tsv Makes
python -B tests/make/verify_make.py win-make/lean-c-make.exe Makes ObjectTests
python -B tests/make/limits_make.py win-make/lean-c-make.exe Makes Limits
```

共 22 批，两种目标格式各自比较原始对象与重组对象的全部字节。两个宿主的结果清单一致。边界测试含 13 个有效用例和 233 个负例。另对离线查看页核对 21,516 组 C、对象、汇编和 396,028 条显示的指令。
