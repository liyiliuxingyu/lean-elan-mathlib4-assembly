LeanAsm 159    默认参数与证明检查的离线复验    Windows x64 和 Linux x86-64
=====================================================================

用现代浏览器打开 Index.html，可以切换四个样例，核对改动前后的实际输入字节、
检查结果与 x86-64 指令。网页展示保存的离线结果，命令脚本负责现场重建。
先把整个压缩包解压到可写目录。建议选用短路径。

Windows
  双击 Win7-Test.cmd，或在命令提示符运行 Win7-Test.cmd --batch。
  需要 x64 系统和系统自带的 cmd、findstr、fc。无需管理员、Lean、Python 或编译器。
  每次运行新建 Check-随机数-随机数 目录。看到 10 行 PASS 且退出码为 0 即为通过。
  Windows 7 SP1 x64 是此小包的兼容目标。静态导入和版本检查不能替代实机测试。
  如果失败，请保留窗口中的首个错误、系统版本和 Check 目录里的 Report.txt。

Linux
  在解压后的本目录打开终端。若解压工具未保留可执行权限，先执行
    chmod +x Linux/lean-fieldview Linux/lean-link-elf Linux/lean-gui-link Linux/lean-v5-rules
  然后运行
    sh Linux.sh
  需要 x86-64、可执行文件系统、sh 和常见系统工具，包括 sha256sum、cmp、mktemp。
  脚本先校验 SHA256SUMS.txt，再写入独立的 Check-Linux-随机串 目录。
  期望 10 行 PASS 和退出码 0。

复验内容
  Windows/Objects.tsv 对应 35 份 COFF 字段汇编，Linux/Objects.tsv 对应 34 份 ELF
  字段汇编。两端都使用包内 lean-fieldview 和链接工具重建两种格式，核对生成文件
  的 SHA-256，只运行本机平台的程序。新检查器、目标文件和 Runtime.a 均现场生成。
  Pins.json 固定输入与预期产物。Windows 自测校验主要工具和生成文件，Linux 自测
  还会逐项校验包内清单。清单本身不能验证发布者，请从可信位置核对整个 ZIP 的摘要。

  Examples/Default.lean 中有 15 条手写定理和 6 条生成的定理。原检查器验证 2 条。
  新检查器在下述固定数据前提下验证 21 条。Examples/Lean.txt 记录官方 Lean
  给这 21 条和 20 个预置数据声明的公理报告。Examples/Changes.tsv 收录两种模式
  各 100 种不同改动的回归结果，脚本现场重演其中 4 种。

  Domain 改动 Init/Tactics.olean 的 autoParam 定义，19 条停止，2 条独立定理通过。
  Data 把 Default.phrase 的封闭语法树换成未绑定变量，3 条停止，18 条通过。
  Universe 改变传入类型的层级，内核拒绝 Default.carrier 的类型，20 条通过。
  Invalid 把 a = b 的证明换成 b = c 的证明，内核拒绝 Default.remember，20 条通过。
  这些目录的改动件只供本包汇编程序读取，请勿导入官方 Lean 或复制到工具链。

  本版本固定 4.39.0-nightly-2026-12-19 的三份 Init.Prelude 映像与其中 20 个数据
  声明。汇编程序在使用这些数据构件时检查来源、位置和三份文件的 SHA-256。
  实际 autoParam 定义、封闭语法、层级、字段与证明均需另外检查。程序不执行策略。
  这项预置数据假设应当与是否显式允许 propext 分开看待。

  Examples/ExtProof.lean 另测公理策略。严格、依赖 propext、当前不支持三类分开统计。
  单独按名检查 ExtProof.same 时，显式启用 --with-propext 后返回 4，表示依赖该公理。
  unsupported 表示功能或资源边界，不能据此判断命题为假。
  小包不包含全库、官方编译器或完整 Lean 内核。许可证参见 LICENSE 和 LICENSES/Lean。
