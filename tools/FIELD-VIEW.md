# 第 153 阶段 · 从 Lean 到机器码

[示例源码](../examples/ConditionDemo.lean) · [验收数据和 SHA-256](../tests/fieldview/results.json) · [第 152 阶段的链接步骤](FIELD-LINK.md) · [字段汇编格式](FIELDS.md)

## 从哪一步开始

| 目标 | 本地压缩包 | 入口 |
| --- | --- | --- |
| 在现代 Windows 上编译 Mathlib 示例 | LeanAsm-Field-Studio-x64.zip | `Open.cmd` 打开窗口，`Test.cmd --batch` 自动比较 |
| 不安装 Lean，核对目标文件 | LeanAsm-Field-Inspect.zip | Windows 运行 `Win7-Test.cmd`，Linux 运行 `sh Linux.sh` |
| 查看 Windows 机器码和重定位 | LeanAsm-Listings-Windows-x64.zip | 解压后打开 Index.html |
| 查看 Linux 机器码和重定位 | LeanAsm-Listings-Linux-x64.zip | 解压后打开 Index.html |
| 复验 Linux 的七个程序和外部 C 编译器 | LeanAsm-Linux-Compiler-Check.zip | 备好第 152 阶段输出与匹配的 musl 工具链，运行 `sh Check.sh` 并传入两个目录 |

Git 仓库保存源码、配方和验收数据。大文件留在本地，完整解压到可写短路径。先核对 ZIP 摘要，只对可信输入运行编译器。新输出目录必须尚未存在。新版本不改写旧包。

## 同一程序，两条编译路线

Lean 4 编译器的大量代码使用 Lean，内核和运行时有 C++ 实现。Elan 的上游实现用 Rust。官方 Lean 的 C 后端可以把通过检查的模块编译成 C，再由目标平台工具链编译成机器码。链接阶段负责安排地址、处理外部符号并生成可执行文件。

| 步骤 | 先生成目标文件 | 先生成汇编 |
| --- | --- | --- |
| 共同起点 | Lean 检查并编译为 C | Lean 检查并编译为 C |
| 生成文件 | Clang 输出 Direct.obj | Clang 用 `-S` 输出 Intel 语法的 Program.s |
| 得到汇编 | 手写工具从 COFF 导出 .field64 的 Program.s | 使用编译器输出的文本 |
| 重新组装 | 用 lean-fieldview 生成 Program.o，逐字节比较 Direct.obj | 组装 Intel 文本，比较 Program.o |
| 继续 | 生成地址与指令清单，按需链接 | 生成地址与指令清单，按需链接 |

在开发包 Lean-Builder 目录执行下面的命令。更多选项见 [Studio.txt](../tests/fieldview/Studio.txt)。

```bat
LeanFieldBuild.exe examples\ConditionDemo.lean FromFields
LeanFieldBuild.exe --clang examples\ConditionDemo.lean FromClang
LeanFieldInspect.exe FromFields\Program.o Compare
LeanFieldInspect.exe --compare FromFields\Program.o FromClang\Program.o
LeanFieldInspect.exe --assemble-native-only Compare\Program.s Again
```

脚本 [Field-Test.cmd](../windows/Field-Test.cmd) 在隔离目录中运行两条路线。它先比较 .lean、.olean、C、.o、指令清单和 .exe，确认两份 Program.s 确实不同。随后运行固定摘要的示例，核对八组输出及掩码 150 和 40、拒绝数字 8 和错误证明，并测试窗口预览。

两条路线对这个示例给出完全相同的目标文件和程序。更换源码、编译器、目标系统或编译选项后应重新验证。证明只检查 Lean 中定义的布尔模型，机器码行为另行测试。原来的注释、宏和证明无法从目标文件恢复。

- Windows 示例对象为 `89a1ada1a29ac0d76a1c421f5af51c5b00a92cb970615e44a3b2ad51aa4e1842`。
- 两份 Windows 程序相同，摘要为 `90d88801a783e0aa7db79a81b1f7201206a503ececed2d83351f625af90ec859`。
- 新的比较命令检查整个对象，包括 COFF 时间戳。比较只表示字节是否相同。要检查文件结构并还原，请使用 `--inspect`。在编译窗口直接载入 .o 时会做三文件往返，独立查看器另附指令清单。

## 汇编查看器与精确往返

