LeanModule  /  Windows x64

解压到可写的文件夹。先双击 Win7-Test.cmd，看到 PASS 表示这台电脑通过了离线自测。
双击 Extract-Demo.cmd 会创建一个 Demo 文件夹，里面有三个文件。

  Listing.txt    阅读机器码、指令和重定位信息
  Code.s         编辑汇编源码，重新汇编时用这个文件
  Module.o       对照原始目标文件

示例 Demo.Unit 是一个很小的 Linux ELF64 文件，Windows 版可以直接提取。
工具读取 ZIP 中的索引和选定的数据，写出前校验 SHA-256，不运行目标文件。
自测用的 Example.zip 已随包提供。完整模块包可单独存放，任选其中一个即可。

把第 102 阶段模块包放在本目录，用 cmd 执行下面的命令。

  lean-module.exe --find LeanAsm-Modules-Windows-x64.zip Mathlib.Data.UInt
  lean-module.exe --verify LeanAsm-Modules-Windows-x64.zip Mathlib.Data.UInt
  lean-module.exe --verify-all LeanAsm-Modules-Windows-x64.zip
  lean-module.exe --extract LeanAsm-Modules-Windows-x64.zip Mathlib.Data.UInt WinUInt
  lean-module.exe --extract LeanAsm-Modules-Linux-x64.zip Mathlib.Data.UInt LinuxUInt

--find 可按名称或编号中的一段查询。结果依次列出模块名、编号、指令数、重定位数。
--verify 和 --extract 使用完整名称或精确编号，区分大小写。输出文件夹必须尚未存在。
路径中有空格时，请用双引号包起来。建议把 ZIP 和工具放在较短的本地路径中。

可读取原版 Windows 包、Linux 包和 Example.zip。其他 ZIP 或重新打包的版本可能无法使用。
--verify 只校验索引和选中模块的三个文件。--verify-all 逐项检查包内全部文件，约需几分钟。
程序在内存中解压，不会将 14 GB 的内容写到磁盘。完整模块包成功时会显示 36383，示例会显示 4。
要确认 ZIP 文件本身也完全相同，请将它的 SHA-256 和发布目录里的 SHA256SUMS.txt 对照。
程序直接调用系统接口，不依赖 Python、Lean、LLVM 或外部解压程序。
Win7-PE.txt 是静态导入检查。Windows 7 x64 的实机兼容性请以自测结果为准。
