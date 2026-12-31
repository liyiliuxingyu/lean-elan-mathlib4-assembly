LeanAsm | Linux x86-64 编译和证明重放

本补充包搭配第 152 阶段 Linux 完整包使用，需要已重建的七个程序和相匹配
的 Alpine 3.22 musl 系统根目录。依赖 sh、coreutils、grep、sed、cmp、
x86-64 GCC 和 GNU as。可在 Linux 主机或隔离的 Linux 虚拟机运行。
不改写七个程序，不安装软件。只处理随包附带的固定文件。
完整解压后保留可执行权限。在此目录使用以下命令。

    LEAN_CC=/usr/bin/gcc sh Check.sh /path/to/Fields-Linux-XXXXXX /path/to/sysroot

第二个参数要同时提供 musl 加载器、Shared.sha256 列出的共享库和 C 头文件。
可用 Linux 仓库目录下的 runtime_inputs.py 准备同一版本的 sysroot。
如果 LEAN_CC 未设置，脚本会指定 gcc。这避免 leanc 尝试寻找 @LEANC_CC@。
有外部编译器时，leanc 会跳过随 Lean 工具链使用的内部参数。
GCC.tsv 记录本次隔离验证的附加 Alpine 软件包及摘要，未将其打进本包。
默认核对同一次执行的目标文件。使用相同的 GCC 14.2.0、GNU as 2.44 与
固定环境时，可在命令末尾添加 --locked 再核对跨机器的三项摘要。

输入文件为 Example/Rebuilt.lean。脚本会生成 Compile-* 目录并执行下列检查。

1. 校验七个程序并从 .field64 汇编重新构建 lean-fieldview。
2. 启动 Lean 和 Lake，运行 264 组 Mathlib 结果对照并验证非法输入拒绝。
3. 比较直接生成的 C 和延迟到 leanir 生成的 C，错误 Lean 证明应被拒绝。
4. leanexport 导出三个声明的依赖。leanchecker 重放原证明和同类型的
   Nat.le_trans 证明，再验证把 Rebuilt.identity 用作 Rebuilt.order 的错误。
5. leanc 驱动 GCC 分别直接生成 ELF 对象、先输出 GNU 汇编后交给 as。
   两者相同后，由手写汇编程序把 ELF 导出成 Rebuilt.s，重新组装并核对。
   Rebuilt.txt 记录机器码和重定位。可查看 Report.txt 与 Digests.txt。

此示例比较编译及重建阶段的产物，Rebuilt.lean 本身是无 main 的库模块。
执行测试另使用七个已链接的程序。不会执行从外部提供的未知对象。
