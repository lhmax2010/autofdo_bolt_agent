/* Adapted from M6 m6_entry_runtime.c. Copy build ID while the loader owns its mapping. */
struct location {
    uintptr_t call_site;
    uintptr_t return_pc;
    uintptr_t bias;
    unsigned char build_id[MAX_BUILD_ID];
    size_t id_len;
};

static bool build_id(const struct dl_phdr_info *info, struct location *loc) {
    for (ElfW(Half) i = 0; i < info->dlpi_phnum; ++i) {
        const ElfW(Phdr) *segment = &info->dlpi_phdr[i];
        if (segment->p_type != PT_NOTE || !segment->p_memsz)
            continue;
        const unsigned char *notes =
            (const unsigned char *)(info->dlpi_addr + segment->p_vaddr);
        size_t rem = segment->p_memsz;
        while (rem >= sizeof(ElfW(Nhdr))) {
            ElfW(Nhdr) note;
            memcpy(&note, notes, sizeof(note));
            notes += sizeof(note);
            rem -= sizeof(note);
            if (note.n_namesz > rem || note.n_descsz > rem)
                break;
            size_t nname = ((size_t)note.n_namesz + 3) & ~(size_t)3;
            size_t ndesc = ((size_t)note.n_descsz + 3) & ~(size_t)3;
            if (nname > rem || ndesc > rem - nname)
                break;
            if (note.n_type == NT_GNU_BUILD_ID && note.n_namesz == 4 &&
                memcmp(notes, "GNU", 4) == 0 && note.n_descsz &&
                note.n_descsz <= MAX_BUILD_ID) {
                memcpy(loc->build_id, notes + nname, note.n_descsz);
                loc->id_len = note.n_descsz;
                return true;
            }
            notes += nname + ndesc;
            rem -= nname + ndesc;
        }
    }
    return false;
}

static int locate(struct dl_phdr_info *info, size_t size, void *opaque) {
    (void)size;
    struct location *loc = opaque;
    for (ElfW(Half) i = 0; i < info->dlpi_phnum; ++i) {
        const ElfW(Phdr) *segment = &info->dlpi_phdr[i];
        if (segment->p_type != PT_LOAD || !(segment->p_flags & PF_X))
            continue;
        uintptr_t start = info->dlpi_addr + segment->p_vaddr;
        if (loc->call_site < start || loc->call_site - start >= segment->p_memsz)
            continue;
        loc->bias = info->dlpi_addr;
        return build_id(info, loc);
    }
    return 0;
}

