// Reviewed V1.2 screen, gesture x, start y and end y. No general touch interface.
static const struct action actions[] = {
#ifdef V1_CONFIRM
    {"confirm", 0xc890a9f0, 180, 295, 295},
#else
    {"uplibrary", 0x9e9e308a, 19, 44, 44},
    {"uplists", 0xabf977af, 19, 44, 44},
    {"upplaylists", 0x2d29ebf9, 19, 44, 44},
    {"custom", 0x2d29ebf9, 69, 281, 281},
    {"playlists", 0xabf977af, 61, 218, 218},
    {"lists", 0x51ebd032, 61, 227, 227},
    {"more", 0x9e9e308a, 105, 273, 68},
    {"library", 0x3e051a78, 56, 94, 94},
    {"nostream", 0x6b55aba7, 60, 290, 290},
    {"stream", 0x3e051a78, 176, 95, 95},
    {"top", 0xb7a0ddec, 107, 65, 278},
    {"radio", 0xd71c2fd6, 112, 184, 184},
    {"music", 0xd71c2fd6, 112, 92, 92},
    {"fallback", 0xc364a8c6, 112, 92, 92},
    {"home", 0x3e051a78, 110, 266, 58},
    {"settings", 0xb7a0ddec, 179, 226, 226},
    {"system", 0x7b55ce2e, 61, 110, 110},
    {"scroll", 0x1d11b624, 110, 284, 72},
    {"second", 0x02c30e77, 110, 284, 72},
    {"third", 0xfcd1031f, 110, 284, 72},
    {"fourth", 0xeff792f9, 110, 284, 72},
    {"firmware", 0x95fbae3c, 110, 202, 202},
    {"sdcard", 0x3b6998c9, 110, 93, 93},
    {"cancel", 0xc890a9f0, 60, 294, 294},
    {"back", 0x3b6998c9, 20, 45, 45},
    {"leave", 0x95fbae3c, 20, 45, 45},
    {"exit", 0x7b55ce2e, 20, 45, 45},
#endif
};
