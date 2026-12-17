int64_t driverParity(void) {
    static const char script[] = {
#include "../build/parity.inc"
    };
    char **args = calloc((size_t)command_count+4,sizeof *args);
    if (!args) return 2;
    args[0]="python3";
    args[1]="-I";
    args[2]="-c";
    args[3]=(char *)script;
    args[4]=command_args[0];
    for (int i=2; i<command_count; i++) args[i+3]=command_args[i];
    execvp(args[0],args);
    perror("python3");
    free(args);
    return 2;
}

int64_t driverConformance(void) {
    static const char script[] = {
#include "../build/conformance.inc"
    };
    execlp("python3","python3","-I","-c",script,command_args[0],command_args[2],(char *)NULL);
    perror("python3");
    return 2;
}
