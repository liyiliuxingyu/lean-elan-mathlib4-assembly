# 直接编译全局对象访问

第 171 阶段增加 [lean-c-global.s](../lean4/lean-c-global.s)。它用 x86-64 汇编解析一个受限的、由 Lean 4.39 生成的对象指针函数。Windows 和 Linux 版本都能生成 AMD64 COFF 与 ELF64，程序本身无需 C 运行库。相关代码分为[解析](../lean4/global-parse.inc)、[指令和可读汇编](../lean4/global-code.inc)及[目标文件与重定位](../lean4/global-object.inc)。

## 在便携包中试用

打开 `Index.html`，输入编号、模块或函数名。初始页面显示 14384。下载的 C 是该函数的编译输入，含必要的配套声明。汇编和目标文件均来自保存的实际输出。链接后的机器码根据逐函数程序的地址表恢复并与镜像内代码的 SHA-256 核对。

- Windows 下运行 `Pick.cmd 14384`，或双击 `Pick.cmd` 后输入编号。直接运行 `Win7-Test.cmd` 可完成 3 批抽查和全部受控调用。双击 `Win7-Full.cmd` 或使用 `Win7-Test.cmd --batch --full` 复验 30 批、两种格式。
- Linux 下运行 `sh Linux.sh`。若解压工具没有保留权限，先执行 `chmod +x Linux/lean-* Linux/Direct* Linux/Recovered*`。
- 在 x64 本机和离线 QEMU Linux 环境各做了完整复验。Windows 7 x64 的静态检查涵盖 37 个随包程序及自测重建的程序，共 3 个系统 DLL、55 项不同的导入。系统版本字段为 6.1。Windows 7 实机和整套 SDK 的兼容性仍需另验。

编号从 0 开始。每 512 条一批，最后一批 163 条。14383 是第 28 批中的第 47 条。以下命令在便携包根目录生成新文件，目录须可写。

```sh
x=./Linux/lean-c-global
"$x" --pick 47 C/C028.bin Example14383.c
"$x" --coff Example14383.c Windows14383.o
"$x" --elf Example14383.c Linux14383.o
"$x" --recover Linux14383.o Linux14383.s
"$x" --assemble Linux14383.s Linux14383-again.o
cmp Linux14383.o Linux14383-again.o
```

`--asm-coff` 和 `--asm-elf` 从 C 直接生成汇编。加前缀 `--batch-` 可处理多个以小端 u32 标记长度的输入。单条上限 64 KiB，批量最多 512 条、总输入 4 MiB。解码器只接受该工具生成的规范格式，重建后比较所有字节。程序拒绝写入已存在的目标。返回值 2 表示参数错误，3 表示读写错误，4 表示格式或函数不受支持，5 表示超限。

## 为什么同样的类型转换会产生不同指令

| 编号 | 来源 | 真实含义 | 关键指令 |
| --- | --- | --- | --- |
| 9301 | Mathlib.Dynamics.Flow | 静态声明把指针绑定到一个具体对象 | `lea rax, [rip+…]` |
| 10690 | Mathlib.Logic.Equiv.Defs | 导出的变量保存对象指针 | `mov rax, [rip+…]` |
| 118 | Init.Data.Random | 转换后的 `l_stdRange` 也要读取指针 | `mov` |
| 14383 | Mathlib.Topology.Defs.Filter | 实测访问时状态已经是 1 | 比较状态后直接读取 |
| 14384 | Mathlib.Topology.Defs.Filter | 实测首次访问时状态为 0 | 跳转到 `lean_obj_once_cold` |

提取器要求静态声明精确匹配对应的存储名。单独的类型转换不能证明可以取地址。若输入中省略该声明，编译器按导出指针处理。只有固定版本中已验证的模块适用。一次初始化的函数先读取令牌低 32 位的状态。状态为 1 时读取缓存，否则按 Win64 或 System V AMD64 ABI 向 Lean 运行时传递存储地址、令牌和初始化回调。入口没有栈帧，冷路径使用尾跳转。并发访问与同步仍由匹配的 Lean 运行时负责。

编译语料的函数体只声明一个局部对象指针、赋值并返回。参数必须是互异的对象指针且不会被读取。允许 0 至 64 个参数，实际最多 29 个。局部名最多 768 字节，函数名最多 2,047 字节，全局基础名最多 1,023 字节。没有预处理器或通用 C 语义。外部模块、对象和回调不在单个目标文件内。

