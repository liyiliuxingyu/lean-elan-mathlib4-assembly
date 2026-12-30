# 从同一套汇编文本重建 Linux 程序

[lean-link-elf](lean-link-elf.s) 用 x86-64 汇编写成。在 Windows x64 或 Linux x86-64 上都能读 ELF64 可重定位目标文件、构建带符号索引的静态库、链接不依赖动态装载器的 Linux 程序。第 141 阶段用 [177 个独立输入](elf-plan.txt)构建 2 个静态库和 38 个程序，再生成 7 个 Elan 入口。程序范围见[链接计划](elf-plan.txt)。其中 `lean` 和 `elan` 实现本项目支持的命令子集。

## 在 Windows 试用

解压 LeanAsm-ELF-Build.zip 到本地可写目录，双击 `Win7-Test.cmd`。新建的 Build-Windows- 目录保留两轮输出及 Report.txt。第一轮从 7 份 COFF 汇编重组 5 个 Windows 程序，随后从 177 份 ELF 汇编生成 Linux 产物。第二轮用第一轮的工具重做。每轮核对 236 个文件，修改过输入或已有同名目标都会导致检查失败。

`Second\Win` 中包括 Windows 汇编器、目标文件读取器、PE 和 ELF 两种链接器及哈希校验工具。Linux 程序保存在 `Second\bin`，需要在 Linux 上运行。自测只用系统命令和包内程序，不改现有的 Elan 配置。Windows 7 x64 兼容性目前由 5 个 PE 的导入表与版本字段静态检查覆盖。请在目标系统执行自测并保留其日志。

例如，从解压目录的命令提示符直接生成一个 Linux 链接器。每个输出路径必须是新文件。

```bat
Windows\lean-assemble-elf.exe Sources\ELF\lean4\link-elf.s linker.o
Windows\lean-assemble-elf.exe Sources\ELF\lean4\pack-sha256.s digest.o
Windows\lean-link-elf.exe --entry _start new-linux-linker linker.o digest.o
fc /b new-linux-linker Linux\lean-link-elf
```

## 在 Linux 试用

解压到允许执行文件的本地文件系统，运行 `sh Linux.sh`。解压工具若丢失了执行属性，可先执行 `chmod +x Linux/*`。如果另有从 Windows 复制过来的 Second 目录，可用 `sh Linux.sh "/path/to/Second"` 逐字节复核全部 224 项 Linux 输出。两台机器上的 7 个 Elan 入口分别为符号链接和文件副本，比较的是实际文件内容。

三份 Linux 初始工具负责组装、还原和链接。脚本用第一轮的三个新工具重建第二轮，并重新核对初始工具的每个字节。接着在独立的 HOME 和 ELAN_HOME 里测试 Elan 的本地链接和代理、正反两条定理、Mathlib 样本及运行时。UInt64 例子将两个参数的低 8 位打包，4660 和 43981 得到 52532。测试环境可只向 PATH 提供 `sh dirname cmp sha256sum mkdir ln cat`。

## 读懂文本和重定位

官方 Lean 4 的代码生成路径可以先产出 C，接着用 C 编译器输出汇编或目标文件。目标文件保留了段、数据、符号和需要链接器填写的地址。优化过程中消失的局部变量名、注释和证明无法通过反汇编补回。

本实验从已构建的 .o 出发。打开 `Sources/ELF/lean4/link-elf.s`，在 `.code` 下面可以读到文件偏移和每一条指令。重定位注记 `# fixup` 指出字段、类型和符号名。`.hex` 保存段表、符号表、重定位表和其他非指令字节。要还原文件请用配套汇编器处理完整的 `.image64` 文本。编辑源逻辑时建议修改[手写源文件](lean-link-elf.s)并重新生成整套对照。

GNU as 可以乱序写出 ELF RELA。带 `SCALAR_ELF` 的读取器在已核对的工作缓冲区内对副本做堆排序，原始记录顺序保持不变。排序后逐条验证符号、边界和字段重叠。另补齐代码中的 32S 和 TPOFF32 标记。[读取器](../lean4/image-layout.inc)对普通 COFF 保留独立的 10 字节记录，对 ELF 使用 24 字节记录。没有把未识别的机器指令作为普通数据放行。

