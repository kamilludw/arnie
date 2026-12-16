// Private ABI for the generated driver. No language-level process API.
#include <stdint.h>
#define DRIVER_CALLS(X) \
    X(driverOpen) X(driverUsage) X(driverCheck) X(driverStats) X(driverJson) \
    X(driverGenerate) X(driverPublish) X(driverDestination) \
    X(driverTemporary) X(driverLink) X(driverExecute) X(driverCleanup)
#define DECLARE(name) int64_t name(void);
DRIVER_CALLS(DECLARE)
#undef DECLARE
