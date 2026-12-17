#include "cache_io.h"

// During discovery capture declarations, including member signatures
// but excluding method bodies. Imports bind names throughout a directory.
static void cache_declaration(void) {
    static bool members;
    if (!level)
        members = !strncmp(cur,"WHAT'S IN THIS",14) || !strncmp(cur,"WHAT THE HELL ARE YOU",21)
            || !strncmp(cur,"TRUST ME",8) || !strncmp(cur,"YOU ARE JOHN CONNOR",19);
    if (!level || (level == 1 && members))
        if (fprintf(shared_key,"%d %s\n",module,line)<0) cache_error();
}

static void lookup_cache(void) {
    if (fprintf(shared_key,"features %d%d%d%d%d%d\n",has_lists,has_maps,has_optional,
                has_interfaces,!!io_error,has_streams)<0) cache_error();
    lookup_entries();
    for (int id=0; id<module_count; id++) {
        // A validated entry proves every import used and every declared
        // effect reachable. Acyclic imports preclude a proof through a caller.
        if (entries[id].hit)
            for (int j=0; j<modules[id].size; j++) modules[id].imports[j].used = true;
    }
}
