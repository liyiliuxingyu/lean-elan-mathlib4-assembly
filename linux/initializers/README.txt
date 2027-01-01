LeanAsm 166 · Linux x86-64 · Mathlib 初始化和杨辉三角

在 Alpine 3.22 x86-64 上安装 musl、libgcc、libstdc++、libuv 和 libcrypto3。
需要 sh、sha256sum、cmp、mktemp 等基础命令。动态库由运行环境提供。
请先核对来自可信渠道的 tar.gz 摘要，解包后在 LeanAsm-Mathlib 目录运行。

    sh Test.sh --verify
    ulimit -s 102400
    bin/Binomial 5 8 12 18
    bin/Mathlib 65 98 255

单独执行 sh Test.sh 会先核对运行所需的文件。加 --verify 核对全部文件。
若使用单独的可信 musl 环境，可向 Test.sh 指定 LEANASM_LIBDIR 的绝对路径。
该目录须包含 ld-musl-x86_64.so.1 和上述依赖的 SONAME 文件。普通用户即可执行。

快速阅读

    rows/Program.lean    导入 Mathlib，证明所有行的和等于 2 的行号次幂
    rows/Program.c       Windows 版 Lean 导出的同一份 C
    rows/Program.s       Linux x86-64 的 Intel 语法
    rows/Program.o       重新组装的 ELF，与直接编译 C 的结果逐字节一致
    lib/libLeanAsm.a     33,854 个入口来自新的汇编编译器
    checks/Observed.tsv  编号、函数名、五次观测。每个 1 都是实际运行时读取的标志
    checks/Rows.tsv      编号、函数名、代码地址、标志地址。地址为装载前的十进制值

bin/Observe 先读取所有标志，调用 lean_initialize，再调用两次 Init，
最后调用两次 Mathlib。5 次采样的置位数依次为 0、6994、6994、33402、33402。
标志由 0 变 1 能说明入口已执行。单独的标志不能证明常量和所有数学结论正确。
运行时不需要编译器。示例程序把行号限制到 0 到 18，这个限制不影响源码中的定理。

重做链接

    python3 Relink.py --llvm /path/to/llvm/bin --sysroot /path/to/sysroot --out /tmp/new-build

使用 Python 3.11 以上版本、LLVM 23.1.7 和 linux/runtime_inputs.py 对应的
Alpine 输入。请指定全新的输出目录。脚本会检查输入和目标文件，再用 ld.lld 链接
三个程序并与随包结果逐字节比较。发布时使用 MSYS2 CLANG64 交叉构建。
Linux 上不同工具链构建的字节如有差异，脚本会停止并保留已写出的诊断材料。
不应混用旧 platform.o，它也含有两个已替换的初始化定义。
许可证见 LICENSES。归档内没有第三方动态库。
