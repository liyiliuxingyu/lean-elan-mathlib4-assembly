# 从字段汇编重建 Linux 版 Elan 4.2.4

[验收记录和文件摘要](../tests/elanelf/results.json) · [小包说明](../tests/elanelf/README.txt) · [完整包说明](../tests/elanelf/FULL.txt) · [Windows 构建](../windows/build_elan_elf.py) · [Linux 构建](../linux/build.mk)

第 156 阶段补上 Linux 版上游 Elan 的目标文件、归档和最后的动态链接。可以在 Windows x64 或 Linux x86-64 上得到同一份 ELF。项目中的手写汇编工具、由上游编译产物导出的汇编和官方 Rust 源码有各自的用途。大体积上游材料和离线包保留在构建机，Git 仓库保存程序源码、配方和验收结果。

## 先用哪一个包

把整个包解压到本地可写短路径，核对 SHA-256。Linux 解压后若丢失执行权限，先运行 `chmod +x Linux/lean-*`。只处理可信文件。

| 本地交付物 | Windows x64 | Linux x86-64 | 内容 |
| --- | --- | --- | --- |
| LeanAsm-Elan-Test.zip | `Win7-Test.cmd --batch` | `sh Linux.sh` | 14 个目标文件、Elan 三个上游库、六个两平台工具 |
| LeanAsm-Elan-Full.zip | `Full.cmd --batch` | `sh Linux.sh` | 929 个目标文件、164 个归档和最后的链接，解压与重建共预留 3 GiB |

两边都先用独立引导程序从 5 份 COFF 和 5 份 ELF 汇编重建三对工具。每轮创建新的 Elan 目录，Report.txt 应有五行 PASS。包内不附成品 Elan、输入目标文件、预建 .rlib 或系统动态库。重建脚本不调用 Rust、Python、GCC 或 GNU ld。

Windows 7 SP1 x64 的检查覆盖小包内四个引导程序及重建的三个 EXE。七个文件均为 AMD64 PE32+，系统和子系统版本为 6.1，三个系统库合计 55 个不同导入。目标机仍需执行小包的自测并保留 System.txt、Trace.txt 和 Report.txt。本机运行系统为 Windows x64 10.0.26200.9168。完整包面向现代 Windows 和 Linux，输出的 Elan 在 Linux 运行。

## 从启动指令看两种汇编

Lean 的 C 后端可以先生成 C，之后有两条常用路线。

1. 编译器从 C 输出汇编，再把汇编组装成目标文件。这里用 GCC 14.2 的 `-S` 生成 Native.s。
2. 先编译出 Direct.o，再由本项目读取节表、符号、重定位和代码，生成 Rebuilt.s。这个 `.field64` 文本含有重建整个目标文件需要的字段。它与只展示指令的反汇编清单分开保存。专用汇编器可以把它重新组装成 Restored.o。

在同一份 Rebuilt.lean 上，Lean 直接输出的 C 与延迟编译后由 leanir 输出的 C 一致。Direct.o、Native.o 和 Restored.o 的 3,240 字节完全相同。这个结论限定于样例、编译器版本和构建参数。机器码无法还原全部源级名称、注释或已经擦除的证明项。Elan 本身用 Rust 编写，从 Rust 产生的 ELF 进入第二条路线，保留归档内的 C 对象及工具链元数据。

以 `Assembly/0000.s`（Scrt1.o）里对 main 的引用为例，操作数在目标文件偏移 0x70，属于 R_X86_64_REX_GOTPCRELX。链接前的 `48 8B 3D 00 00 00 00` 读一个内存槽。目标已在程序内定义，链接器可改用 LEA。main 位于 0xBD060，下一条指令位于 0x85543，差值 0x37B1D 的小端序为 `1D 7B 03 00`。最终指令为 `48 8D 3D 1D 7B 03 00`。从完整包和本轮结果生成[观察页](elan_inspector.py)，还可以核对 memcpy、__libc_start_main 和 _DYNAMIC。

```sh
python3 -B tools/elan_inspector.py "$KIT" "$RUN" "$KIT/Inspector.html"
```

