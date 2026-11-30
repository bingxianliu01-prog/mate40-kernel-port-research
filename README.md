

## 从这里接手

- [公开接续指南](PUBLIC_RESUME.md)说明项目进度、当前阻塞和恢复研究的条件。
- [构建复现指南](BUILD_REPRODUCTION.md)列出固定源码版本、补丁顺序、构建环境和证据核对步骤。
- [研究资料索引](RESEARCH_INDEX.md)串联 ESPE、最终链接、MAS 和运行时告警。
- [研究接续材料 ZIP](mate40-research-handoff.zip)与 [SHA-256](mate40-research-handoff.zip.sha256)。
- [构建复现证据 ZIP](mate40-reproduction-evidence.zip)与 [SHA-256](mate40-reproduction-evidence.zip.sha256)。

已记录候选内核的最终链接失败。从全新环境完整复现仍未验证，目前没有可用的真机镜像。
# Mate 40 Pro Kernel Port Research

面向 Huawei Mate 40 Pro NOH-AN00（Kirin 9000）的 Linux/OpenHarmony 移植研究。候选内核已到最终链接，仍有 MAS 栈保护 ABI 阻塞。尚无可运行的真机镜像。

候选树固定到 `170c9e979789b1078c1ecdf3816a1766334998fd`。在 AArch64 Linux 上使用 Clang/LLD 19.1.7，最后一次完整构建退出码为 2。链接器报告 `__stack_chk_guard` 未定义。在实际 MAS 对象的 4 个函数中发现 16 条全局 guard 重定位和 4 条失败处理调用重定位。候选配置采用每任务 canary。队列创建与回收、UFS 复位和 panic 路径均有诊断依赖。

[候选源码固定版本](https://github.com/HK416AAA/HUAWEI_Kirin9000_Kernel/tree/170c9e979789b1078c1ecdf3816a1766334998fd) · [OpenHarmony 挂载实现](https://github.com/openharmony/startup_init/blob/master/interfaces/innerkits/fs_manager/fstab_mount.c)

## 公开证据

- `dump-consumers.txt` 和 `mas-source-edges.txt` 记录 10 个归档对象的 16 条符号依赖以及源码调用链。
- `section-mismatch.tsv` 记录 42 条告警。其中 27 条仅找到启动期调用链，另外 15 条涉及可能晚于初始化回收的回调。实际板级触发条件尚待核验。
- `guard-probe.c` 是用于比较 AArch64 编译器栈保护 ABI 的独立探针。两个对象均以 `-fstack-protector` 构建。真实候选的进一步验证取决于同版本、来源可核验的 MAS 构建输入。

完整构建、真机板级支持及授权启动仍待验证。
