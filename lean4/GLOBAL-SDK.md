# 全局对象与完整编译器

本阶段把前一阶段已编译的 15,011 个全局访问函数放入完整静态库。每条访问路径保留原始数据的身份，包括多个函数共用一个闭包或同一块只读存储时的指针相等性。编译覆盖仍为 517,741 个候选定义中的 343,602 个，尚有 174,139 个。这一计数的单位是不同的 Lean 生成 C 定义。

## 先验证已有的包

源码树按 [Windows](../windows/global/README.txt) 和 [Linux](../linux/global/README.txt) 分开，包含构建工具、说明和结果。大型压缩包单独保管。核对任意一个包时，只保留对应选项。下面的命令在源码仓库的根目录运行，需要 Python 3.11 或以上。

```sh
python tests/global/verify_sdk.py --windows LeanAsm-Studio-172-x64.zip --linux LeanAsm-Mathlib-172-x64.tar.gz --portable LeanAsm-Global.zip
```

脚本先校验归档大小及 SHA-256，再流式检查成员、清单、引用表、库和程序摘要。验证过程无需执行包内程序。完整数值和启动时的状态见 [sdk_results.json](../tests/global/sdk_results.json)。

| 归档 | 文件数 | 解压字节 | SHA-256 |
| --- | ---: | ---: | --- |
| LeanAsm-Studio-172-x64.zip | 74,541 | 12,740,016,950 | `3b92e532f93ce05d18fd0ce61148dd57732903806fff2f2db1d6ef7fa71d0acc` |
| LeanAsm-Mathlib-172-x64.tar.gz | 117 | 2,948,870,831 | `1b89447ec71d40dd290046c69bcc53a59a183986ef65832fdfc8cbd83c47842f` |
| LeanAsm-Global.zip | 171 | 50,396,532 | `22fcf74e8c09ace05246b48a0bead6e62ad08e107b8d131798e04749aa98d3a3` |

### Windows x64

解压到本地可写的短路径，保留目录结构。在 `LeanAsm` 目录执行以下命令。每次编译都生成独立的结果目录。

```bat
Test-Global.cmd --batch
Test-Translate.cmd --batch
Test-Rows.cmd --batch
Test.cmd --batch
```

`Open-Global.cmd` 可以按编号查看 C、目标文件、汇编和链接地址。页面保留第 171 阶段的输入编号和原测试记录。本阶段完整程序的地址以 `Checks/*.globals.tsv` 为准。试试 `Global\LeanAsm-Global\Pick.cmd 14384 --batch`，检查恢复的汇编、字段说明和重新组装的文件。

Windows 7 SP1 x64 的范围是便携工具。可单独解压 `LeanAsm-Global.zip`，在 `LeanAsm-Global` 目录执行 `Win7-Test.cmd` 或 `Win7-Full.cmd`。在现代 Windows 上静态核对了 37 个原程序及两个重建程序，涉及 3 个系统 DLL、55 个不同导入。Windows 7 实机或虚拟机仍待验证。完整 SDK 的运行测试在现代 Windows x64 上完成。

### Linux x86-64

在具备依赖的 musl 环境，进入 `LeanAsm-Mathlib` 后执行下列命令。

```sh
sh Test.sh --verify
ulimit -s 102400
bin/Live
bin/Shift 3 13 -4 7
```

[Relink.py](../linux/global/Relink.py) 根据给定 LLVM 工具链和 sysroot 对六个程序分别重新组装和链接。验证时逐字节核对六个输出，然后在无网络、无挂载磁盘的 Linux 虚拟机中解压归档并重复测试。日常运行可用 `sh Test.sh` 只检查运行依赖。

## 库内变化

两端原来各有 55,632 个成员。加入 15,011 个独立目标后共 70,643 个成员。旧入口在原成员内保留供核对，所有仍活动的引用转向新目标。在 2,093 个模块里登记了 19,523 个原地址的别名，其中 14,297 个指向存储，5,226 个指向回调。另有 29 个普通公开数据符号。每个平台重定向 130 处引用。

[global_archive.py](../tools/global_archive.py) 生成新库。[check_global_archive.py](../tools/check_global_archive.py) 独立解析新旧对象，逐一核对节、别名、索引、重定位、原偏移及符号所有权。以下命令使用第 169 阶段原库、上阶段的 Global.tsv 和经过验证的批次目录。输出路径须为新路径。Linux 格式参数使用 `elf`。

```sh
python tools/global_archive.py coff original.a Global.tsv Objects Output
python tools/check_global_archive.py coff original.a Output/libLeanAsm.a Global.tsv Objects Checked.json
python tests/global/fields_global.py lean-fieldview Objects Fields
```

[upgrade_global.py](../tools/upgrade_global.py) 以第 171 阶段的便携包、字段工具和 Fields.json 生成新版便携包。[studio_global.py](../tools/studio_global.py) 以第 169 阶段 Studio 包、新便携包、新静态库及已校验的 Checks 目录生成完整 ZIP。保留旧版 pins.json 供旧包复验。

## 验收口径

* 由两个平台分别将 30,022 个对象转换成字段说明并重建。每种格式的代码段共 327,097 字节、76,024 条指令、38,012 处重定位。两个平台各拒绝 8 个损坏的 ELF 样例。
* 固定初始化顺序下，第一次调用时有 7,265 个静态地址、79 个普通加载、4,830 个需要初始化的值和 2,837 个已有值。第二次调用必须取得同一指针。两端的 15,011 行状态表相同。
* 验证最终程序时，依据链接映射找出实际保留的成员，计算目标地址，回填位移并核对每一字节。Windows 的完整 Mathlib 示例保留 8,039 个访问函数，Linux 保留 145 个。专门的 Live 驱动在两端保留全部 15,011 个。
* 9,663 个闭包包装函数执行 19,326 次受控试验。初始化标记的五次快照分别为 0、6,994、6,994、33,402、33,402。其余回归包含平移、杨辉三角、0 至 255 的输入和错误返回码。
