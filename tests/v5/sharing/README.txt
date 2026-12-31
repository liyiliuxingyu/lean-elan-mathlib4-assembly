LeanAsm 155    共享子证明的离线复验    Windows x64 和 Linux x86-64
================================================================

先看 Index.html。拖动层数可以查看 Sharing.olean.private 里两条引用的实际字节。
点“改错 3 字节”对比右参数指向错误变量时的检查结果。网页只读取内嵌的实测数据。
要在本机重新执行检查，先完整解压到可写目录。建议选用短路径。

Windows
  双击 Win7-Test.cmd，或在命令提示符运行 Win7-Test.cmd --batch。
  需要 x64 系统和系统自带的 cmd、findstr、fc。无需管理员、Lean、Python 或编译器。
  每次运行新建 Check-随机数-随机数 目录。看到 7 行 PASS 且退出码为 0 即为通过。
  Windows 7 SP1 x64 是此小包的兼容目标。静态导入和版本检查不能替代实机测试。
  如果失败，请保留窗口中的首个错误、系统版本和 Check 目录里的 Report.txt。

Linux
  在解压后的本目录打开终端。若解压工具未保留可执行权限，先执行
    chmod +x Linux/lean-fieldview Linux/lean-link-elf Linux/lean-gui-link Linux/lean-v5-check
  然后运行
    sh Linux.sh
  需要 x86-64、可执行文件系统、sh 和常见系统工具，包括 sha256sum、cmp、mktemp。
  脚本先校验 SHA256SUMS.txt，再写入独立的 Check-Linux-随机串 目录。
  期望 7 行 PASS 和退出码 0。

复验内容
  Windows/Objects.tsv 对应 34 份 COFF 字段汇编，Linux/Objects.tsv 对应 33 份 ELF
  字段汇编。两端都使用包内 lean-fieldview 和链接工具重建两种格式，核对生成文件
  的 SHA-256，只运行本机平台的程序。新检查器、目标文件和 Runtime.a 均现场生成。
  Pins.json 固定输入与预期产物。Windows 自测校验主要工具和生成文件，Linux 自测
  还会逐项校验包内清单。清单本身不能验证发布者，请从可信位置核对整个 ZIP 的摘要。

  Examples/Sharing.lean 是正例。第 14 层把同一证明传了两次，逐次展开会用到
  16,384 次 x。对照版支持 4 条，另 1 条达到资源上限；共享版严格通过全部 5 条。
  Examples/Graph.json 记录 14 层指针，Changes.tsv 记录 17 组负例的开发测试。
  Invalid/ 只保留其中一组。本包自测会让汇编检查器拒绝它。请勿导入官方 Lean。
  映射输入和打包输入应产生相同报告。正例和错误样本都保留原始对照结果。

  Examples/ExtProof.lean 另测公理策略。严格、依赖 propext、当前不支持三类分开统计。
  单独按名检查 ExtProof.same 时，显式启用 --with-propext 后返回 4，表示依赖该公理。
  仅在一次检查内复用已经成功解码的相同节点。可处理的 Lean 结构仍有限。
  unsupported 表示功能或资源边界，不能据此判断命题为假。
  小包不包含全库、官方编译器或完整 Lean 内核。许可证参见 LICENSE 和 LICENSES/Lean。
