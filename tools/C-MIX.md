# 在 Lean 调用中传递整数和对象

[汇编入口](../lean4/lean-c-mix.s) · [解析器](../lean4/mix-parse.inc) · [机器码生成](../lean4/mix-code.inc) · [验收数据](../tests/mix/results.json)

Mathlib 的 LibraryRewrite 在调用前从对象中读取一个 USize，释放原对象，调用目标函数，再释放另外三个输入。最终的 UInt8 结果要装回 Lean 对象。这个例子同时考验了参数顺序、寄存器宽度、引用计数以及释放时能否保住返回值。

本次覆盖 2,884 个模块里的 57,250 个新增函数。其中 Lean SDK 有 40,996 个，Mathlib 有 11,169 个，其余包有 5,085 个。与第 160 至 162 阶段按定义去重，累计 285,068 / 517,741。分母来自本项目固定的 12,120 个模块的 C 定义。这个比例只衡量直接编译的函数定义数量。链接所需的目标实现和证明检查进度单独统计。

## 在本地选一个函数

完整解压 LeanAsm-Mix.zip 到可写的短路径。Windows 双击 Pick.cmd，直接回车选择编号 56453。打开 Index.html 可以搜索和查看已存的 C、对象文件及对应指令。查看页需要支持 DecompressionStream 的现代浏览器。命令行自测无需浏览器。

下面提取同一个样例。请在刚解压的包内使用 Windows 命令提示符，确认输出文件尚不存在。

```bat
Windows\lean-c-mix.exe --pick 133 C\C110.batch Input.c
Windows\lean-c-mix.exe --coff Input.c First.o
Windows\lean-c-mix.exe --recover First.o Recovered.s
Windows\lean-c-mix.exe --assemble Recovered.s Again.o
Windows\lean-c-mix.exe --asm-coff Input.c Direct.s
fc.exe /b First.o Again.o
fc.exe /b Direct.s Recovered.s
```

两次比较均应相同。改用 ELF 时，将 `--coff` 和 `--asm-coff` 改为 `--elf` 和 `--asm-elf`，并另取未使用的输出名。Linux 在包内使用 `./Linux/lean-c-mix` 和 `cmp`，路径用斜线。

`--recover` 读取本工具生成的 .o，`--asm-coff` 和 `--asm-elf` 直接读取 C。指定目标格式决定 ABI，文件后缀不决定格式。恢复的指令无法还原原始 Lean 证明、源代码和注释。编译器仅覆盖下述语法，不接收任意 C 或其他编译器的任意对象。

## 看懂第 56453 号函数

在查看页选择“拆箱”，可以看到读取对象头后 8 字节的指令。切换到“调用前释放”可追踪对象生命周期，然后点击“调用目标”定位到指令中的 4 字节重定位。COFF 使用 IMAGE_REL_AMD64_REL32，ELF 使用 R_X86_64_PLT32 和 −4 加数。最终链接时仍需给出目标符号。这个例子仅在受控目标下运行。

编译器接收特定的 Lean 生成代码。每个函数只有一个目标调用，至多 32 个输入，至多 32 个传出参数。支持对象指针、UInt8、UInt16、UInt32、UInt64 和 USize。允许按原顺序拆箱和释放引用、调用后再释放，以及给小整数结果加标签。浮点、分支、循环和新分配的 64 位返回盒子不在这一版范围内。只使用固定的 x86-64 Lean ABI 和可信的函数签名。

共检查 56,113 次拆箱、29,933 次调用前释放、118,158 次调用后释放和 16,129 次返回值装箱。两种格式各有 205,341 个调用重定位。按参数数量，Windows 有 30,499 个函数会用到栈参数，Linux 有 21,488 个。固定语料有两个候选因为符号歧义被排除。

## 执行测试的范围

- [调用测试](../tests/mix/run_mix.py)逐组链接受控目标，检查传入值、返回值、释放次序与调用约定。16 组覆盖全部 57,250 个函数，每份构建运行 458,000 次。Windows 测试直接生成的目标、GNU as 重组、Clang 和 GCC 编译的 C，另使用实际 Lean DLL 对这四份构建复验。Linux 测试直接目标和 GNU as 重组。
- [实际路径](../tests/mix/live_mix.py)使用编号 35635、35636、35674、35675 的入口，经过 Lean.PrettyPrinter 的 Formatter 和 Parenthesizer，最终到达[第 162 阶段](C-MAKE.md)的构造器 1319 和 1339。每份构建验证 4,096 个返回对象。查看页里可直接点到构造器。离线自测独立运行这四条路径，分配器由测试程序提供。Windows 开发机另用 Lean DLL 运行了同样的四条路径。
- 另有 47,701 个函数直接调用尚未覆盖的外部目标。其余函数中也有多步调用最终需要外部目标。受控测试无法确认这些外部实现的完整行为。实际 DLL 测试也不会使受控目标变成原始定义。

## 从源码构建

使用 Python 3.11、GNU Binutils 和目标系统的 x86-64 构建工具。Windows 使用 MinGW。先在仓库根目录执行相应命令，使用全新输出目录。

### Windows x64

```text
python -B windows/build.py --tests --with-linker --out win-base
python -B windows/build_reloc.py --fieldview --out win-view
python -B windows/build_mix.py --out win-mix --view win-view/lean-fieldview.exe --linker win-base/bin/lean-link.exe
```

### Linux x86-64

```sh
make -C linux -j2 mix-fields
```

## 复验完整输入

只验证本地包时，Windows 运行 `Win7-Test.cmd --batch --full`，Linux 运行 `sh Linux.sh`。两端各有 8 行 PASS，且退出码为 0。Windows 7 SP1 x64 已检查 PE 头和导入表，仍待实机确认。

从原始索引复验时，还需准备固定版本的 C 文件树和清单。IR 下有 LeanSDK-index、Packages-index、Mathlib-index 三个目录。INDEX 存放 Functions.tsv 与 Modules.tsv。大体积输入独立保留，仓库含生成、校验工具与[摘要](../tests/mix/results.json)。以下例子使用 Windows 构建，Linux 可换成 python3 和 build/lean4/lean-c-mix。

```text
python -B tests/leaf/cases.py IR INDEX Leaves
python -B tests/call/cases_call.py IR INDEX Leaves/Leaf.tsv Calls
python -B tests/make/cases_make.py IR INDEX Leaves/Leaf.tsv Calls/Calls.tsv Makes
python -B tests/mix/cases_mix.py IR INDEX Leaves/Leaf.tsv Calls/Calls.tsv Makes/Make.tsv Mix
python -B tests/mix/verify_mix.py win-mix/lean-c-mix.exe Mix Objects
python -B tests/mix/limits_mix.py win-mix/lean-c-mix.exe Mix Limits
python -B tests/mix/mix_catalog.py Mix Objects tests/mix/kit/Index.html.in Index.html
node tests/mix/verify_downloads.mjs Index.html Mix Objects
```

最后一项使用支持 DecompressionStream 和 Web Crypto 的 Node.js，仅对可信的本地生成页执行。需要原生调用测试时，使用带 GNU as、ld 的工具环境运行 `python -B tests/mix/run_mix.py Mix Objects Native`。Linux 环境另传 `--elf`。C 对照的生成入口为 [groups_mix.py](../tests/mix/groups_mix.py)。

两端分别复验 112 批输入的两种目标格式，重组后的目标文件逐字节一致。边界测试各有 13 项有效用例和 230 项负例。查看页核对了 114,500 组 C、对象与汇编、410,682 处重定位和 5,498,719 条指令。