[查看器核心](../lean4/field-view.inc) 与 [批处理](../lean4/table-stream.inc) 共享已有对象格式和指令边界检查。Windows 使用 AMD64 COFF，Linux 使用 ELF64。两种宿主都能读取两类目标文件。Program.s 里的 .field64 记录包括节、符号、重定位、数据字段和填充。普通 GNU as 无法直接读取这种项目格式。清单的列依次是文件偏移、十六进制字节、指令或数据指令及可选的 fixup。调用目标还需结合重定位记录解释。

```text
lean-fieldview dump input.o input.s
lean-fieldview build input.s restored.o
lean-fieldview check restored.o input.s
lean-fieldview list restored.o listing.txt
lean-fieldview list-all input.objs output.views
```

批量输入以 LEANOBJS 开头，输出以 LEANVIEW 开头，随后是两个小端 32 位字段，分别表示条数与保留零值。每条记录为 32 位长度和该长度的内容。[独立检查器](../tests/fieldview/project.py) 从原始对象取字节，再用 .field64 中的偏移确定范围。代码还包括十个内嵌字符串。指令长度限制只用于指令。

| 目标平台 | 对象 | 无代码段 | 指令 | 重定位标记 |
| --- | ---: | ---: | ---: | ---: |
| Windows | 16,709 | 691 | 87,584,540 | 14,898,037 |
| Linux | 12,295 | 4 | 84,464,183 | 14,701,794 |
| 合计 | 29,004 | 695 | 172,048,723 | 29,599,831 |

每个平台有 12,120 个模块，其中 8,803 个为 Mathlib。两种宿主对 189 批结果给出相同文本。清单还包括运行时、启动文件，以及 Windows 的 Elan 和库对象。完整的对象往返可以保留所有原始字节，统计的指令来自已标为代码的范围。该范围不等于手写实现了全部上游编译逻辑。

在浏览包中打开 Index.html，选择 Mathlib.Data.Bool.Basic。Windows 中输入偏移 0x680，Linux 中输入 0xf1。指令起点分别为 0x67f 和 0xf0，第二个字节从 44 到 45 会使 cmove 变成 cmovne。切换按钮核对两个已验证的清单摘要，原始文件不动。要实际链接并运行这两个版本，可用第 152 阶段的 [单字节实验](../tests/fieldlink/branch/README.txt)。浏览包支持完整解压后的离线查看，可用 [listing_store.py](listing_store.py) 还原纯文本。

## Windows 7 SP1 x64 自测

解压 [独立查看包](../tests/fieldview/Inspect.txt)，运行 `Win7-Test.cmd`，保存 Inspect 目录中的 Report.txt。四项 PASS 与返回值 0 才表示该次运行通过。它从五份汇编构建工具，校验链接器自举和两份预制工具，比较六个对象、汇编和清单，并拒绝单字节差异、错误输入与已有目录。将受信任的 .o、.obj 或 .field64 的 .s 拖入 Inspect-File.cmd 可以单独查看。每次运行保留独立目录。

本机为 Windows 10.0.26200.9168 x64。独立包内五个 PE 和重建的四个 PE 分别经过 [静态检查](../windows/audit.py)，要求系统与子系统 6.1、安全标志和已检查的导入。没有 Windows 7 实机或虚拟机运行记录。完整 Lean、Clang 和窗口工具仅按现代 Windows 验收。

## Linux 七个程序的复验

[Linux 补充检查](../tests/fieldview/compiler/README.txt) 使用第 152 阶段的七个程序、匹配的 musl 加载器和十份动态库。使用 Linux x86-64 的 GCC、GNU as 和 C 头文件。程序在本地离线虚拟机中执行。以 `--locked` 验证时使用 GCC 14.2.0 和 GNU as 2.44。新增的 GCC 包版本和 SHA-256 在 [GCC.tsv](../tests/fieldview/compiler/GCC.tsv)，其余依赖见 [Alpine 清单](../linux/alpine-packages.tsv)。

```sh
LEAN_CC=/usr/bin/gcc sh Check.sh /path/to/Fields-Linux-XXXXXX /path/to/sysroot
```

