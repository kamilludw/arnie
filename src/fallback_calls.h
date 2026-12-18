// Keep external spellings only in call position. callable() owns permission,
// effect and signature checks, including public rejection of driver calls.
static void reference_name(char key[64]) {
    char candidate[64];
    const char *next = peek_name(cur,candidate);
    if (next && *next == '(' && islower((unsigned char)*cur)) {
#define HOST_NAME(fn) #fn,
        static const char *const hosts[] = {
            DRIVER_CALLS(HOST_NAME) DRIVER_INDEXED(HOST_NAME) NULL
        };
#undef HOST_NAME
        bool external = callable(candidate) != NULL;
        for (int i=0; hosts[i]; i++) external |= !strcmp(candidate,hosts[i]);
        if (external) {
            strcpy(key,candidate);
            cur += strlen(key);
            return;
        }
    }
    name(key);
}
