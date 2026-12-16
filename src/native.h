// Private ABI for the generated driver. No language-level process API.
#include <stdint.h>
#define DRIVER_CALLS(X) \
    X(driverOpen) X(driverUsage) X(driverCheck) X(driverStats) \
    X(driverLine) X(driverHeader) X(driverFormat) X(driverCases) X(driverInspect) \
    X(driverLayout) X(driverFlush) X(driverResolve) X(driverIr) \
    X(driverParity) X(driverScan) X(driverConformance) \
    X(driverGenerate) X(driverPublish) X(driverDestination) \
    X(driverTemporary) X(driverLink) X(driverExecute) X(driverCleanup)
#define DECLARE(name) int64_t name(void);
DRIVER_CALLS(DECLARE)
#undef DECLARE
#define DRIVER_INDEXED(X) X(driverPeek) X(driverPut) X(driverMark) X(driverFault) X(driverField)
#define DECLARE(name) int64_t name(int64_t);
DRIVER_INDEXED(DECLARE)
#undef DECLARE
