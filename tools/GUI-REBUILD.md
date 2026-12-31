# 用汇编把资源脚本变成 Windows 窗口

打开独立包的 `Ready/LeanFieldDesk.exe`，选择 Windows 或 Linux 示例，再按“开始检查”。对一个 .o 输入，新目录内能看到原始副本 Direct.obj、字段汇编 Program.s、重组的 Program.o 和指令清单 Program.disasm.txt。看到 MATCH 后，可以打开清单，挑一条指令对照它在文件里的位置和机器码。查看器不会执行输入中的代码。

## 从标题开始

1. 在可写的短路径完整解压 `LeanAsm-GUI-Rebuild.zip`。保留原始文件，先运行 `Win7-Test.cmd`。检查新建的 Rebuild 目录，Report.txt 应有五条 PASS。
2. 双击 `Build-Custom.cmd`。在它单独生成的目录中分别运行 LeanFieldDesk.exe 和 CustomDesk.exe，两个标题是“汇编与机器码”和“我的汇编窗口”。前者来自 Resources/object.rc，后者来自 Custom.rc。两个脚本都支持 `--batch`。
3. 在仓库中用 `python -B tests/gui/compare_title.py Rebuild-RESULT` 检查第二步的目录。把参数换成实际路径。打开 [Title.html](../tests/gui/Title.html) 还可以交互对照等长改动。[实测字节表](../tests/gui/title-diff.json)保留原版与样例的散列值、偏移和 PE 节表。
4. 用 UTF-8 编辑包根目录的 Custom.rc，保持控件种类和编号不变，再运行 Build-Custom.cmd。原版检查不依赖这个可编辑副本。等长标题可以用上一步的脚本加 `--title "新的六字标题"` 核对。任意内容更改都要重新编译资源和链接。

样例替换六个汉字。资源对象里从文件偏移 0x116 开始有 12 个字节改变。链接到 PE 后，标题位于 .rsrc 的文件偏移 0x38da。加上 0xd8 处校验和中发生变化的两个字节，一共相差 14 字节。.text 的 6,656 字节原封不动。这个结论对应这对输入，长度或其他字符改变时要重新测量。

## 两个 Windows x64 配置

| 程序 | 输入与环境 | 对应脚本 |
| --- | --- | --- |
| LeanFieldDesk.exe | .o、.obj 和 .field64 文本，PE32+ 图形子系统 6.1 | [Win7-Test.cmd](../tests/gui/Win7-Test.cmd) |
| LeanFieldStudio.exe | 另支持 Lean、C 和编译器汇编，需要完整开发环境，图形子系统 6.2 | [Build-Modern.cmd](../tests/gui/Build-Modern.cmd) |

Windows 7 SP1 x64 请只测独立小包。在目标机用 Win7-Test.cmd 复建，确认五条 PASS，然后手动打开重建窗口检查两种示例、拖放和中文路径。静态审计分别通过了随包六个 PE 和重建自测目录中的六个 PE。对照 [API 清单](../windows/win7-apis.tsv)核对版本、子系统、导入表和保护标志。已经在现代 Windows x64 实际运行，仍缺 Windows 7 实机结果。完整 Lean、Elan、LLVM 和 Mathlib4 环境不在这项兼容性声明内。

完整包 `LeanAsm-Studio-154-x64.zip` 需要 ZIP64 解压工具、现代 Windows x64 和约 17 GiB 可用空间。进入 LeanAsm 运行 Open.cmd、Open-Objects.cmd 或 Test.cmd。小包所用的重建脚本也在 LeanAsm-GUI-Rebuild 目录。只编译和运行可信源码。Lean 宏、构建步骤和生成的程序都可能执行代码。

## 哪些部分已经用汇编实现

