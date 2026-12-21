"""Build the compiler's private allowlist and synchronous C adapters."""
from pathlib import Path

# A borrow is read-only, call-scoped and may never be returned or retained.
CONTRACTS = {
    "Sign": (("int",), "int"),
    "Count": (("borrow", "int"), "int"),
    "At": (("borrow", "int"), "int"),
}


def generate(name, args, result):
    if result != "int" or args not in (("int",), ("borrow", "int")):
        raise ValueError("unsupported native ownership contract")
    if CONTRACTS.get(name) != (args, result):
        raise ValueError("unaudited native signature")
    params = "index"
    inputs = "int64_t value"
    abi = "int64_t, int64_t *"
    call = "value, &out"
    if args[0] == "borrow":
        params = "native_slice"
        inputs = "const String *data, " + inputs
        abi = "const unsigned char *, size_t, " + abi
        call = "(const unsigned char *)data->bytes, data->length, " + call
    entry = (f'{{.name="ioNative{name}",.arity={len(args)},.params={params},'
             '.results=handle,.result_count=2},')
    wrapper = f"""_Static_assert(_Generic(&fixture{name}, int (*)({abi}): 1, default: 0), "native ABI mismatch");
static IoNative ioNative{name}({inputs}) {{
    int64_t out = 0;
    if (fixture{name}({call})) return (IoNative){{0,ioArgumentError}};
    return (IoNative){{out,{{0}}}};
}}
"""
    return entry, wrapper


if __name__ == "__main__":
    entries, wrappers = zip(*(generate(name, *spec) for name, spec in CONTRACTS.items()))
    Path("build/native_calls.inc").write_text("\n".join(entries) + "\n")
    print(Path("src/native_fixture.h").read_text())
    print("typedef struct { int64_t r0; OptIoError r1; } IoNative;")
    print("".join(wrappers))
