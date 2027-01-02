LeanAsm 171  |  全局对象与汇编  |  Windows x64 和 Linux x86-64

打开 Index.html 可按编号、函数、来源或模块查找 15,011 个函数。页面在本地读取数据。
浏览器需要支持 JavaScript 和 TextDecoder。页面展示保存的结果，不会执行目标文件。
选择 Windows 或 Linux 可导出原始编译输入、目标文件和还原的汇编。

Windows
  双击 Pick.cmd 按编号提取真实函数，缺省编号为 14383。
  双击 Win7-Test.cmd 重建两个编译器，运行 4 组 Windows 测试并抽查 3 批代码。
  双击 Win7-Full.cmd 可检查全部 30 批。命令行可运行 Win7-Full.cmd --batch。
  所有结果都在新建的 Check-* 目录内。
  Windows 7 只有静态兼容性检查。请在 Windows 7 x64 环境中执行自测后再判断是否可用。
  完整 SDK 与这里的便携工具分开验收。

Linux
  在解压根目录中运行 sh Linux.sh，输出保存在新的 Check-Linux-* 目录。
  若解压工具未保留权限，可运行 chmod +x Linux/lean-* Linux/Direct* Linux/Recovered*。
  自测重建两个编译器，在 Linux 下运行直接目标和重新汇编的两组程序。
  两端均能生成两种目标格式，只在当前系统中运行本机程序。

建议依次查看
  14384  Mathlib.Topology.Defs.Filter    首次访问时状态为 0，经过回调后变成 1
  14383  Mathlib.Topology.Defs.Filter    访问时已就绪，读取缓存
   9301  Mathlib.Dynamics.Flow          C 输入包含静态声明，汇编取对象地址
  10690  Mathlib.Logic.Equiv.Defs       从全局指针读取对象
    118  Init.Data.Random               即使存在类型转换也要读取 l_stdRange 指针

C 文件只包含原函数和必要的静态声明。它依赖匹配的模块、全局别名和 Lean 运行时。
每个编号只在本阶段有效。C 目录中的输入按 512 条分批，每条前置 4 字节小端长度。
所有输出路径必须是新路径。保留完整目录，Windows 建议使用可写的短路径。
压缩包内没有完整的 Mathlib 链接库。原始静态库需用 tools/global_archive.py 单独构建。

Evidence 目录保存两端的汇编测试和真实链接证据。Execution.txt 的每个字符对应一个编号。
L 表示读取全局指针，V 表示取对象地址，0 或 1 是第一次访问之前的状态。
真实程序调用 30,022 次。另有每条路径 60,044 次受控测试，刻意覆盖重复读取和冷路径。
Verified.tsv 列出每个入口在逐函数验收程序中的地址、重定位目标与指令摘要。
Windows 使用 PE 的 RVA，Linux 使用 PIE 链接时的虚拟地址。地址以十六进制表示。
普通程序只列出实际保留的入口。链接记录不能用于推断这些入口的执行次数。

例子与输入使用固定版本的 Lean、Mathlib4 和依赖代码。授权说明见 LICENSE 和 LICENSES。