- [lean-dialog.s](../windows/lean-dialog.s) 和 [语法分析](../windows/dialog-parse.inc)读取指定的 UTF-8 脚本与清单文件，直接写出 AMD64 COFF。Windows 和 Linux 共用这一实现。只接受本项目的 DIALOGEX 子集。输入文件分别限 64 KiB，脚本内的 include 不会被执行，清单按数据嵌入，没有通用 XML 解析。
- [链接器](../windows/lean-link.s)启用 FIELD_LINK 和 GUI_LINK 后，检查[资源目录](../windows/link-resources.inc)、节布局、符号和重定位。图形配置限一个 .rsrc 节、一个中性语言的 ID 100 对话框、一个 ID 1 清单和两条 ADDR32NB 重定位。控制台配置拒绝资源输入。
- [窗口程序](../windows/studio.s)使用 Win32 对话框、工作线程和子进程调用检查工具。代码与布局分别保存在 .s 和 .rc。两个[可重组的窗口对象](../examples/gui/Windows/)使用本项目的 .field64 文本格式。程序仍需操作系统和种子工具，也保留对官方编译器的调用。
- [Linux.sh](../tests/gui/Linux.sh)在 Linux x86-64 重建三个静态 ELF 工具、两个资源对象和七个 Windows 程序。用 `sh Linux.sh --custom` 额外重建改标题的窗口。若解压后执行权限丢失，先运行 `chmod +x Linux/lean-fields Linux/lean-link-elf`。脚本在 Linux 上比较 PE 字节，Windows 负责运行图形程序。

## 从仓库构建

在仓库根目录运行命令。保留 LF 检出，使用空的新输出路径。复现发布字节需要匹配上阶段工具版本和 [pins.json](../tests/gui/pins.json) 中的输入。固定编译环境和上阶段两个输入包的生成步骤见 [FIELD-VIEW.md](FIELD-VIEW.md)。

### Windows

需要 Python 3.11 或更新版本、MinGW-w64 GNU as 和两个已有的汇编工具。下例以解压出的独立查看包为种子。也可先按上一阶段说明从源代码构建。带 `--reference` 时还需 GNU windres、预处理器、ld 和导入库。去掉该开关仍会用汇编资源编译器和汇编链接器构建两种程序。

```bat
set "KIT=LeanAsm-Field-Inspect"
python -B windows/build_gui.py --view "%KIT%/Ready/lean-fieldview.exe" --linker "%KIT%/Windows/lean-link.exe" --out GUI --reference
python -B tests/gui/check_resources.py GUI/bin/lean-dialog.exe GUI/bin/lean-gui-link.exe GUI/bin/lean-fieldview.exe
```

可选工具链前缀通过 build_gui.py 的 `--prefix` 传入。核对 7 个模板、40 个无效脚本、4 个无效清单、24 份损坏的资源对象，以及覆盖已有输出等错误分支。要在每个正例上增加 GNU 对照，给 check_resources.py 追加 `--windres` 和 windres.exe 的完整路径。单步编译、链接窗口的命令如下，两个输出路径必须未被占用。

```bat
GUI\bin\lean-dialog.exe --field windows\object.rc windows\application.manifest DeskResource.o
GUI\bin\lean-gui-link.exe --gui61 --entry win_start MyDesk.exe GUI\obj\LeanFieldDesk.o DeskResource.o
```

### Linux

需要 GNU Make、GNU as 和 ld、Python 3。运行下面两个目标，产物在 build/lean4 下。交叉生成 PE 不需要安装 Windows SDK 或 Wine。

```sh
make -C linux -j2 test-gui-tools gui-fields
build/lean4/lean-dialog --field windows/object.rc windows/application.manifest DeskResource.o
build/lean4/lean-fieldview build examples/gui/Windows/LeanFieldDesk.s DeskMain.o
build/lean4/lean-gui-link --gui61 --entry win_start MyDesk.exe DeskMain.o DeskResource.o
```

### 重新打包

把上一阶段独立查看包的 Win7-Test.cmd 运行结果目录记作 Inspect-RESULT，里面有 Windows-Basic.o 和 Linux-Basic.o。将 Linux 的 build/lean4/gui-fields 目录及 Windows 的 GUI 构建目录放到同一主机。下例中各参数都是路径，按实际目录替换。第二个脚本合并已核对的完整 SDK、独立工具及新编译窗口，输出到新文件。管线也已用 Linux 交叉生成的同名 PE 做对照。

```bat
python -B tools/gui_rebuild.py LeanAsm-Field-Inspect.zip Inspect-RESULT GUI build/lean4/gui-fields LeanAsm-GUI-Rebuild.zip
python -B tools/gui_sdk.py LeanAsm-Field-Studio-x64.zip LeanAsm-GUI-Rebuild.zip GUI/bin/LeanFieldStudio.exe LeanAsm-Studio-154-x64.zip
```

[验收数据](../tests/gui/results.json)包含对照散列值、复建范围和实测平台。仓库保留源码、可重组示例和验收记录。完整包、离线自测包与浏览页截图保存在本机阶段输出目录。仓库里的 [Start.html](../tests/gui/Start.html) 是本机入口模板，使用时放在同一批输出与启动脚本的上一级。
