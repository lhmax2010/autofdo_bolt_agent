printf '@@ current\n'
id -u
uname -a
printf 'fault_around_bytes='; cat /sys/kernel/debug/fault_around_bytes
printf 'read_ahead_kb='; cat /sys/block/mmcblk0/queue/read_ahead_kb
printf '@@ searched\n'
for p in /etc /usr/etc /usr/lib/systemd /usr/lib/tmpfiles.d /usr/lib/resourced /usr/libexec; do
    if test -d "$p"; then
        printf 'path=%s\n' "$p"
        find "$p" -xdev -type f -size -2M ! -name shadow ! -name gshadow             -exec grep -I -nH -E 'fault_around_bytes|fault_around_pages|fault[-_]around' {} +
    else
        printf 'absent=%s\n' "$p"
    fi
done
printf '@@ resourced\n'
ps -eo pid,comm,args | grep '[r]esourced'
systemctl cat resourced.service
printf '@@ exposed_config\n'
for p in /proc/config.gz /boot/config-$(uname -r); do
    ls -ld "$p"
    case "$p" in *.gz) test ! -r "$p" || zcat "$p" | grep -E '^CONFIG_(DEBUG_FS|ARM|PAGE|MEMCG|PSI)' | head -85 ;;
    *) test ! -r "$p" || grep -E '^CONFIG_(DEBUG_FS|ARM|PAGE|MEMCG|PSI)' "$p" | head -85 ;;
    esac
done
printf '@@ end\n'
