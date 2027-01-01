# 追踪 Lean 模块初始化与汇编

`lean-c-init` 处理 Lean 4.39 生成的一类初始化函数。向它提供一个 C 函数片段，可以得到 Windows AMD64 COFF、Linux x86-64 ELF，或任一目标的 Intel 语法 GNU 汇编。编译器本身用汇编实现。示例中的 `.o` 仍需运行库和依赖定义才能链接。

## 打开本地离线包

把 `LeanAsm-Init.zip` 完整解压到可写目录。用支持 DecompressionStream 的浏览器打开 `Index.html`。网页使用已校验的数据生成下载文件，命令行直接从 C 重新编译。

| 编号 | 入口 | 观察点 |
| ---: | --- | --- |
| 4 | Init.BinderNameHint 的 meta 入口 | 没有依赖时的标志位与成功返回 |
| 21223 | Mathlib.Data.Nat.Basic | 10 次调用中有 9 个不同目标，前两次都是 Init |
| 23121 | Mathlib.GroupTheory.GroupAction.Hom | 与第 164 阶段证明样例属于同一模块 |
| 8612 | Mathlib | 保留原始顺序的 8,808 次调用 |

在 Windows 上双击 `Pick.cmd`，默认是 21223。新的 `Function-...` 目录中有 `Input.c`、两种格式的目标、从目标恢复的汇编、重组后的目标。命令行也可在空目录内直接使用下面的参数。工具拒绝覆盖现有输出。

```bat
Windows\lean-c-init.exe --pick 45 C\C043.batch Input.c
Windows\lean-c-init.exe --coff Input.c win.o
Windows\lean-c-init.exe --recover win.o win.s
Windows\lean-c-init.exe --assemble win.s win-again.o
fc /b win.o win-again.o
Windows\lean-c-init.exe --elf Input.c linux.o
Windows\lean-c-init.exe --asm-elf Input.c linux.s
Windows\lean-c-init.exe --assemble linux.s linux-again.o
fc /b linux.o linux-again.o
```

`--recover` 识别本工具生成的规范对象。它保留本格式所需的符号、代码、重定位和节信息。不能借此找回任意目标的 C 源码或 Lean 证明。编译器接受的具体语法见[提取器](../tests/init/cases_init.py)。输入上限 8 MiB，依赖最多 9,216 次，标识符最长 192 字节。批文件使用小端 32 位长度和对应的字节串，最多 512 条一批。按 `Init.tsv` 的 batch 和 item 定位，大模块会提前切批。

## 看一次调用

第一次进入先写私有标志，再按 C 中的次序执行启动钩子和依赖。再次进入时直接返回成功。发生错误会原样返回错误对象，标志保留。正常依赖结果按引用计数释放。Win64 通过 CL 传入 builtin，预留调用空间并写出展开记录。System V 通过 DIL 传入，访问私有标志用 PC 相对重定位，外部调用用 PLT32。分配逻辑按本项目固定版本的非 mimalloc 运行库布局生成。

原始样本共 517,741 个函数定义。在 36,354 个初始化入口里，本阶段支持 33,860 个，分属 12,118 个模块。其余 2,494 个不满足语法条件，其中包括构造全局常量的入口。与前四种编译器按名称去重后累计 318,928 个，仍有 198,813 个待处理。此数只衡量项目汇编编译器能独立处理的 C 函数定义数量。

## 从源码构建

从仓库根目录运行。Windows 构建需要 Python 和 x86-64 MinGW-w64 的 GNU 工具。每次复验请选择新的输出目录。

```bat
python -B windows/build.py --tests --with-linker --out win-base
python -B windows/build_reloc.py --fieldview --out win-view
python -B windows/build_init.py --out win-init --view win-view/lean-fieldview.exe --linker win-base/bin/lean-link.exe
```

Linux 构建使用 `make -C linux -j2 init-fields`，输出为 `build/lean4/lean-c-init`。以下复验命令中的 Windows 编译器路径可换成该文件。IR 下有 LeanSDK-index、Packages-index、Mathlib-index。INDEX 含 Functions.tsv 与 Modules.tsv。输入索引与每个对象的指纹见[实测记录](../tests/init/results.json)和离线包的 Results.json。

```text
python -B tests/init/cases_init.py IR INDEX Init
python -B tests/init/verify_init.py win-init/lean-c-init.exe Init Objects
python -B tests/init/limits_init.py win-init/lean-c-init.exe Init Limits
python -B tests/init/init_catalog.py Init Objects tests/init/kit/Index.html.in Index.html
node tests/init/verify_downloads.mjs Index.html Init Objects
python -B tests/init/run_init.py Init Objects Native
python -B tests/init/graph_init.py Init Objects Graph
```

Node.js 需支持 DecompressionStream 和 Web Crypto。只对可信的本地生成页运行脚本。最后两项需要 GNU as 和 ld，Linux 另加 `--elf`。Windows 的 C 对照可先运行 `python -B tests/init/groups_init.py Init Sources`，用 Clang 和 GCC 分别把 24 个 BlockNN.c 编译成同名 .o，放入不同的目录。使用匹配的 Lean 头文件、C11、`-O1 -DNDEBUG -fno-ident -fno-asynchronous-unwind-tables -fno-unwind-tables`。对照目录用 `--controls ClangDir GccDir` 传给最后两条命令。

## 如何理解验收结果

1. 在两个系统上各处理 68 批。两种目标格式合计 67,720 组 C、目标和汇编，18,258,405 字节机器码，821,200 处代码重定位。独立脚本重新计算对象布局及每个字节，另用 GNU as 检查汇编输出。边界测试各通过 15 组有效输入和 224 组负例。
2. 独立函数测试采用受控的依赖和分配器。每个函数在 5 个场景中都调用两次，每种构建共 338,600 次。比较了 Windows 直接生成、GNU as、Clang、GCC 四种构建和 Linux 前两种构建。
3. 从 Mathlib 总入口运行受控图，成功路径访问 32,448 个新函数、进行 143,174 次依赖调用。2,178 个外部目标使用测试替身。三种错误场景在第一、中间和最后一个外部调用处注入错误并检查重入。离线包的 Direct、Assembled、Clang、GCC 演示使用这个测试。这个测试不构造全部数学库常量。
4. 另在 Windows 上运行 `python -B tests/init/runtime_init.py Init Objects SDK RuntimeTest`。SDK 指向匹配的官方 Lean 工具链，需有 include、bin 和 lib/lean。用官方库、直接生成对象、回编对象各测 Init.Prelude、Init.BinderNameHint、Init、Std、Lean、Lake 六个入口。对后两种构建核对链接映射和 PE 导入表，确认本地有 7,368 个定义，另有 1,179 个初始化入口从官方 DLL 导入。每个入口用独立进程检查首次调用、再次调用及结果释放。
5. Windows 双击 `Win7-Test.cmd` 做快速复验，两种格式各处理 1,696 个函数。完整复验运行 `Win7-Test.cmd --batch --full` 或 Linux 的 `sh Linux.sh`，应有 8 行 PASS 和退出码 0。Windows 7 SP1 x64 已检查 PE 和导入表，仍需实机或虚拟机验证。真实 SDK 测试依赖官方工具链，独立自测无需安装它。
