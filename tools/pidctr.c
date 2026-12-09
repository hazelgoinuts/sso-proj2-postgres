// pidctr: print per-process CPU counters from proc_pid_rusage(RUSAGE_INFO_V6).
// No root needed for processes owned by the same user.
// Usage: pidctr <pid> [<pid> ...]
// Output (one TSV line per pid that is still alive):
//   pid instructions cycles p_instructions p_cycles user_ns system_ns energy_nj runnable_ns
#include <libproc.h>
#include <mach/mach_time.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/resource.h>

int main(int argc, char **argv) {
    mach_timebase_info_data_t tb;
    mach_timebase_info(&tb);
    for (int i = 1; i < argc; i++) {
        int pid = atoi(argv[i]);
        struct rusage_info_v6 ri;
        if (proc_pid_rusage(pid, RUSAGE_INFO_V6, (rusage_info_t *)&ri) != 0)
            continue;  // process exited or not permitted
        // user/system times are in mach absolute time units
        unsigned long long u = ri.ri_user_time * tb.numer / tb.denom;
        unsigned long long s = ri.ri_system_time * tb.numer / tb.denom;
        unsigned long long r = ri.ri_runnable_time * tb.numer / tb.denom;
        printf("%d\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\n", pid,
               (unsigned long long)ri.ri_instructions,
               (unsigned long long)ri.ri_cycles,
               (unsigned long long)ri.ri_pinstructions,
               (unsigned long long)ri.ri_pcycles, u, s,
               (unsigned long long)ri.ri_energy_nj, r);
    }
    return 0;
}
