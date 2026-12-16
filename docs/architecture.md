---
title: Compiler architecture
section: INTERNALS
---
# Compiler architecture

The bootstrap is a host-native C17 program. It reads one source file, validates it, and emits C17 for a local C compiler. The front end owns language semantics. The host compiler handles machine code and linking.

## Bootstrap boundary

1. **Source.** Keep physical line numbers and byte columns. Ignore comments outside strings and measure indentation before parsing a statement.
2. **Parsing.** Recursive descent handles suites. Precedence climbing handles expressions. Resolve identifiers to scoped numeric slots so a source identifier never becomes a C identifier.
3. **Checking.** Track type, mutability, lexical depth and reads. Reject an unread binding at scope exit. Track constant arithmetic separately from dynamic checks. Stop at the first diagnostic.
4. **Lowering.** Emit checked operations into an in-memory C translation unit. Sequence intermediate values explicitly and place branch bodies inside braces. Encode string bytes independently of host escapes. Only release generated C after checking succeeds.
5. **Execution.** The driver invokes cc with an argument vector. Temporary files belong to one invocation. Build and run share the same front end as check.

## Target pipeline

Separate parsing from analysis once the language needs cross-function resolution. Retain comments and original byte spans in the syntax tree for the formatter. Intern declarations into a module index shared by the editor, documentation generator and context command.

Lower typed expressions to basic blocks with explicit control-flow edges. At each join intersect proven optional and error facts. Reject a read of a guarded result unless every predecessor established success. Lower direct tail recursion to parallel parameter moves and a back edge.

Run ownership analysis after type checking. Insert retains at shared uses and releases at last use, including early exits. Prove acyclic ownership before accepting captured or native references. Profile aggregate copies before adding uniqueness-based storage reuse. The scalar bootstrap has no managed heap.

## Verification

Compile accepted examples, compare stdout and process status, and check exact rejection codes for invalid programs. Exercise arithmetic boundaries with both constant and variable operands. Keep compilation and execution failures distinguishable. Target macOS arm64 and Linux arm64 and x86-64 first.
