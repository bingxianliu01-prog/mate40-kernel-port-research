# 第十八阶段｜ESPE 依赖与候选内核增量构建

基于固定社区提交 `170c9e979789b1078c1ecdf3816a1766334998fd` 和 Stage 17 实验分支的写时复制盘继续工作。上轮 ESPE 实验只调整该目录的 Kbuild，保留 ESPE 核心和原有配置。本轮沿用同一配置、厂商链接脚本及 Clang/LLD 19.1.7，开始时复用 5,097 个缓存对象。来宾无网络，2 vCPU、5 GiB RAM，开始时 ext4 有 7.7 GiB 空闲。候选基线和独立分支未切换。 [Stage 17 基线](STAGE17.md) · [本轮环境](out/stage18/run.fq3ydg/results/environment.txt)

## 24 个失败对象的修复

24 个对象全部在相同有效配置下独立构建退出 0，实际产物均为 AArch64 ELF64 REL。修复范围为 19 个旧式无参原型对象、3 个隐式类型对象、1 个声明不一致对象和 1 个头文件解析对象。

- 无参原型补写 `(void)`，保留原驱动和调用点。Goodix、RT9426 和 UVDM 补写原本隐式的 `int`，保留错误返回和硬件操作。
- modem 诊断函数的缓冲区声明与现有头文件的 16 字节数组界限对齐，函数体维持原样。仅编译源码，无设备数据流。
- Virtual Voice Proxy 在本目录使用局部 `-iquote` 选择实际音频邮箱头。其 Kbuild 依赖记录同时指向原音频 `drv_mailbox_cfg.h` 与 `audio_common_msg_id.h`。未改写消息数值或回调。

首次尝试在调用 make 前因 BusyBox `realpath` 不支持所用选项而停止。改为只在目标成功后用兼容语法取实际对象路径，再从 Stage 17 父盘创建干净副本。所有本轮成功对象及全构建都来自第二次启动。 [声明与头文件补丁](lab/stage18/known-build-errors.patch) · [每个对象的退出码与哈希](out/stage18/serial-objects.tsv) · [音频头记录](out/stage18/run.fq3ydg/results/voice-headers.txt)

## ESPE 的 92 个外部符号

使用 Stage 17 局部链接的实测符号作为输入。本轮扫描 5,129 个非空对象，并读取 Kbuild 的实际归档成员。对照内核 Makefile 的 `core-y`、`drivers-y`、`libs-y` 和 ARM64 对象规则，确认下列提供者进入当前配置的链接输入。未将缓存里存在的对象直接认作已进入最终内核。 [完整提供者清单](out/stage18/espe-provider-inventory.tsv) · [归档成员原始记录](out/stage18/run.fq3ydg/results/cache-archive-members.tsv)

| 类型 | 数量 | 核实结果 |
| --- | ---: | --- |
| Linux 通用及 ARM64 接口 | 65 | 64 个由选中归档中的 ELF 对象定义。另一个 `jiffies` 是生成的 ARM64 链接脚本中的别名，目标 `jiffies_64` 在 `kernel/time/timer.o` 中有定义。 |
| 华为厂商接口 | 27 | 均有实际编译定义和选中归档，包括设备树包装、MAA、NV、诊断、securec 和系统错误处理。 |
| 尚未确认提供者 | 0 | 本轮最终链接日志没有报告这 92 个符号缺失。当前未获得可启动的最终 ELF。 |

中间 `vmlinux.symvers` 中有 12,787 条导出记录。核对了 ESPE 的端口分配、描述符提交、USB 属性和端口启停导出，以及 DMA-BUF Heap、AccessToken、FS Verity 和 HKIP 相关导出。该文件出自内置对象的 modpost，适合核对已聚合的符号，未完成的模块汇总与零售真机 CRC 仍待核验。 [链接脚本别名证据](out/stage18/link-audit.YdiOPW/results/linux-linker-alias.txt) · [关键导出摘录](out/stage18/intermediate-exports.tsv) · [原始内置导出表](out/stage18/link-audit.YdiOPW/results/vmlinux.symvers)

## 完整构建的实际结果

执行一次双任务增量 `make vmlinux`，计划上限 600 秒，约 **22 秒**即正常结束并返回 **2**。构建越过先前的 24 个编译错误和 ESPE 归档障碍，Baltimore 平台 8 个厂商接口检查均报告通过，随后完成内置对象的 modpost。日志记录 42 项 section mismatch 诊断，以及一个最终链接未定义符号。未触发超时或重试。 [完整日志](out/stage18/run.fq3ydg/results/vmlinux.log) · [退出码](out/stage18/run.fq3ydg/results/vmlinux.make-exit)

**最终阻塞是 MAS 块层的栈保护 ABI。** `mas_blk_dump.o` 来自快照中的 `mas_blk_dump.S`，归档成员和该对象的编译命令均可核对。实际 ARM64 ELF 中找到 16 条针对全局 `__stack_chk_guard` 的重定位。当前内核启用了 `STACKPROTECTOR_PER_TASK=y`，ARM64 的普通 C 构建用每任务 guard。原 ARM64 实现仅在未启用每任务 guard 时定义全局符号。这解释了公开汇编输入与当前安全配置的链接不兼容。固定快照只有该实现的汇编文件，保留旁边的 C 接口文件。应先取得能按同一防护 ABI 构建的 MAS 源码或可验证的厂商构建输入，再考虑重新链接。 [源码与选择条件](out/stage18/final-link-source-evidence.txt) · [重定位记录](out/stage18/link-audit.YdiOPW/results/mas-blk-dump-guard-relocations.txt) · [实际汇编命令](out/stage18/link-audit.YdiOPW/results/mas-blk-dump-command.txt)

仅只读复查了构建盘。盘点确认 `vmlinux`、`Image`、`System.map` 和 `Module.symvers` 均未生成，已保存的 `vmlinux.symvers` 是中间产物。链接失败后，原厂链接脚本清理了 `vmlinux.o`。候选配置和原厂链接脚本保持原样，包含 `BALONG_ESPE=y`、HKIP、强制模块签名和每任务栈保护。候选原有的 `DM_VERITY=n` 与真机差异仍待处理。手机未连接，未制作刷机包。 [盘上文件状态](out/stage18/link-audit.YdiOPW/results/final-artifact-inventory.txt) · [磁盘核查](out/stage18/overlay-final-check.log) · [构建结果 ZIP](out/stage18/stage18-results.zip) · [校验值](out/stage18/stage18-results.zip.sha256)


本页引用的公开复现文件见 [项目材料包](mate40-research-handoff.zip)。