## 从仓库构建与复验

使用新的输出目录。Windows 需 Python 3.10 或更新版本及 MinGW-w64 GNU binutils。Linux 使用 GNU make 和 GNU binutils。两个宿主都可运行相同的 Python 复验程序。

```powershell
python -B windows/build_global.py --out build/global
python -B tests/global/verify_global.py build/global/lean-c-global.exe LeanAsm-Global/C work/global-win
python -B tests/global/limits_global.py build/global/lean-c-global.exe LeanAsm-Global/C work/limits-win
python -B tests/global/run_global.py LeanAsm-Global/C work/global-win work/native-win
python -B tests/global/verify_release.py LeanAsm-Global.zip work/global-win
```

```sh
make -C linux c-global
python3 -B tests/global/verify_global.py build/lean4/lean-c-global LeanAsm-Global/C work/global-linux
python3 -B tests/global/limits_global.py build/lean4/lean-c-global LeanAsm-Global/C work/limits-linux
python3 -B tests/global/run_global.py LeanAsm-Global/C work/global-linux work/native-linux --elf
python3 -B tests/global/verify_release.py LeanAsm-Global.zip work/global-linux
```

若有[固定源码与索引](../verification/inventory/README.md)，可用 `python3 -B tests/global/cases_global.py IR_ROOT INDEX_ROOT NEW_INPUTS` 重做提取。输入目录分别含三组 `*-index` 目录和 `Modules.tsv`、`Functions.tsv`。程序校验全部 12,120 个模块的内容摘要，选出 2,093 个模块的 15,011 个函数，校验归档及独立的模块声明。增加 2,737 个 LeanSDK、12,022 个 Mathlib 和 252 个依赖包函数。按名字与原有 328,591 个去重，合计 343,602 / 517,741。详细摘要见 [results.json](../tests/global/results.json)。

## 完整静态库

将第 169 阶段的两份库分别作为输入，不要修改原库。便携工具包不含这两份大型库。以下示例使用前面生成的任一完整双目标结果目录。

```sh
python3 -B tools/global_archive.py coff Win169/libLeanAsm.a LeanAsm-Global/C/Global.tsv work/global-linux work/win-lib
python3 -B tools/global_archive.py elf Linux169/libLeanAsm.a LeanAsm-Global/C/Global.tsv work/global-linux work/linux-lib
```

每份原库有 55,632 个成员。构建器在 2,093 个原模块中给已有对象、令牌、回调增设 19,523 个指向同一节与同一偏移的别名，另有 29 个公开指针直接按原名引用。旧入口改名，原模块中 130 处引用改指新入口。每个新目标都单独入库，合计 70,643 个成员。目标文件仍需链接到对应的模块、Lean 运行时和平台依赖。

[Live.s](../tests/global/Live.s) 与 [live_global.py](../tests/global/live_global.py) 生成的地址表配合使用。用 `table Global.tsv Init.tsv Globals.inc` 生成表，Windows 汇编时定义 `WIN64=1`。和完整库及运行时链接并保留 LLD 映射后，用 `observe Global.tsv Execution.txt Observed.tsv` 读取原程序的标准输出。对每个入口调用两次，检查它返回的对象、原存储和状态。不能事先清空已初始化的对象。用 `linked_global.py EXE MAP Global.tsv OBJECTS OUT --full` 核对内存镜像中的全部指令和 38,012 个重定位目标，Linux 再加 `--elf`。普通样例去掉 `--full`，只检查进入程序的部分。

| 运行记录 | Windows x64 | Linux x86-64 |
| --- | ---: | ---: |
| 逐函数程序包含的入口 | 15,011 | 15,011 |
| 逐函数程序实际调用 | 30,022 | 30,022 |
| 首次访问需初始化 / 已就绪 | 4,830 / 2,837 | 4,830 / 2,837 |
| 取地址 / 读取指针 | 7,265 / 79 | 7,265 / 79 |
| 普通 Mathlib、二项式、平移程序各保留 | 8,039 | 145 |
| 闭包程序保留 | 153 | 0 |

普通样例的数字只代表链接后保留的函数。各程序的执行次数不能据此推断。首次访问状态也取决于初始化与调用顺序。两端受控测试分别运行 60,044 次调用、15,334 次冷路径，Windows 比较直接目标、GNU as、Clang 与 GCC，Linux 比较直接目标和 GNU as。该测试使用受控回调，与完整运行时的 30,022 次调用分开统计。
