"""Read the boot partition's one named file without mounting or writing it."""
import struct


def read_file(read_sectors):
    boot=read_sectors(0,1)
    if len(boot)!=512 or boot[510:512]!=b'\x55\xaa':
        raise ValueError('unexpected FAT boot sector')
    u16=lambda offset:struct.unpack_from('<H',boot,offset)[0]
    u32=lambda offset:struct.unpack_from('<I',boot,offset)[0]
    sector,per_cluster=u16(11),boot[13]
    reserved,tables,count=u16(14),boot[16],u16(17)
    total=u16(19) or u32(32)
    fat_size=u16(22) or u32(36)
    if sector!=512 or not reserved or not tables or not fat_size or not per_cluster or per_cluster>64 or not total:
        raise ValueError('unexpected FAT layout')
    root_sectors=(count*32+511)//512
    root_start=reserved+tables*fat_size
    data_start=root_start+root_sectors
    clusters=(total-data_start)//per_cluster
    width=12 if clusters<4085 else 16 if clusters<65525 else 32
    if not clusters or (count==0)!=(width==32):
        raise ValueError('unexpected FAT kind')
    eoc={12:0xff8,16:0xfff8,32:0x0ffffff8}[width]

    def next_cluster(cluster):
        byte=(3*cluster//2 if width==12 else (width//8)*cluster)
        sector_offset,within=divmod(byte,512)
        fat=read_sectors(reserved+sector_offset,2 if within>508 else 1)
        if width==12:
            next_=int.from_bytes(fat[within:within+2],'little')
            return (next_>>(4 if cluster%2 else 0))&0xfff
        size=width//8
        return int.from_bytes(fat[within:within+size],'little') & (0xffff if width==16 else 0x0fffffff)

    def chain(start,cap):
        checked=set()
        while 2<=start<clusters+2 and start<eoc:
            if start in checked or len(checked)>=cap:
                raise ValueError('FAT chain exceeded the read-only probe bound')
            checked.add(start)
            yield read_sectors(data_start+(start-2)*per_cluster,per_cluster)
            start=next_cluster(start)

    directory=chain(u32(44),16) if width==32 else (read_sectors(root_start,root_sectors),)
    for region in directory:
        for pos in range(0,len(region),32):
            row=region[pos:pos+32]
            if row[0]==0:
                raise ValueError('tryboot.txt absent from boot_a')
            if row[0]==0xe5 or row[11]&0x18 or row[:11]!=b'TRYBOOT TXT':
                continue
            low=struct.unpack_from('<H',row,26)[0]
            high=struct.unpack_from('<H',row,20)[0] if width==32 else 0
            size=struct.unpack_from('<I',row,28)[0]
            if not 0<size<=4096:
                raise ValueError('unexpected tryboot.txt size')
            collected=b''
            for cluster_bytes in chain((high<<16)|low,8):
                collected+=cluster_bytes
                if len(collected)>=size:
                    return collected[:size],width
            raise ValueError('tryboot.txt FAT chain incomplete')
    raise ValueError('tryboot.txt absent from boot_a')
