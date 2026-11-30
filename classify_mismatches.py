#!/usr/bin/env python3
"""Classify Stage 18 modpost relocations using the reviewed source call sites."""

import argparse
from collections import Counter
import csv
import re
import sys


WARNING = re.compile(
    r".*vmlinux\.o\((?P<section>\.\w+)\+(?P<offset>0x[\da-f]+)\): "
    r"Section mismatch in reference from the (?:function|variable) "
    r"(?P<source>\w+)(?:\(\))? to the function "
    r"(?P<target_section>\.[\w.]+):(?P<target>\w+)\(\)\Z"
)

# An entry represents a reviewed edge. Counts below are checked separately
# because multiple relocations can refer to the same symbol pair.
BOOT_CALLERS = {
    "buddy_track_map": "mm/page_alloc.c:7429,7451 (__init free_area_init_node)",
    "mm_ion_reserve_area": "drivers/staging/android/ion/mm/of_mm_ion.c:194 (RESERVEDMEM_OF_DECLARE)",
    "mm_sec_cma_reserve": "drivers/staging/android/ion/mm/sec_alloc.c:112,140,143 (reserved memory)",
    "smemheap_setup": "drivers/staging/android/ion/mm/sec_alloc.c:112 (mm_sec_cma_reserve)",
    "mm_sec_cma_set_up": "drivers/staging/android/ion/{ion_seccg_heap.c:136,139,142,ion_seccm_heap.c:108} (reserved memory)",
    "mm_camera_pool_set_up": "drivers/staging/android/ion/ion_dma_pool_heap.c:115 (reserved memory)",
    "ddr_inspect_reserve_area": "drivers/huawei_platform/rmeminspect/ddr_inspect_drv.c:123 (reserved memory)",
    "get_device_platform": "platform_source/basicplatform/drivers/mntn/blackbox/platform_ap/rdr_ap_adapter.c:1065,1091,2110",
    "cma_set_flag": "kernel/dma/contiguous.c:404,441,457 (rmem_cma_setup) and ION reserved-memory callbacks",
}
PROBE_CALLS = {
    ("dpu_share_mem_probe", "mmap_dev_init"): "platform_source/display/drivers/video/dkmd/dpu/azalea/dpu_display_effect.c:1841,1871,1892 (vbe variant also has the edge)",
    ("cxd224x_probe", "init_wqueue"): "drivers/huawei_platform/nfc/cxd224x/cxd224x-i2c.c:126,684,845",
    ("generic_ar_probe", "ar_init"): "platform_source/smart/drivers/channels/flp/smart_ar.c:1451,1567,1589",
    ("igs_probe", "igs_dev_init"): "platform_source/smart/drivers/channels/igs/igs_dev.c:1614,1753,1884",
    ("generic_ble_probe", "ble_channel_register"): "platform_source/smart/drivers/channels/ble/ble_channel.c:512,564,587",
    ("miniisp_probe", "swing_cam_dev_init"): "platform_source/camera/drivers/media/native/igscam/igs_cam_dev.c:407,878,914",
}
PROBE_CALLBACKS = {
    ("oled_spi_drv", "oled_spidev_probe"): "drivers/huawei_platform/hw_oled_spi/oled_spi_interface.c:82,254",
    ("oledfb_driver", "oled_spi_disp_probe"): "drivers/huawei_platform/hw_oled_spi/oled_spi_display.c:823,1059",
    ("media_dpm_driver", "media_dpm_probe"): "platform_source/cee/drivers/freqdump/loadmonitor/loadmonitor_media_kernel.c:133,175 (reviewed variants in source trace)",
    ("pmic_dcxo_cali_driver", "pmic_dcxo_cali_probe"): "platform_source/basicplatform/drivers/mfd/pmic_dcxo/pmic_dcxo_cali.c:132,171",
    ("hisi_timekeeper_driver", "hisi_timekeeper_probe"): "platform_source/basicplatform/drivers/timekeeper/hisi_timekeeper.c:58,90,91,102",
    ("mspc_driver", "mspc_probe"): "platform_source/see/drivers/crypto_core/crypto_core.c:763,832",
    ("hieps_driver", "hieps_probe"): "platform_source/see/drivers/crypto_enhance/crypto_enhance.c:269,355",
}
REMOVE_CALLBACKS = {
    ("igs_platdev", "igs_remove"): "platform_source/smart/drivers/channels/igs/igs_dev.c:1757,1885",
    ("g_swing_cam_platdev", "miniisp_remove"): "platform_source/camera/drivers/media/native/igscam/igs_cam_dev.c:884,915",
}
BOOT_TARGETS = {
    "buddy_track_map": {"memblock_virt_alloc_try_nid_nopanic"},
    "mm_ion_reserve_area": {"of_get_flat_dt_prop"},
    "mm_sec_cma_reserve": {"of_get_flat_dt_prop", "cma_init_reserved_mem"},
    "smemheap_setup": {"of_get_flat_dt_prop"},
    "mm_sec_cma_set_up": {"of_get_flat_dt_prop", "cma_init_reserved_mem"},
    "mm_camera_pool_set_up": {"of_get_flat_dt_prop", "cma_init_reserved_mem"},
    "ddr_inspect_reserve_area": {"of_get_flat_dt_prop"},
    "get_device_platform": {"of_flat_dt_get_machine_name"},
    "cma_set_flag": {"of_get_flat_dt_prop"},
}
EXPECTED = {
    "boot-only-observed": 27,
    "probe-calls-init": 6,
    "probe-pointer-to-init": 7,
    "remove-pointer-to-exit": 2,
}


def classify(section, source, target_section, target):
    edge = source, target
    if (section, target_section) == (".text", ".init.text"):
        if target in BOOT_TARGETS.get(source, ()):
            return "boot-only-observed", BOOT_CALLERS[source]
        if edge in PROBE_CALLS:
            return "probe-calls-init", PROBE_CALLS[edge]
    if (section, target_section) == (".data", ".init.text") and edge in PROBE_CALLBACKS:
        return "probe-pointer-to-init", PROBE_CALLBACKS[edge]
    if (section, target_section) == (".data", ".exit.text") and edge in REMOVE_CALLBACKS:
        return "remove-pointer-to-exit", REMOVE_CALLBACKS[edge]
    raise ValueError(f"unreviewed edge: {section}:{source} -> {target_section}:{target}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=argparse.FileType(encoding="utf-8"))
    args = parser.parse_args()
    rows = []
    counts = Counter()
    for line_no, line in enumerate(args.log, 1):
        if "Section mismatch in reference" not in line:
            continue
        match = WARNING.fullmatch(line.rstrip("\n"))
        if not match:
            parser.error(f"unrecognized warning at line {line_no}")
        section, offset, source, target_section, target = match.groups()
        category, evidence = classify(section, source, target_section, target)
        counts[category] += 1
        rows.append((line_no, section, offset, source, target_section, target, category, evidence))
    if counts != EXPECTED:
        parser.error(f"unexpected category totals: {dict(counts)}")
    writer = csv.writer(sys.stdout, dialect="excel-tab", lineterminator="\n")
    writer.writerow(("log_line", "source_section", "offset", "source", "target_section", "target", "category", "source_evidence"))
    writer.writerows(rows)
    for category, count in sorted(counts.items()):
        print(f"{category}\t{count}", file=sys.stderr)


if __name__ == "__main__":
    main()
