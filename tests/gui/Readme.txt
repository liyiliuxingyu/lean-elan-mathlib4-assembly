LeanAsm  |  汇编与机器码  |  x64

直接查看
打开 Ready\LeanFieldDesk.exe。选择 Windows 或 Linux 目标文件，再点“开始检查”。
你也可以拖入一个本地可信的 .o、.obj 或 .field64 格式的 .s 文件。
每次检查都在程序旁新建 Build-… 文件夹。处理目标文件时会保留四个文件。

  Direct.obj             输入副本，ELF 输入也沿用这个文件名
  Program.s              可重组的 .field64 字段汇编
  Program.o              从字段汇编重组的目标文件
  Program.disasm.txt     偏移、机器码、指令与重定位提示

日志出现 MATCH 表示两份目标文件的每个字节都相同。
输入 .field64 汇编时会保存三份结果。普通 Intel 汇编和 Lean 源码请用完整工作台。
只读窗口最多显示 1 MiB，完整文件留在输出目录。工具只检查文件，不运行其中的代码。

Windows 7 SP1 x64 自测
先完整解压到本地可写的短路径，例如 G:\LeanGUI。请勿在压缩包预览里运行。
双击 Win7-Test.cmd。通过后打开新建的 Rebuild-…\Report.txt，应有五条 PASS。
同一目录的 LeanFieldDesk.exe 来自这次重建，和 Ready 版本相同。
脚本使用随包汇编器、链接器和校验程序，不需要安装 Lean、Python、LLVM、MinGW 或网络。
针对 Windows 7 已核对 PE 6.1 和导入表。实际测试来自较新 Windows，仍需 Windows 7 实机确认。

改动窗口
用 UTF-8 编辑根目录的 Custom.rc，例如把“我的汇编窗口”改成自己的标题。
保持对话框、控件编号和类型不变。双击 Build-Custom.cmd，完成后运行新目录的 CustomDesk.exe。
每次都会新建结果目录。原版程序和资源保持原样。Win7-Test.cmd 只检查官方输入。
随包编译器只接受项目使用的 DIALOGEX 子集。不要加宏、外部资源或转义字符。

完整工作台
Build-Modern.cmd 额外生成 LeanFieldStudio.exe 和 LeanFieldBuild.exe，使用 PE 6.2 配置。
完整 Lean、Mathlib 和 LLVM 依赖由第 153 阶段 LeanAsm-Field-Studio-x64.zip 单独提供。
在支持这套 SDK 的较新 Windows 上，将新窗口另存为 Lean-Builder\LeanFieldStudio154.exe。
保留原有 LeanFieldBuild.exe 和 lean-fieldview.exe。启动新窗口可继续编译 .lean、.c 和 .s。
只编译可信源码。编译过程可能执行用户代码。请勿把完整 SDK 当作 Windows 7 自测程序。

Linux x86-64
在支持执行文件的目录解压。若权限丢失，先运行 chmod +x Linux/lean-fields Linux/lean-link-elf。
运行 sh Linux.sh 或 sh Linux.sh --custom。需要 sh、mktemp、cmp、sha256sum 等常用工具。
脚本从字段汇编重建三个 Linux 命令行程序和七个 Windows 程序。Linux 不启动 PE 文件。
Custom.rc 是可编辑副本，不在 SHA256SUMS.txt 内。校验值用于验证一致性，不能替代来源验证。
两个系统均从随包种子程序起步。包内的 .s 使用本项目的 .field64 语法。
项目源码、GNU 汇编构建方法与边界说明见仓库 tools/GUI-REBUILD.md。
