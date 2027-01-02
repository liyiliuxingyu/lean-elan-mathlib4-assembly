# 从 Lean 生成的 C 到 x86-64 函数体

先打开便携包中的 `Index.html`，在左栏搜索 `AddConstMap`。选择 16053 可看到一个闭包怎样保存加法运算，选择 16052 可以看到首次初始化和后续调用。16055 同时包含闭包和构造对象。点击 Windows 或 Linux 可切换寄存器分配、栈参数和目标格式。

## Windows 离线自测

将完整的 `LeanAsm-Body.zip` 解压至可写的短路径，进入 `LeanAsm-Body`。只运行以下命令无需安装 Lean、C 编译器或 Python。所有结果保存在新目录中。

```bat
Pick.cmd 16055
Win7-Test.cmd --batch
Win7-Full.cmd --batch
```

第一条命令输出同一入口的 `Input.c`、两份 `.o`、可汇编的 `.s`、带文件偏移和重定位的 `.txt` 以及完整字段表示 `.field64`。第二条命令每个平台抽查 1,052 个函数。第三条命令每个平台重编 35,356 个函数。全部步骤通过后，报告含八行 PASS。

在 Windows 7 SP1 x64 上请先运行快速自测，再运行完整自测并保留 `Check-*\Report.txt`。静态检查覆盖 21 个 Windows 程序、3 个系统 DLL 和 55 个导入。尚无 Windows 7 实机或虚拟机运行记录。旧浏览器如无法打开离线目录，可以用 `C\Body.tsv` 查编号，直接运行 `Pick.cmd`。完整 SDK 单独验收。

## Linux 离线自测

在同一个便携包目录中执行 `sh Linux.sh`。如果解压工具未保留权限，先运行 `chmod +x Linux/lean-* Linux/Direct* Linux/Recovered*`。两个平台的自测都从字段表重建 Windows 和 Linux 编译器，再在本机生成 COFF 与 ELF。只有本机格式的程序会被执行。

## 验证整个便携包

在源码根目录使用 Python 3.11 或以上版本执行以下命令。先比对归档大小和 SHA-256，再校验全部文件、权限、查询记录、C 输入、两种汇编和目标文件的批次摘要。检查过程不会执行包内二进制。

```sh
python -B tests/body/check_kit.py LeanAsm-Body.zip
```

归档共 184 个文件，压缩后 57,559,902 字节，解压后 223,120,393 字节。SHA-256 为 `c02d9b92622196cb383475aa1508e4a0407822c4b4873e6e9b7b345ddd35aa11`。源码仓库保留重建程序、清单和 [验收结果](../tests/body/results.json)，大型输出单独保管。

## 编译单个函数

以下命令在便携包中运行。编号从 0 开始，输入分成 70 批，每批最多 512 个定义。16055 对应第 031 批的第 183 项。

```bat
Windows\lean-c-body.exe --pick 183 C\C031.bin Input.c
Windows\lean-c-body.exe --coff Input.c Win.o
Windows\lean-c-body.exe --recover Win.o Win.s
Windows\lean-c-body.exe --assemble Win.s Back.o
Windows\lean-c-body.exe --asm-coff Input.c Direct.s
fc /b Win.o Back.o
fc /b Win.s Direct.s
Windows\lean-fieldview.exe list Win.o Win.txt
```

Linux 主机使用 `Linux/lean-c-body` 和 `cmp`。目标参数换成 `--elf` 和 `--asm-elf` 即可生成 ELF。批处理模式在命令名中加入 `batch-`，例如 `--batch-coff`。每条记录前置 4 字节小端长度，单条最多 256 KiB，输入文件最多 8 MiB。

`--recover` 只处理本编译器的规范对象。单纯的反汇编指令常常缺少符号、数据节、重定位和 Windows 栈展开信息。这里的 `.s` 保留重新汇编所需的伪指令。`lean-fieldview` 的 `dump` 和 `build` 可保存及还原对象的原始字段。`list` 用于阅读实际机器指令。以上操作不能恢复原始证明或 Lean 源文件。

## 从源码构建与复验

