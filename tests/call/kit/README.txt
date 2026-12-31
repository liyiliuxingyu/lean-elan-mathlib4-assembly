LeanAsm 161    从 Lean 生成的 C 到外部调用和重定位    x86-64

在 Windows 上解压到可写目录，运行 Pick.cmd，直接按回车查看 Mathlib 的第 114648 号。
输入 0 至 199503 也可选择其他函数。程序为两个平台各写一个 .o，恢复可读的 .s，
再用本项目的汇编器生成第二个 .o，逐字节比较。每次创建新的 Function 目录。
Index.html 可离线查找模块、符号和调用链，点击一行汇编可查看对应字节和重定位。
网页需要支持 DecompressionStream 的浏览器。Windows 命令行自测无需浏览器或网络。

Windows 7 SP1 x64
  双击 Win7-Test.cmd 先做快速检查。该程序使用包内工具及系统的 cmd、fc 和 findstr。
  每次创建新的 Check 目录。请看 Report.txt 中的八条 PASS，建议留出 100 MiB。
  快速检查运行全部 16,058 条真实调用链，并对两种目标各复验第 0、223、389 批共 1,360 个函数。
  在包内运行 Win7-Test.cmd --batch --full 可复验 390 批全部 199,504 个函数。
  全量测试建议留出 3 GiB，生成的文件保留在本次 Check 目录。可用 exit code 判定结果。
  Windows 7 目前只完成静态审核与自测包准备，尚无 Windows 7 系统的运行记录。
  本包不包括完整 Lean 工具链或 Lean DLL。已链接的对照实验无需外部 DLL 或额外编译工具。

Linux x86-64
  在本目录执行 sh Linux.sh，使用 Linux 工具和 Windows 版相同的测试数据，默认全量。
  若解压后丢失可执行权限，先执行 chmod +x Linux/lean-* Linux/Direct Linux/Assembled 。
  全量输出位于新建的 Check-Linux 目录。Windows 与 Linux 均可重建两种平台的编译器。

命令示例
  编号 114648 在 C0223.batch 中，从零开始的批内位置为 472。所有输出文件名必须未被占用。
  Windows\lean-c-call.exe --pick 472 C\C0223.batch Input.c
  Windows\lean-c-call.exe --coff Input.c Win.o
  Windows\lean-c-call.exe --recover Win.o Win.s
  Windows\lean-c-call.exe --assemble Win.s WinAgain.o
  fc.exe /b Win.o WinAgain.o
  Windows\lean-c-call.exe --elf Input.c Linux.o
  Windows\lean-c-call.exe --recover Linux.o Linux.s
  Windows\lean-c-call.exe --assemble Linux.s LinuxAgain.o
  fc.exe /b Linux.o LinuxAgain.o

读懂这些结果
  新编译器由手写 x86-64 汇编实现。Windows/Call.field64 和 Linux/Call.field64 可精确还原
  两个编译器自身的目标文件。编译器处理符合特定语法的 Lean 4.39 生成代码，只支持返回对象、
  参数全为对象指针、一次直接调用、随后可选 lean_dec 或 lean_dec_ref 且返回该结果的函数。
  最多 64 个输入、64 个调用参数、64 个互不重复的释放。只输入已知签名和所有权的可信 C。
  本包的函数从同一快照的 517,741 个 C 函数中筛出，已核对被调用者签名。
  新生成的 .o 保留外部符号，须由链接器补齐地址。--recover 和 --assemble 只接受本工具的
  规范格式。汇编可以交给 GNU as；通用汇编器的段排列、符号表和填充可能不同。

  对 199,504 个函数，按两种 ABI 检查入参、出参、返回值及释放顺序时采用受控被调函数。
  其中有 16,058 条调用链能直接连到上阶段的 15,753 个真实叶函数。Windows 的 Direct、
  Assembled、Clang 和 GCC 及 Linux 的 Direct 和 Assembled 逐条运行这些完整调用链，
  每个程序检查 64,232 次返回值和对象计数。这里使用预制的对象头，不触发释放最后一个引用。
  依赖真实 Lean DLL 的共享引用计数测试另行进行，未纳入本离线包。
  Library.tsv 记录本阶段编号、函数符号、目标和参数。releases 中 0 至 63 为 lean_dec，
  64 至 127 为 lean_dec_ref，减 64 得到输入序号。Chains.tsv 记录可直接运行的调用链。
  Leaf-160.html 收录叶函数，编号单独计算。Source 保存编译器和测试入口汇编。
  C 批文件按小端 u32 字节数和原始数据重复排列。许可和来源见 LICENSE 及 LICENSES。
