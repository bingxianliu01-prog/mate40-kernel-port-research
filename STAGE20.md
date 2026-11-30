# 第二十阶段 · MAS 诊断依赖与替代架构

2026-11-30。**继续保留候选内核及编译缓存，暂停完整链接和真机镜像开发。** 上轮链接错误集中在 `mas_blk_dump.o` 的栈保护 ABI。新审计从缓存归档确认，10 个对象有 16 条对象—符号依赖，覆盖正常队列创建及回收，以及超时、复位、状态读取和 panic 诊断。现有证据把故障定位到了诊断组件，候选内核及 MAS 存储仍无最终链接或运行验证。 [前一阶段](STAGE19.md) · [本轮归档审计](out/stage20/cache-audit.ghevuB/results/dump-consumers.txt)

## MAS 的功能边界

| 功能边界 | 源码及二进制证据 | 对存储的影响 |
| --- | --- | --- |
| 核心提交、完成和设备读写 | `blk_execute_rq` 先提交请求并等待完成，超过一秒才调用 `mas_blk_dump_request`。UFS 调度对象里的四处调用来自 `ufs_mq_dump_request`。 | 核对到的这些调用用于观测已提交请求；当前证据未发现 dump 自己提交普通读写。 |
| 队列和厂商诊断回调生命周期 | `blk-mq.c` → `mas_blk_mq_init_allocated_queue` → `mas_blk_dump_register_queue`。`blk-core.c` 的 cleanup 经 core 调用 unregister。SCSI 扫描、SCSI tagset 与 MMC 队列也登记低层诊断回调。 | 核心读写职责与诊断职责可以区分，但当前队列生命周期实际依赖这些符号。二进制替换必须保留登记、注销、锁与回调寿命。 |
| 慢 I/O、错误处理与恢复 | `mas_blk_latency.o` 在完成及超时观测路径调用 bio 与 queue dump。SCSI 特定 sense 路径和 UFS 复位调用 `mas_blk_dump_unistore`。MAS core 的 `mas_queue_status_show` 引用 queue 和 LLD dump。 | 诊断与命令错误处理、复位共用调用上下文。必须保留执行顺序和返回约定。当前输入的 Unistore dump 读取相关状态并输出诊断，独立的排序、保留与存储恢复机制应单独核验。 |
| panic | `blk-core.c` 的启动路径经 `mas_blk_dev_init` 调用 `mas_blk_dump_init` 注册 atomic panic notifier。汇编调用现有 C 包装 `__cfi_mas_blk_panic_notify`，再转入原回调。原对象还读取队列、在途请求、阶段和厂商中断状态，并包含 trylock。 | 替换必须保留 panic/atomic 上下文约束、锁失败处理、快照范围、回调边界与栈保护。普通日志例程无法验证等价性。 |

归档扫描针对上轮实际保留的 `block/built-in.a`、`drivers/built-in.a`、`platform_source/built-in.a`。16 条记录是对象和未定义符号对的数量，含 dump 对 C 包装和包装回调 dump 的双向依赖。一个符号在对象内可出现多次调用。只读检查使用了上轮构建盘、原 MAS 对象和同一有效配置。 [归档符号记录](out/stage20/cache-audit.ghevuB/results/dump-consumers.txt) · [源码调用上下文](out/stage20/mas-source-edges.txt) · [MAS 反汇编](out/stage19/abi-audit.kNQig2/results/mas-blk-dump.disassembly.txt)

## 公开输入与替代架构

