# 把汇编生成的初始化函数链接进 Mathlib

[示例](../examples/BinomialRows.lean)导入 Mathlib，用 `Nat.sum_range_choose` 证明任意自然数 n 对应的行和为 2ⁿ。显示程序将输入限制为 0 到 18，便于和手算结果对照。第 5 行的系数是 1、5、10、10、5、1，和为 32。程序独立求和并检查幂次，遇到无法解析的参数或过大的行号以状态 2 退出。定理在 Lean 编译时检查，运行时无需从机器码恢复证明。

## 先复验离线包

仓库保存源码、构建脚本和[结果清单](../tests/init/linked.json)。大包在构建机本地保存。以下命令从仓库根目录运行，离线包的位置按实际路径调整。仅有源码也能执行第一项。第二项支持只传一个平台，直接逐文件核对，期间不运行归档中的程序。

```text
python -B tests/init/archive_checks.py
python -B tests/init/check_release.py --windows LeanAsm-Studio-166-x64.zip --linux LeanAsm-Mathlib-166-x64.tar.gz
```

### Windows x64

解包后在 LeanAsm 目录打开 `Open-Rows.cmd`。运行 `Test-Rows.cmd --batch` 检查静态库、Lean 编译、两条组装路线和运行输出，预期有 4 行 PASS。运行 `Test.cmd --batch` 复验原窗口的 5 项检查。每次选一个可写的新目录。详细用法见[套件说明](../windows/initializers/README.txt)。

在 Lean-Builder 目录复验两条路线时使用同一份源码。

```bat
LeanFieldBuild.exe examples\BinomialRows.lean FromFields
LeanFieldBuild.exe --clang examples\BinomialRows.lean FromIntel
fc /b FromFields\Program.o FromIntel\Program.o
fc /b FromFields\Program.exe FromIntel\Program.exe
FromFields\Program.exe 0 5 12 18
```

第一条路线从 C 编出 Direct.obj，再用 .field64 记录节、符号、重定位和内容，重新组装成 Program.o。另一条从 C 输出 Intel 语法的 Program.s，再组装为 Program.o。汇编文本用途不同，最终对象和可执行程序已逐字节比较。Program.disasm.txt 适合查机器指令。

完整套件需要现代 Windows。Windows 7 SP1 x64 使用根目录的 Win7-Test.cmd，调用随包的独立工具。其 10 个 PE 文件通过系统版本及 3 个 DLL、55 个导入函数的静态核对，8 项自测在 Windows 11 x64 通过。静态检查不保证目标机器上的运行结果，目前未在 Windows 7 上执行。

### Linux x86-64

解压 tar.gz，进入 LeanAsm-Mathlib，执行 `sh Test.sh --verify`。在断网的 Linux 虚拟机内，随包 [Test.sh](../linux/initializers/Test.sh) 运行时所需文件已执行 5 项检查。全部 63 个文件另由构建机逐个复验。Linux 动态库来自运行环境，见[环境和示例](../linux/initializers/README.txt)。[重新链接脚本](../linux/initializers/Relink.py)用固定 LLVM 和 Alpine sysroot 组装 Program.s、Probe.s 并链接三个程序。发布记录来自 Windows 上的交叉链接和 Linux 中的运行。

## 重建合并库

依照[第 165 阶段](C-INIT.md)生成 Init、Objects、Graph。保留 [Linux 的原生归档和运行库](../linux/FULL.md)及匹配的 Windows 归档。下面的 WinNative 和 LinuxNative 分别表示两端原始的 Native 目录。Runtime 里需要原版 Linux platform.o，构建时不要覆盖它。

```text
python -B tools/init_archive.py coff WinNative/libLeanAsm.a Init/Init.tsv Objects Objects/Results.json NewWin
python -B tools/init_archive.py elf LinuxNative/libLeanAsm.a Init/Init.tsv Objects Objects/Results.json NewLinux --platform Runtime/platform.o
```

两份新库各含 45,969 个成员，包括 12,115 个原成员和 33,854 个新成员。库外 6 个入口属于独立程序。工具保留旧成员的节布局和展开资料，为被替换的旧符号追加私有用途的新名称，在公开索引中把原名指向新对象。它会拒绝仍被保留节直接引用的旧入口。Linux 的 platform.o 也要同步处理 `initialize_Init_System_Platform` 和 `meta_initialize_Init_System_Platform`。链接时开启无用节回收，验证脚本拒绝仍引用旧入口的链接映射。

原始定义数、重写数和最终链接数分别统计。两个 Mathlib 示例各自链接 33,402 个新函数。此前受控图中的 32,448 个入口全部在内，另有 954 个。本次运行使用正常的运行库与原有依赖，2,178 个先前由测试桩提供的目标都已在映射中找到。合并库保持 549,439 个 Windows 公开索引项或 540,792 个 Linux 公开索引项。旧成员的已改名函数体仍在库中，因此不能把归档大小等同于最终映像大小。

## 核对成品及真实运行

先使用 LLD 链接，保存对应的映射文件。下面以 Linux 的 Binomial 为例。校验工具从固定对象还原机器码，按映射中各符号的最终位置重算相对地址，比较成品代码，另查私有标志与 Windows 展开表。

```text
python -B tests/init/verify_image.py Binomial Binomial.map Init Objects Rows --graph Graph --elf
python -B tests/init/observe_init.py generate Rows Entries.inc
```

把 [Guard.s](../tests/init/Guard.s) 复制为 Probe.s，与 Entries.inc 放在一起。按 [Relink.py](../linux/initializers/Relink.py) 中的 Observe 步骤组装后，使用相同的静态库、运行库、启动对象和链接设置。对这个新程序再次验证，随后在目标系统上执行。必须使用匹配的入口清单与这个项目生成的精确代码布局。

```text
python -B tests/init/verify_image.py Observe Observe.map Init Objects Probe --graph Graph --elf
./Observe > Snapshots.txt
python -B tests/init/observe_init.py audit Rows Probe Snapshots.txt Graph History
```

Windows 去掉 `--elf`，使用 Win64 的对象与映射，为 Probe.s 最前面增加 `.set WIN64, 1`，在 cmd 中以二进制兼容的重定向保存输出。五次采样分别位于启动参数准备后、lean_initialize 后、两次 Init 后、第一次 Mathlib 后和第二次 Mathlib 后。置位数为 0、6,994、6,994、33,402、33,402。Observed.tsv 在两个系统上逐字节相同。标志记录经过的入口，不能替代 Lean 对证明的检查。

若要使用 [Windows 套件打包脚本](studio_init.py)，传入原版 154、165 离线包、NewWin 和检查目录。检查目录中的 Basic、Rows、All、Linux、WindowsTest、LinuxTest 各存放上面验证器的 Results.json，分别对应条件示例、杨辉三角、Everything、Linux Everything 和两个观测程序。WindowsHistory、LinuxHistory 各存放 Guard-Counts.json 和 Observed.tsv。

```text
python -B tools/studio_init.py LeanAsm-Studio-154-x64.zip LeanAsm-Init.zip NewWin Checks LeanAsm-Studio-166-x64.zip
```

## 统计边界

编译器已经能独立生成 517,741 个 C 定义中的 318,928 个。第 166 阶段检验其中一部分在真实程序中的使用，没有重复增加累计数。尚有 198,813 个定义需要继续处理。完整程序使用原始 Lean、Elan、LLVM 与运行库组件，不能把目标文件可逆重组表述为所有上游算法均由人工重新编写。