Windows 使用 x86-64 MinGW GNU as 和 ld。Linux 使用 x86-64 GNU Make、as 和 ld。

```sh
python -B windows/build_body.py --out build/body-win
make -f linux/build.mk c-body BUILD_DIR=build
```

在仓库根目录重建记录时，`IR` 应包含三个来源的 `*-index` 目录，`Index` 应包含固定版本的 `Functions.tsv` 和 `Modules.tsv`。已有便携包时，可直接用其中的 `C` 目录作 `Inputs`。输出目录必须尚不存在。

```sh
python -B tests/body/cases_body.py IR Index Inputs
python -B tests/body/round_body.py build/lean4/lean-c-body Inputs Objects
python -B tests/body/limits_body.py build/lean4/lean-c-body Inputs Bounds
python -B tests/body/verify_body.py Inputs Objects elf Audit --gas as --llvm clang
python -B tests/body/run_body.py Inputs Objects Runtime --elf
python -B tests/body/fields_body.py build/lean4/lean-fieldview Objects Fields
python -B tests/body/catalog_body.py Inputs Objects Fields Index.html
```

字段工具可通过 `make -f linux/build.mk fieldview BUILD_DIR=build` 构建。Windows 使用 `build/body-win/lean-c-body.exe`，将 `elf` 改为 `coff`，运行测试时去掉 `--elf`。如需两条 C 编译对照路线，在 `run_body.py` 命令中加入 `--cc clang --cc gcc --include LeanSDK/include`。运行前请确认工具来自匹配的 x86-64 工具链。

`tools/body_kit.py` 接受两个原生编译器构建目录、前期工具目录、原生测试记录目录、Inputs、Objects、含许可证的 IR、离线网页和新 ZIP 路径。各文件均受 [固定清单](../tests/body/kit/pins.json) 约束。测试记录目录的 Windows 和 Linux 子目录包括各自的验证表、运行记录与第 069 至 072 组的程序，根目录还包含示例的两份字段表和两份指令表。

## 范围和约束

这批 35,356 个定义来自 4,578 个模块，其中 Mathlib 占 19,305 个，Lean SDK 占 14,784 个，依赖包占 1,267 个。静态库包含其中 35,353 个入口，另有 2 个位于 LeanIR，1 个位于 Leanc。对固定清单的累计覆盖为 378,958 / 517,741，约 73.19%。该比例仅反映这份 Lean 生成 C 函数清单。Elan 和运行时的移植进度另计。

编译器识别以对象指针传值、具有单一直线控制流的受支持定义。输入必须来自匹配的 Lean 4.39 编译链并附必要的静态声明。它处理字段、引用计数、自然数常量、闭包、对象分配、模块数据、按需初始化、直接调用和闭包应用。Windows 使用 RCX、RDX、R8、R9 和栈，Linux 使用 RDI、RSI、RDX、RCX、R8、R9 和栈。每个 Windows 函数附栈展开记录。

固定 SDK 关闭 mimalloc。构造对象的分配要调用 `lean_inc_heartbeat`，并在对象前保存 8 字节大小字段。闭包仍按普通对象分配。跨模块的私有数据要在所属对象里建立别名，避免复制一次性初始化的状态。单个目标文件还依赖匹配的 Lean 运行时、其他函数和数据。

每种格式的检查均覆盖 188,019 个重定位和 125,336 处直接调用。Windows 代码共 10,559,937 字节，Linux 代码共 10,827,066 字节。两种主机的 560 个批次文件摘要一致。另有 21 个有效调用检查和 147 个负例。五个复用同一驱动的旧编译器在两个平台重建后，目标文件都保持逐字节一致。

受控测试把所有定义分成 144 组，替代外部接口，核对传参、内存和调用顺序。每条路线共 212,136 次试验，包含 697,969 次调用与 1,375,222 次字段检查。Windows 比较直接目标、GNU as、Clang 和 GCC，Linux 比较直接目标和 GNU as。便携包内含其中 985 个函数的可执行样例。完整静态库中的实际链接与真实 Lean 运行结果另行记录。