1. 对七个程序核对摘要。运行 Lean、Lake、everything 和 264 组 Mathlib 结果对照。
2. 让 Lean 直接生成 Rebuilt.c，再在独立目录用 `-Dcompiler.postponeCompile=true` 产生待编译模块，通过 leanir 生成同样的 C。若省略延迟编译，leanir 不会重新生成已经编译完的函数。
3. 通过 leanexport 导出依赖，用 leanchecker 重放。原证明和同类型的 Nat.le_trans 都通过。用 Rebuilt.identity 的证明替换 Rebuilt.order 后，内核报告声明类型不匹配。表达式编号只适用于摘要固定的导出文件。
4. leanc 是 C 编译器驱动。这个版本需要在环境中指定 LEAN_CC，否则可能查找 @LEANC_CC@。检查脚本默认设置为 gcc。直接编译、先用 `-S` 生成 GNU 汇编再用 as 组装、用 .field64 重组三种方式生成的 ELF 对象一致。Rebuilt.lean 自身是库模块。

## 复建步骤

以下命令从仓库根目录执行。使用 Python 3.10 或更新版本。重现固定摘要需沿用项目已有的 GNU 工具版本和固定输入。目录名称为占位示例，要为每次构建使用新的输出路径。

### Windows 驱动和开发包

准备本仓库的 MinGW-w64 工具链以及第 145 阶段 Windows 工具包的 Native 种子目录。该目录需提供 lean-object-elf.exe、lean-assemble-elf.exe、lean-link.exe 和 VerifyAssembly.exe。Windows 驱动构建还用到 as、ld 和 windres。

```bat
python -B windows/build_reloc.py --fieldview --tools Seeds --out View
python -B tests/fieldview/check_view.py View/Native/lean-fieldview.exe
python -B windows/build_field_studio.py --view View/Native/lean-fieldview.exe --linker Seeds/lean-link.exe --out Drivers
python -B windows/field_sdk.py LeanAsm-Windows-Complete-x64.zip Boot-RESULT CleanSDK
python -B windows/pack_field_studio.py CleanSDK Drivers/bin Seeds/VerifyAssembly.exe LeanAsm-Field-Studio-x64.zip
```

基础包由第 143 阶段生成。Boot-RESULT 是第 152 阶段的 [Windows 重建](FIELD-LINK.md) 成功目录。SDK 会核对 50 个来自该重建的文件，并使用固定包内的模块数据和外部编译工具。Windows 的字段查看器、命令行驱动和新链接器用项目链接器重建。窗口程序的资源和最终 PE 链接仍使用 windres 和 GNU ld。构建其他 Lean 程序还需 Clang 和相应链接器。

### Linux 工具和双平台小包

```sh
make -C linux -j2 fieldview test-fieldview
mkdir LinuxView
for pair in fieldview:fieldview reloc-inflate:inflate pack-sha256:sha256
do
    build/lean4/lean-fieldview dump "build/lean4/${pair%:*}.o" "LinuxView/${pair#*:}.s"
done
```

在 Windows 的 cmd 使用 `mkdir WinView` 和 `for %k in (fieldview inflate sha256) do View\Native\lean-fieldview.exe dump View\%k.o WinView\%k.s` 准备三份 Windows 字段汇编。将两套汇编和 Drivers 目录放在同一构建机可访问的位置。LeanAsm-CMove 和 LeanAsm-Fields-Complete-Linux-x64 是第 152 阶段的完整解压目录。开发包提供头文件。

```text
python -B tools/field_inspect.py LeanAsm-CMove WinView LinuxView Drivers LeanAsm-Field-Inspect.zip
python -B tools/check_compiler_kit.py LeanAsm-Fields-Complete-Linux-x64 LinuxView CleanSDK/Lean-Builder/include/lean LeanAsm-Linux-Compiler-Check.zip
```

### 两个浏览包

以 [第 151 阶段](FIELDS.md) 的 Fields-151 与 Objects-151 为输入。用任一宿主的查看器即可生成两个平台的清单。下例使用 Linux。

```sh
mkdir Listings-153
for t in Windows Linux
do
    python3 -B tools/field_listings.py "$t" "Fields-151/$t" "Objects-151/$t" build/lean4/lean-fieldview "Raw-$t"
    python3 -B tools/listing_store.py local "Raw-$t" "Listings-153/$t" --jobs 3
    python3 -B tools/listing_pages.py archive "Listings-153/$t" "LeanAsm-Listings-$t-x64.zip"
done
python3 -B tools/listing_pages.py combined Listings-153 View.html
```

浏览器数据仅包含清单。组合页还会引用同级的 Fields-151 及 Objects-151 目录。浏览包中使用 `python3 listing_store.py expand . ../Text` 可以从全部压缩片段还原纯文本并核对 SHA-256。导出包的整体压缩摘要也会受 Python 和 zlib 版本影响。
