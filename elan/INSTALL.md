# 从本地发行包安装 Lean

`elan toolchain install TOOLCHAIN...` 和 `elan install TOOLCHAIN...` 按顺序处理每个参数。已经存在的工具链直接报告 `is already installed`。对于尚未安装的固定发行版，此移植可从 `ELAN_DIST_ARCHIVE_DIR` 指定的本地目录读取归档，解包到 Elan 主目录。该环境变量是本项目提供的离线入口。安装后即可移走原归档。使用浮动频道时，管理器按已安装目录解析。一次安装多个参数时，前面安装的版本可被后面的频道选中。

例如，已取得 Lean 4.19.0 的 Linux x86-64 包时，从工程根目录执行以下命令。归档目录中的文件名使用解析后的工具链目录编码。

```sh
export ELAN_DIST_ARCHIVE_DIR="$PWD/releases"
mkdir -p "$ELAN_DIST_ARCHIVE_DIR"
ln -s /path/to/lean-4.19.0-linux.tar.zst \
  "$ELAN_DIST_ARCHIVE_DIR/leanprover--lean4---v4.19.0.tar.zst"
build/elan/elan toolchain install 4.19.0
build/elan/lean +4.19.0 --version
```

支持相对和绝对归档目录。管理器按 `.tar.zst`、`.tar.gz`、`.tar` 的顺序查找，使用第一个存在的归档。例如，Lean 3.51.1 的 Linux 发行包可存为 `leanprover-community--lean---v3.51.1.tar.gz`，用 `elan toolchain install leanprover-community/lean:v3.51.1` 安装。压缩包存在但格式损坏会直接报错。配置了归档目录时，`lean`、`lake` 等代理和 `elan run` 也会按需安装选中的缺失工具链。安装不修改默认工具链。已有的编译器目录可继续用 `elan toolchain link` 注册。

## 归档格式

归档须有一个共同的顶层目录。例如 `lean-4.19.0-linux/bin/lean` 安装为 `$ELAN_HOME/toolchains/leanprover--lean4---v4.19.0/bin/lean`。目录项可以省略，最终树中必须有带执行权限的普通文件 `bin/lean`。显式安装完成后，管理器执行其中的 `lean --version`，按 Elan 的格式显示首行。

| 数据 | 处理方式 |
| --- | --- |
| Zstandard | 复用项目的汇编解码器，处理无字典普通帧、拼接帧和可跳过帧。帧包含内容校验时会核对。输入和解压后的 tar 保存在内存中。 |
| gzip | 汇编实现读取单个或连续的 gzip 成员，支持 DEFLATE 的无压缩块、固定和动态 Huffman 块。校验可选头部 CRC、各成员的数据 CRC32 和长度；按需扩展输出映射，每个成员重新开始距离回溯。|
| tar | 支持 POSIX ustar、GNU 长文件名与长链接目标，以及常见逐项 PAX 路径和元数据。检查头部校验和、文件数据边界和结束块。 |
| 普通文件和目录 | 创建独立文件，保留普通文件的低九位权限，清除特权位。目录在暂存期间可由所有者遍历和写入。 |
| 符号链接 | 允许指向归档内的相对名称，目标不得含 `..`。逐组件打开父目录并使用 `O_NOFOLLOW`。设备、命名管道、跨根路径及重复文件均报错。 |
| 硬链接 | 使用 tar 类型 `1`，链接目标按完整归档成员名解释，含与当前条目相同的发行根目录。源文件必须是已解包的普通文件，也可以是另一条已建立的硬链接。逐层打开已有目录并核对源文件类型后，用 `linkat` 在暂存目录中建立同一 inode 的新名称，沿用源文件模式。 |

离线包由调用方根据平台与版本提供，管理器按文件名选择归档。此路径没有发行方签名验证、HTTPS 下载、浮动频道解析或 Elan 自更新。tar 数值字段使用传统八进制。全局 PAX、稀疏文件和超出支持范围的扩展记录会报错。