KIT 指向解压的 LeanAsm-Elan-Full，RUN 指向刚成功生成的 Elan 子目录。观察页在四组地址上支持模拟偏移，检索 929 个条目，直接打开汇编和清单。

## 三个新工具

| 实现 | 作用和校验 |
| --- | --- |
| [lean-elan-view](../linux/lean-reloc.s) | 只在 `ELAN_TEXT` 模式开启新编码、GNU ELF 标头和 GOT/TLS 重定位。把 LOCK 与实际的原子内存操作合并，把带前缀的间接 TLS 调用当作一条指令。单文件上限为目标 64 MiB、文本 160 MiB。旧 Windows 构建的 206 个文件摘要均保持一致。 |
| [lean-elfar](../linux/lean-elfar.s) | 从 .elfar64 的成员名、符号顺序和从零起算的成员序号重建 GNU 归档。处理大端符号索引、空索引、长文件名和奇数长度填充。计划中没有输入路径，文件路径由调用方指定。写出前核对整库摘要。 |
| [lean-link-elan](../linux/lean-link-elan.s) | 只接受核定的 Elan.emap，再按顺序核对 172 个文件的大小和摘要。根据选节记录定位目标文件，执行[重定位](../linux/elan-rela.inc)，生成[动态表与跳板](../linux/elan-dynamic.inc)。整份 ELF 摘要通过后才创建新文件。 |

```sh
make -s -C linux -j2 test-elan-elf
python3 -B tests/elanelf/check.py build/lean4/lean-elan-view build/lean4/lean-elfar build/lean4/lean-link-elan --layout "$KIT/Layout" --inputs "$RUN/Inputs"
```

Windows 使用 MinGW 的 as、ld 和 Python 3.12，先将工具放到 PATH。省略下方最后两个选项时只做 GNU 构建。提供它们时还会从 COFF 导出汇编，重建全部三个 EXE 并比较两个版本。

```powershell
python -B windows/build_elan_elf.py --out elan-tools --view "$kit\Windows\lean-fieldview.exe" --linker "$kit\Windows\lean-link.exe"
python -B tests/elanelf/check.py elan-tools/Native/lean-elan-view.exe elan-tools/Native/lean-elfar.exe elan-tools/Native/lean-link-elan.exe --layout "$kit\Layout" --inputs "$run\Inputs"
```

源码测试中的小样例独立构造 ELF 和归档。没有本地包时，可以去掉最后的 `--layout` 与 `--inputs`。负例包括非法 LOCK、单独前缀、损坏的重定位、空符号表中夹带代码、错误索引、替换布局、调换输入及覆盖已有文件。两个平台均实测错误输入被拒绝。

## 输入与链接边界

