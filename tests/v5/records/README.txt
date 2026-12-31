LeanAsm 157    依赖字段的离线复验    Windows x64 和 Linux x86-64
================================================================

打开 Index.html，可以查看 Family.ok 的实际投影字节、相互依赖的四个字段以及
Wide.f15 的错误示例。网页离线运行，显示已核验的数据。它不会执行本机命令。
要在本机重新执行检查，先完整解压到可写目录。建议选用短路径。

Windows
  双击 Win7-Test.cmd，或在命令提示符运行 Win7-Test.cmd --batch。
  需要 x64 系统和系统自带的 cmd、findstr、fc。无需管理员、Lean、Python 或编译器。
  每次运行新建 Check-随机数-随机数 目录。看到 7 行 PASS 且退出码为 0 即为通过。
  Windows 7 SP1 x64 是此小包的兼容目标。静态导入和版本检查不能替代实机测试。
  如果失败，请保留窗口中的首个错误、系统版本和 Check 目录里的 Report.txt。

Linux
  在解压后的本目录打开终端。若解压工具未保留可执行权限，先执行
    chmod +x Linux/lean-fieldview Linux/lean-link-elf Linux/lean-gui-link Linux/lean-v5-share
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

  Examples/Telescope.lean 定义了九种非递归结构体，包含二十九条定理记录。
  旧版检查器能核验一条，新版能核验全部二十九条。官方 Lean 对每条的公理报告
  保存在 Examples/Lean.txt。Graph.json 保存投影和字段的位置。Changes.tsv
  保存两种策略下七十二种变异测试的结果。
  Invalid/ 中的 Wide.f15 把序号 15 换成了 14。两者都是合法序号，只有一字节不同。
  新版会指出 Telescope.many 的证明无效，剩下二十八条仍通过。此目录只给本包的
  汇编检查器做负例，切勿导入官方 Lean。

  Examples/ExtProof.lean 另测公理策略。严格、依赖 propext、当前不支持三类分开统计。
  单独按名检查 ExtProof.same 时，显式启用 --with-propext 后返回 4，表示依赖该公理。
  新的结构体支持限于不递归、无索引、只有一个构造器的类型，最多八个层级、八个参数和十六个字段。
  unsupported 表示功能或资源边界，不能据此判断命题为假。
  小包不包含全库、官方编译器或完整 Lean 内核。许可证参见 LICENSE 和 LICENSES/Lean。
