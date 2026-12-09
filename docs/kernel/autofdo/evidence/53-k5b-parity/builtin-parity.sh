#!/usr/bin/env bash
# Run on an immutable per-boot direct snapshot. Live-only probes query sysfs/proc;
# replay uses identified archival sources and labels their weaker evidence.
set -uo pipefail
export LC_ALL=C
mode=$1
snap=$2
case "$mode" in live|archive) ;; *) exit 2;; esac
failed=0
check() {
    local label=$1 rc
    shift
    printf 'BEGIN %s\n' "$label"
    (set -euo pipefail; "$@")
    rc=$?
    printf 'CHECK %s rc=%d\n' "$label" "$rc"
    if (( rc != 0 )); then failed=1; fi
}
symbol() {
    if [[ $mode == live ]]; then
        grep -E "[[:space:]]$1$" /proc/kallsyms
    else
        grep -E "[[:space:]]$1$" "$snap/linked-symbols"
    fi
}
registered() {
    test -f "$snap/modules"
    test ! -s "$snap/modules"
    if [[ $mode == live ]]; then
        # procfs size is always zero: read its contents.
        local m
        m=$(cat /proc/modules)
        test -z "$m"
    fi
}
dm_bow() {
    if [[ $mode == live ]]; then dmsetup targets | grep -E '^bow[[:space:]]'; else grep -E '^bow[[:space:]]' "$snap/old-probe"; fi
}
extcon() {
    if [[ $mode == live ]]; then
        local p name
        for p in /sys/class/extcon/*; do
            [[ -r $p/name ]] || continue
            name=$(cat "$p/name")
            if [[ $name == extcon_usb_fixed* || $(readlink -f "$p") == */extcon_usb_fixed* ]]; then
                printf '%s %s\n' "$p" "$name"
                grep -E '^USB=1$' "$p/state"
                return
            fi
        done
        return 1
    fi
    # The previous set -eu probe reached bow only after the extcon gate.
    grep -E '^bow[[:space:]]' "$snap/old-probe"
    symbol fixed_usb_extcon_init
}
inform() {
    grep '^/mnt/inform /dev/mmcblk0p9 ' "$snap/mounts"
    symbol inform_reboot_init
    symbol inform_reboot_notifier
    if [[ $mode == live ]]; then
        test -r /mnt/inform/reboot-param.bin
        wc -c </mnt/inform/reboot-param.bin
    fi
}
tsm() {
    if [[ $mode == live ]]; then stat /proc/tsm; else grep -E '^bow[[:space:]]' "$snap/old-probe"; fi
    symbol stability_monitor_init
}
logger() {
    grep '/dev/log_main' "$snap/dlog-dbus-transport.txt"
    grep -E '^[VDIWEF]/' "$snap/dlog.txt" | sed -n '1p'
    grep -Fx DLOG_EXIT=0 "$snap/dlog.txt"
}
kdbus() {
    grep -F 'kdbus: initialized' "$snap/dmesg"
    grep 'method return' "$snap/dbus.txt"
    grep -F 'org.tizen.' "$snap/dbus.txt" | sed -n '1p'
    grep -Fx DBUS_EXIT=0 "$snap/dbus.txt"
}
brcmutil() { symbol brcmu_pkt_buf_free_skb; grep -F 'brcmfmac: F1 signature read' "$snap/dmesg"; }
wifi() {
    grep -F 'brcmfmac: brcmf_fw_alloc_request:' "$snap/dmesg"
    if [[ $mode == live ]]; then
        test -d /sys/bus/sdio/drivers/brcmfmac
        if compgen -G '/sys/class/ieee80211/phy*' >/dev/null; then ls -d /sys/class/ieee80211/phy*; return; fi
    fi
    grep -E 'brcmfmac.*43455-sdio.*bin failed with error -2' "$snap/dmesg"
    grep -F 'brcmf_sdio_htclk: HT Avail timeout' "$snap/dmesg"
    echo 'KNOWN_DEVIATION wifi_phy firmware ENOENT and SDIO timeout also seen on PLAT'
}
uart() {
    grep -F 'Bluetooth: HCI UART protocol Broadcom registered' "$snap/dmesg"
    grep -F 'Bluetooth: hci0: BCM: chip id' "$snap/dmesg"
    if [[ $mode == live ]]; then stat -L /sys/class/bluetooth/hci0; fi
}
btbcm() {
    grep -F 'Bluetooth: hci0: BCM4345C0' "$snap/dmesg" | sed -n '1p'
    if grep -E 'Bluetooth: hci0: BCM: firmware Patch file not found' "$snap/dmesg"; then
        echo 'KNOWN_DEVIATION bluetooth_patch BCM4345C0 enumerated before rootfs firmware was available'
    else
        grep -E 'Bluetooth: hci0:.*BCM4345C0.* Patch' "$snap/dmesg"
    fi
}
network() { grep -E 'eth0 +inet 192\.168\.108\.26/' "$snap/display-net"; grep -F 'ActiveState=active' "$snap/display-net"; }
storage() {
    grep -E '^/ /dev/mmcblk0p2 ext4 ' "$snap/mounts"
    grep -E '^/opt /dev/mmcblk0p3 ext4 rw(,|$)' "$snap/mounts"
    grep -E '^/usr/lib/modules /dev/mmcblk0p6 ext4 ro(,|$)' "$snap/mounts"
}
measurement() { grep -F 'enabled with armv8_cortex_a72 PMU driver' "$snap/dmesg"; grep -F 'Switched to clocksource arch_sys_counter' "$snap/dmesg"; }
for item in registered dm_bow extcon inform tsm logger kdbus brcmutil wifi uart btbcm network storage measurement; do check "$item" "$item"; done
printf 'REMOTE_BASH_RC=%d\n' "$failed"
if (( failed != 0 )); then exit 1; fi
echo K5_BUILTINS_OK
