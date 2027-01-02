LeanAsm 170 · 检查记录与真实证明样例
===================================

先核对压缩包的 SHA-256，解压到可写的新目录。使用 x86-64 系统。
本包可离线运行，建议预留约 250 MiB 磁盘空间，并保留全部子目录。

打开 Index.html 可检索全库的 585,804 条声明，按来源、阶段、检查结果和限制筛选。
使用支持 DecompressionStream 的现代浏览器。网页只显示已经完成的检查结果。
输入编号 386682 可以看到 MulActionHom.mk.inj 在第 164 阶段修正后的结果。
第 155 阶段是本次对照基线，首次通过指在所选的五个检查点中首次通过。

Windows x64

    Win7-Test.cmd
    Pick.cmd
    Windows\lean-proof-scan.exe 386682 < Review.bin

命令应在 cmd 中执行。双击 Win7-Test.cmd 后会保留报告。批处理用 --batch。
Win7 SP1 x64 已检查程序导入和版本字段，尚待真机验证。自测不需要浏览器。

Linux x86-64

    sh Linux.sh
    ./Linux/lean-proof-scan 386682 < Review.bin

若解压工具丢失执行位，请执行 chmod +x Linux/lean-*
Linux 自测需要 sh、cmp、sha256sum 和 mktemp 等常用命令。

两份不同的检查

第一份由 lean-proof-scan 核对 Review.bin。它接收严格模式、允许 propext 的模式
和所有通过项的官方 Lean 公理记录。先核对编号、每行结果、重复名称和模块小计，
再输出所请求的记录和总数。编号从 0 到 585803。不传编号时只输出总数。
不一致返回 4，输入超过 128 MiB 返回 5，编号越界返回 6。查询末尾有损坏的表时，
即使第一行本身无误，程序也不会输出该行。程序把 UTF-8 名称按字节比较。
它不验证文件来源。必须先检查整个包，不能用这条命令替代证明检查。

第二份由 lean-v5-depth 重新读入 Example/Examples.bin 并检查证明。它包含
Init.BinderNameHint、Init.ByCases、Init.Classical 及依赖，共 55 个模块。
这三个根模块一共 56 条声明。严格模式通过 12 条，显式允许命题外延性后再通过
2 条，仍有 42 条因使用 Classical.choice 暂不支持。两次预期的退出码都是 1。
脚本还逐字节比较输出，单凭退出码不能说明检查通过。不要将新输出写到 Example 内。

    Windows\lean-v5-depth.exe --explain --packed-library < Example\Examples.bin
    Windows\lean-v5-depth.exe --with-propext --packed-library < Example\Examples.bin

完整结果为 38,077 条严格通过、31,858 条只需 propext、515,869 条暂不支持。
暂不支持表示检查器的能力或资源不足。它不代表命题为假。完整重跑全部证明
需要固定版本的 Lean 模块库。额外的 LeanAsm-Proof-Tables-170.zip 存放五版
原始表和官方 Lean 的导出记录，可单独用下面的命令重建 Review.bin。

    python -B Source/tests/v5/scan/verify_history.py LeanAsm-Proof-Tables-170.zip Verified

有 Python 3.11 或以上和 GNU binutils 时，可重建汇编读取程序并运行变异测试。
Windows 使用 MinGW-w64 工具。指定新的输出目录。

    python -B Source/tests/v5/scan/build.py Build --view Windows/lean-fieldview.exe
    python -B Source/tests/v5/scan/test_scan.py Build/lean-proof-scan.exe

Linux 将查看器路径改为 Linux/lean-fieldview，并去掉可执行文件的 .exe 后缀。
源码见 https://github.com/liyiliuxingyu/lean-elan-mathlib4-assembly
请保留 LICENSE 和 LICENSES。