## 直接链接规则

- `--entry SYMBOL NEW-FILE INPUT.o ...` 选择入口。可在末尾附一份带 32 位索引的普通 GNU 静态库。用 `--expect SHA256 SYMBOL NEW-FILE ...` 可以在写入前核对结果。摘要为小写 64 个十六进制字符。已有目标文件拒绝覆盖。
- `--archive NEW.a INPUT.o ...` 和 `--archive-expect SHA256 NEW.a INPUT.o ...` 生成确定性静态库，成员名取自不同的 .o 文件名。支持长名表与大端的符号目录。归档读取器按需要选成员，并重新扫描以解决反向依赖。成员名不会用于磁盘解压。
- `--group PREFIX ... --end-group` 可以隔离具有相同外部符号名的独立前端。以 `-` 表示保留原名。每组按最大对齐值放置只读数据、可写数据和 BSS，组内代码要求字节对齐。前端分别使用 `prop_` 和 `u64_`。缓存读取器把独立的只读字典放在普通只读数据之后。参考结果仍由 GNU ld -r 和 objcopy 提供。
- 支持本项目的普通强符号和局部符号、R_X86_64_64、32、32S、PC32、PLT32，以及独立运行时所用的单个本地执行 TLS 零初始化槽和 TPOFF32。处理 GNU 属性、只读字符串后缀合并、固定格式的 .eh_frame 及非可执行栈标记。只接受受信任的输入，未实现动态库、PIE、通用 GOT、弱符号、链接脚本、任意 TLS 或任意 DWARF。
- 一次最多处理 256 个目标，每个最多 128 个节。输入和输出各有 32 MiB 上限，BSS 上限为 1 GiB。其他上限见[链接器开头](lean-link-elf.s)。只读入对象，按字节生成结果。对无法识别的输入、重复定义、未定义符号及校验不符返回 2。

## 从 Git 源码复现

首次建立对照时需要开发工具。Linux 使用 GNU binutils、Make、Python 3 和常用 shell 工具。这里的对照系统为 Linux x86-64、GNU binutils 2.44。其他版本可能改变具体布局。选择全新的输出目录。

```sh
make -C linux -j2 test-elf-link ELF_OUT=/tmp/lean-elf-kit
```

[导出器](elf_build.py)先用 GNU 工具建立三份初始程序和独立金标准。对照取 GNU ld 的 `-m elf_x86_64 -static --no-undefined -e ENTRY --build-id=none -s` 输出。177 个原始对象足够重建所有程序。原有三份 GNU 中间对象只用于基准，另行验证这三份也能无损回装。生成后可以复制导出目录，在离线机器上反复执行 Linux.sh。只需导出时可改用目标 `elf-kit`。

在 Windows 的开发环境中准备 MinGW-w64 和 Python 3，把 Linux 导出目录按二进制原样复制为 `out-linux`。从仓库根目录运行

```bat
python -B windows/build_elf_link.py --out out-win
python -B tools/elf_package.py --linux out-linux --win out-win --out LeanAsm-ELF-Build.zip
```

[Windows 构建器](../windows/build_elf_link.py)用 GNU 工具引导，再用新工具重组和链接自身。也能用 `--tools` 指定已有的 [Windows 汇编工具](../windows/ASSEMBLY-BUILD.md)。[离线包](../tools/elf_package.py)按路径和内容校验两个平台的文件，保留许可证与指令来源说明。

[独立测试](../tests/elf/check.py)另外核对 96 组输出和 31 次预期拒绝。Linux 命令 `python3 -B tests/elf/check.py build/lean4/lean-link-elf --make Cases` 还会保存对照样本。把 Cases 复制到 Windows 后执行 `python -B tests/elf/check.py out-win/lean-link-elf.exe --use Cases` 可在本机重放相同输入。仅执行脚本在本机生成的固定 Linux 示例。