* [Elan 源码](https://github.com/leanprover/elan/tree/227caca133724d5516bee25c2aeb3e609478f2d8)有 68 个文件。对 Cargo.lock 中的 268 个注册表归档逐个核对摘要。使用[固定的 Alpine v3.23 软件包](../tests/elanelf/capture/packages.json)，包含 Rust 1.91.1、GCC 15.2.0 和 GNU ld 2.45.1。原始构建及两次代理验收使用隔离环境，没有宿主磁盘和网络。
* 8 份直接输入、163 个 Rust 库与 libgcc.a 用于本项目的链接。164 个归档含 922 个成员位置和 9,161 个符号索引项。同一文件可出现在多个位置，GNU 追踪中 libgcc.a 又出现了一次。按内容去重后有 929 个目标文件，其中含 163 个 lib.rmeta。GNU 复验还核对加载器和动态库等六项环境输入，共 178 项。
* 929 份汇编共 535,081,146 字节，包含 169,311 条重定位、69,550 条符号记录。执行区共 5,473,547 字节，按 GNU objdump 对照了 1,294,772 条指令和 14,911 个填充条目。所有输入都经过对象、汇编、重建对象、机器码清单的比对，清单中的字节来自目标文件，分界独立核对。
* 最后链接取用 109 个对象的 25,357 个片段。2,848,398 字节输入代码、39,886 字节 GNU 对齐指令和 64 字节 PLT 合计覆盖全部 2,888,348 个可执行字节。链接处理 53,335 条代码和 28,513 条数据重定位，改写 1,616 条 MOV，生成 19,069 条 RELATIVE、167 条 GLOB_DAT 及 3 条 JUMP_SLOT。
* [布局生成器](elan_layout.py)需要 GNU 参考程序和链接映射。布局包含符号绑定、合并常量来源、填充位置以及 1,000,328 字节的非执行元数据，例如程序头、展开表、符号表和调试信息。它不保存 .init、.text、.fini、.plt 中的字节，也不保存完整 .rodata、.data、GOT 或动态重定位表。符号别名和共享字符串存在多个合法地址时，参考结果在候选中选定一个。新版本、新依赖或任意新模块需要重新生成并核定布局。
* 成品需要 musl 加载器、libzstd.so.1、libcurl.so.4、libgcc_s.so.1、libc.musl-x86_64.so.1 及它们的依赖。针对两份重建成品，分别使用独立 ELAN_HOME、本地工具链和无网络环境，检查默认选择、显式 `+asm439`、`elan run` 和错误输入。覆盖 lean、lake、leanchecker、leanc、leanir、leanexport 及 everything 的 264 个 Mathlib 结果。本地七程序工具链中没有 leanmake、leanpkg，两次查询均返回缺少文件。在线下载和升级未进入本次验收。

## 从上游材料重做布局与压缩包

完整复验要用匹配的版本。先在新的隔离开发环境中准备工具链和所有依赖，再关闭网络。请勿在宿主根目录或日常使用的 Elan 配置中运行捕获脚本。

1. 将对应提交的干净文件放在隔离环境的 `/source`，保持 Cargo.lock 不变。在 `/vendor` 放入对应的注册表源代码和 .cargo-checksum.json。可按 [Cargo 的源替换说明](https://doc.rust-lang.org/cargo/reference/source-replacement.html)把 crates-io 重定向到此目录。在客体中准备空的 /out、/tools、/links、/store 和 /tmp。
2. 将 [gcc](../tests/elanelf/capture/gcc) 与 [ld](../tests/elanelf/capture/ld) 分别放到 /tools/gcc、/links/ld，赋予执行权限。确保标准路径仍有原始 /usr/bin/cc 和 /usr/bin/ld。运行 [build.sh](../tests/elanelf/capture/build.sh)，核对输出的版本、锁文件和可执行文件摘要。最终链接选项和每个归档保存在 /captured.tar。
3. 将捕获结果交给[独立验证脚本](elan_capture.py)。程序只读已指定的成员，不会把 tar 的路径直接解压到磁盘。它导出四位编号的目标文件，按目录生成逐项汇编、机器码清单、索引、目标回读与布局。若提供 objdump，应使用支持 ELF64 的 GNU 版本。
4. [准备引导材料](elan_support.py)时，WIN 与 ELF 分别指向 Windows 和 Linux 的 GNU 工具构建目录，SEEDS 指向带 Windows、Linux 两目录的旧包或按[摘要表](../tests/elanelf/pins.json)备齐的启动文件。NOTICES 指向本地许可目录，保留[来源说明](../tests/elanelf/Notices.txt)所列的文本和登记表。只在本地生成大包。

```sh
python3 -B tools/elan_capture.py captured.tar Fresh "$ELF/lean-elan-view" --objdump "$OBJDUMP"
python3 -B tools/elan_support.py "$WIN" "$ELF" "$SEEDS" Support
python3 -B tools/elan_kit.py Fresh/Generated Fresh/Layout Support "$NOTICES" LeanAsm-Elan-Test.zip
python3 -B tools/elan_kit.py Fresh/Generated Fresh/Layout Support "$NOTICES" LeanAsm-Elan-Full.zip --full
```

第一条命令中的查看器按宿主选择，例如在 Windows 使用 `"$WIN/lean-elan-view.exe"`。若只想分析不同版本的捕获文件，可用 [elan_elf.py](elan_elf.py) 单独检查对象和归档。它面向本项目记录的 GNU 布局，遇到新的未支持格式会明确报错。
