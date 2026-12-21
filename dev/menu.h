// Reviewed V1.2 screen, gesture x, start y and end y. No general touch interface.
static const struct action actions[] = {
#ifdef V1_CONFIRM
    {"confirm", 0xc890a9f0, 180, 295, 295},
#else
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