gzip 的头部格式和 DEFLATE 编码规则分别见 [RFC 1952](https://www.rfc-editor.org/rfc/rfc1952) 和 [RFC 1951](https://www.rfc-editor.org/rfc/rfc1951)。

## 安装失败与并发

安装者在 `toolchains` 目录描述符上取排他锁，重新检查版本是否已安装，避免多个代理同时解压同一个大文件。新树先写入 `$ELAN_HOME/tmp/install-<随机值>`，校验通过后，使用 Linux `renameat2(RENAME_NOREPLACE)` 一次发布。普通失败会清理本次暂存树，原有目标文件与链接受到保留。`tmp` 和 `toolchains` 需要位于同一文件系统。进程遭到强制终止时可能留下未发布的暂存目录。该流程保证目录可见性的原子性，不提供断电持久性保证。

## 验证

```sh
make -C elan test-install
make -C elan test-install-oracle ELAN_ORACLE=/absolute/path/to/elan
make -C elan test-install-hardlink-lean LEAN_DIST=/absolute/path/to/lean-4.19.0-linux
```

测试用 Python 标准库生成 tar、PAX 和 Zstandard 测试数据，在清空外部程序搜索路径的子进程中执行安装、运行及卸载。覆盖首次安装、重复安装、两个压缩帧、六个并发安装者、无效软件包清理、目标冲突及失败后的重试。另对照官方 Elan 4.2.4 的十种已安装和参数处理场景，逐字节比较标准输出、标准错误和退出码。

实际编译核验使用从官方 Lean 4.19.0 发行目录重新打包的五个文件，包括 `bin/lean`、三个共享库和 `Init/Prelude.olean`。经汇编安装和代理启动后，编译器导入 `Init.Prelude`，证明 `theorem identity_value (n : Nat) : Eq n n := Eq.refl n`，生成 18,424 字节的 `.olean`。测试包 SHA-256 为 `efc0fb732a4b016410018b3234439259ff3be79055155b825b9ddc0f7ccd88c7`。完整发行版的另一次核验见下节。

第十五阶段在 GNU 长链接目标和 POSIX PAX `linkpath` 两种归档上，分别与 GNU tar 1.35 核对了四个别名的 inode 关系，以及可执行权限和文件内容。拒绝案例包括尚未解包的目标、跨根路径、指向目录或符号链接及同名覆盖，安装失败后会检查暂存目录与最终安装位置。单独的 `test-install-hardlink-lean` 从固定官方发行目录读取五个文件，将 `bin/lean` 设为 `libexec/lean-core` 的硬链接，执行安装、代理编译和卸载。代理与原版编译器生成的 18,432 字节 `.olean` 逐字节一致。上游 Elan 的 TarPackage 实现按顺序将每个条目去掉首层目录后交给 Rust tar 库解包，本项目的本地归档实现直接执行 Linux 系统调用。[固定版归档读取代码](https://github.com/leanprover/elan/blob/227caca133724d5516bee25c2aeb3e609478f2d8/src/elan-dist/src/component/package.rs)

## 完整 Linux 发行包实测

使用相同的官方归档，一次通过汇编 Elan 安装，另一次用 GNU tar 解包。两棵目录树逐路径核对文件类型、普通文件的权限、长度和 SHA-256，以及符号链接的目标。随后从带有 `lean-toolchain` 的目录，通过汇编代理和对照目录中的官方编译器分别编译同一文件，比较生成的 `.olean`，最后运行卸载。

| 官方归档 | SHA-256 | 普通文件 / 目录 / 符号链接（不计最外层目录） | 核验过的编译产物 |
| --- | --- | --- | --- |
| [Lean 3.51.1 Linux，gzip](https://github.com/leanprover-community/lean/releases/tag/v3.51.1) | `34c6e65d90f6b9161b2b5acdfb24baf8f3d59ec20d5090ba9688bf8a9b0765aa` | 759 / 71 / 0 | 自然数自反性定理，201 字节，两份相同 |
| [Lean 4.19.0 Linux，Zstandard](https://github.com/leanprover/lean4/releases/tag/v4.19.0) | `6fe3ce97a58f44e2b3567d455b994eacec5bfe9ae7774f2a573444480ba813fe` | 4,605 / 448 / 12 | 导入 Std 的自然数加法交换律定理，19,448 字节，两份相同 |

```sh
make -C elan test-install-full-release LEAN_ARCHIVE=/path/to/lean-3.51.1-linux.tar.gz
make -C elan test-install-full-release LEAN_ARCHIVE=/path/to/lean-4.19.0-linux.tar.zst
```

测试根据 SHA-256 识别这两个已固定的发行包。复验完整 Lean 4 归档需要 GNU tar、zstd 和可容纳两棵解包目录的临时空间。常规 `make test` 在临时目录生成小型 gzip 样本，覆盖三种 DEFLATE 编码、可选头字段、拼接成员、完整性校验和失败清理。