继承第十九阶段已经固定和核验的公开源码结果。只补查兼容构建及等效诊断实现，未发现新的可验证输入或厂商支持的构建方式。公开生成汇编已经包含全局 guard 序列，将其交给另一版本 Clang 或调整外层 C 包装均无法改变这 4 个函数的 ABI。能够保留功能和保护的路径依然是同版本 MAS 实现及配套构建输入，或有可核验来源和构建方式、明确匹配当前结构布局与栈保护 ABI 的同功能对象。 [固定发布树](https://github.com/HK416AAA/HUAWEI_Kirin9000_Kernel/tree/170c9e979789b1078c1ecdf3816a1766334998fd/platform_source/basicplatform/block) · [既有来源核验](STAGE19.md)

| 机制 | 可覆盖的功能 | 等价性边界 |
| --- | --- | --- |
| Linux block tracepoints、ftrace 与 blktrace | 请求下发、完成、重新入队等事件可供时序分析。当前配置已有 FTRACE/TRACING，`BLK_DEV_IO_TRACE` 未启用。 | 事件记录无法自动重建厂商队列登记、LLD 回调、Unistore 内部状态或 panic 时的队列快照。 |
| blk-mq 通用统计、超时报告 | 提供部分在途请求和队列指标，能辅助定位延迟。 | 仍需核对 vendor request/bio 阶段、调度和低层回调契约。 |
| pstore/ramoops | 保存已经生成的 panic 日志。候选启用 `PSTORE_RAM`，真机还需核验配套保留内存。 | 不会主动生成 MAS 快照，也不会替代 UFS/SCSI 私有复位诊断。 |

这些机制适合独立的标准 Linux 诊断方案。当前候选采用厂商存储路径，替代方案需证明生命周期、可观测性、错误处理与安全语义均满足要求。 [Linux 5.10 block tracepoints](https://github.com/torvalds/linux/blob/v5.10/include/trace/events/block.h) · [Linux ramoops 文档](https://docs.kernel.org/admin-guide/ramoops.html)

## OpenHarmony 的实际依赖

公开标准系统 `startup_init` 通过板级 fstab 查找设备，调用标准 Linux `mount()`，在启用 HVB 的路径还会设置 dm-verity。公开存储服务提供卷、挂载、加密与统计管理。已核对的挂载入口没有 MAS dump API。由此可将 OpenHarmony 用户空间的需求界定为正常枚举的块设备、分区路径、文件系统、持久化和对应安全机制。这个结论覆盖所审阅的公开路径，厂商扩展和商业 HarmonyOS 的诊断链仍未知。 [标准系统 init 配置](https://github.com/openharmony/startup_init/blob/master/services/etc/init.cfg) · [fstab 和挂载实现](https://github.com/openharmony/startup_init/blob/master/interfaces/innerkits/fs_manager/fstab_mount.c) · [存储服务](https://github.com/openharmony/filemanagement_storage_service)

当前 NOH-AN00 候选平台的内核侧还需保持 UFS 枚举、队列生命周期、块读写及 flush 顺序、故障恢复和存储安全功能。本候选有效配置包含 UFS Unistore、厂商排序特性和 UFS inline crypto。是否能使用独立的标准 Linux 存储基线，需要已有授权的实验路径、匹配 DTB、UFS 控制器和板级资源，以及相同数据完整性和恢复语义的证据。用户空间挂载接口兼容无法验证这些平台条件。 [实际有效配置](out/stage18/run.fq3ydg/results/effective.config)

## 15 条回调告警复核

上轮告警来自实际候选 modpost。ARM64 初始化内存回收后会解除相关范围的映射，原链接脚本也将 `.exit.text` 放在该范围中。多数驱动使用普通长期注册；本轮未找到这些表启用仅一次 probe 的注册路径。实际设备节点及触发时机待真机板级资料。 [上轮完整日志](out/stage18/run.fq3ydg/results/vmlinux.log) · [本轮注册与回调源码摘录](out/stage20/callback-source-audit.txt) · [初始化回收边界](out/stage19/lifetime-init-boundaries.txt)

| 告警 | 风险及审核方向 |
| --- | --- |
| DPU `dpu_share_mem_probe → mmap_dev_init` | 共享内存相关首次或延迟绑定及重新绑定。审查设备注册次序、重复绑定资源所有权。 |
| NFC `cxd224x_probe → init_wqueue` | I²C 探测依赖初始化段工作队列代码。审查错误回退和工作队列所有权。 |
| AR `generic_ar_probe → ar_init`、BLE `generic_ble_probe → ble_channel_register` | 长期平台驱动调用初始化段。应核对晚绑定及重复注册时的全局状态。 |
| IGS `igs_probe → igs_dev_init`、相机 `miniisp_probe → swing_cam_dev_init` | 设备绑定调用已标为初始化期的帮助函数。与各自 remove 的清理逻辑一起评估。 |
| OLED 两项 `oled_spi_drv → oled_spidev_probe`、`oledfb_driver → oled_spi_disp_probe` | SPI 与平台驱动均长期持有 probe 指针。审查面板匹配后两级绑定与资源顺序。 |
| `media_dpm_driver → media_dpm_probe` | 以归档确认的 Neptune `media_monitor_k.o`、`loadmonitor_k.o` 为准。需核对监控驱动依赖和持续绑定语义。 |
| `pmic_dcxo_cali_driver → pmic_dcxo_cali_probe`、`hisi_timekeeper_driver → hisi_timekeeper_probe` | 长期平台驱动保存 init 地址。优先核对时钟校准及时间相关依赖的绑定顺序和回退行为。 |
| 安全引擎 `mspc_driver → mspc_probe`、`hieps_driver → hieps_probe` | 长期平台驱动保存 init 地址。后续仅修正生命周期，须保留原厂安全接口、失效处理和状态初始化。 |
| `igs_platdev → igs_remove`、`g_swing_cam_platdev → miniisp_remove` | 运行期解绑或设备删除可经驱动核心调用 remove。即使驱动内置、退出入口不可调用，长期表里的 remove 仍需单独审核。 |

共 6 条 probe 间接执行 init 帮助函数、7 条驱动表直接保存 init probe 指针、2 条长期表保存 exit remove 指针。后续高价值工作是沿每条可达路径检查依赖的全部 section 和清理顺序。本轮保持原回调和标注。

## 电压表链接段警告

**现有证据指向当前 HW Peri DVS 路径中的孤立表节。** 实际缓存的 `hw-peri-dvs.o` 含一个 200 字节、8 字节对齐的 `__perivolt_of_table` 条目，条目内一条 AArch64 绝对重定位指向 `pvp_node_init`。缓存中的预处理链接脚本没有命名该输入段，符合 LLD 报告放置 orphan section 的现象。缓存 `peri-dvfs-volt.o` 未发现表或表引用。 [对象节和符号](out/stage20/cache-audit.ghevuB/results/hw-peri-dvs.o.sections-symbols.txt) · [表重定位](out/stage20/cache-audit.ghevuB/results/hw-peri-dvs.o.table-relocations.txt) · [实际链接脚本](out/stage20/cache-audit.ghevuB/results/vmlinux.lds)

已从 Kbuild、归档和配置交叉确认 `CONFIG_PERI_DVFS=y`、`CONFIG_HW_PERI_DVS=y` 选中 `hw-peri-dvs.o`。其 `peri_dvs_probe` 枚举子节点并直接调用 `pvp_node_init`。Stage 19 提到的表遍历和终止项属于互斥的 `plat-peri-dvfs-volt.o`，该对象没有进入本次归档。当前优先级因此低于 MAS 未定义符号和生命周期告警。最终 ELF 尚不可用，仍要核对孤立段地址、权限、装载区间，以及是否有其他实际消费者。如果未来改用表遍历分支，应独立校验表布局、终止项和匹配失败行为。 [固定 Kbuild 与驱动源码](https://github.com/HK416AAA/HUAWEI_Kirin9000_Kernel/tree/170c9e979789b1078c1ecdf3816a1766334998fd/platform_source/basicplatform/drivers/clk/extreme/dvfs)

## 离线验证与继续条件

本轮完成一次针对既有构建盘的只读 ARM64 ELF、归档及链接脚本审计。来宾、卸载和 QEMU 都返回 0。未重编任何候选对象，未重跑栈保护探针，未启动完整构建。候选内核、试验分支和缓存保留，手机未连接。 [运行脚本](tools/run_stage20_cache_audit.sh) · [输入 SHA-256](out/stage20/cache-audit.ghevuB/results/input-sha256.txt) · [完整来宾日志](out/stage20/cache-audit.ghevuB/guest-serial.log) · [复核结果](out/stage20/verification.log)

下一项有决定价值的离线实验取决于新材料。拿到匹配的 MAS 输入，先独立生成或验证单个目标对象，检查队列生命周期、panic 与恢复回调 ABI、4 个保护路径及实际 Kbuild 选项，再复用缓存进行一次有上限的链接。只拿到更完整的板级资料时，可先离线核对 15 个相关驱动的节点匹配和依赖。孤立节机制已有对象与脚本直接证据，现阶段重复模拟链接无法确认最终布局。


本页引用的公开复现文件见 [项目材料包](mate40-research-handoff.zip)。
