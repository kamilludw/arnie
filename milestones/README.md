# Milestone queue

Each row is a single assignment. The next eligible row is the first unreleased version whose predecessor has shipped. Use the corresponding brief and [test-first policy](../AGENTS.md). The live state is [releases](https://github.com/kludw/arnie/releases), [branches](https://github.com/kludw/arnie/branches) and [CI](https://github.com/kludw/arnie/actions). Do not maintain a second progress checklist.

| Version | Deliverable | Requires |
|---|---|---|
| [0.3.0](0.3.0.md) | Immutable structs | 0.2.0 |
| [0.3.1](0.3.1.md) | Indexed locals and emission-free checks | 0.3.0 |
| [0.3.2](0.3.2.md) | Deterministic diagnostics and source spans | 0.3.1 |
| [0.3.3](0.3.3.md) | Scalable declaration storage | 0.3.2 |
| [0.3.4](0.3.4.md) | No-copy validation and formatter stability | 0.3.3 |
| [0.4.0](0.4.0.md) | Enums with payloads | 0.3.4 |
| [0.4.1](0.4.1.md) | Compact variant layout | 0.4.0 |
| [0.5.0](0.5.0.md) | Exhaustive matching | 0.4.1 |
| [0.5.1](0.5.1.md) | Match dispatch and evaluation counts | 0.5.0 |
| [0.6.0](0.6.0.md) | Optional values | 0.5.1 |
| [0.6.1](0.6.1.md) | Optional flow diagnostics | 0.6.0 |
| [0.7.0](0.7.0.md) | Multiple returns and checked error pairs | 0.6.1 |
| [0.7.1](0.7.1.md) | Checked error provenance | 0.7.0 |
| [0.7.2](0.7.2.md) | Native test and assertion runner | 0.7.1 |
| [0.7.3](0.7.3.md) | Native benchmarking | 0.7.2 |
| [0.8.0](0.8.0.md) | Owned strings and ARC | 0.7.3 |
| [0.8.1](0.8.1.md) | ARC accounting and lifetime checks | 0.8.0 |
| [0.8.2](0.8.2.md) | String builders and interpolation | 0.8.1 |
| [0.9.0](0.9.0.md) | Bytes and UTF-8 | 0.8.2 |
| [0.9.1](0.9.1.md) | Checked binary64 arithmetic | 0.9.0 |
| [0.10.0](0.10.0.md) | Lists and iteration | 0.9.1 |
| [0.10.1](0.10.1.md) | Unique list storage reuse | 0.10.0 |
| [0.11.0](0.11.0.md) | Maps and symbol lookup | 0.10.1 |
| [0.11.1](0.11.1.md) | Map growth and deletion | 0.11.0 |
| [0.12.0](0.12.0.md) | Nested data and compiler records | 0.11.1 |
| [0.12.1](0.12.1.md) | Explicit interface dispatch | 0.12.0 |
| [0.13.0](0.13.0.md) | File and command-line I/O | 0.12.1 |
| [0.13.1](0.13.1.md) | Buffered I/O and close errors | 0.13.0 |
| [0.14.0](0.14.0.md) | Modules and imports | 0.13.1 |
| [0.14.1](0.14.1.md) | Incremental module cache | 0.14.0 |
| [0.14.2](0.14.2.md) | Bounded parallel builds | 0.14.1 |
| [0.14.3](0.14.3.md) | Compact API and project context | 0.14.2 |
| [0.15.0](0.15.0.md) | Lexer in Arnie | 0.14.3 |
| [0.16.0](0.16.0.md) | Parser in Arnie | 0.15.0 |
| [0.16.1](0.16.1.md) | Parser recovery at scale | 0.16.0 |
| [0.17.0](0.17.0.md) | Name resolution in Arnie | 0.16.1 |
| [0.18.0](0.18.0.md) | Type and effect checks in Arnie | 0.17.0 |
| [0.18.1](0.18.1.md) | Differential compiler conformance | 0.18.0 |
| [0.19.0](0.19.0.md) | Typed IR and ownership in Arnie | 0.18.1 |
| [0.19.1](0.19.1.md) | Verified IR optimisation | 0.19.0 |
| [0.20.0](0.20.0.md) | C emitter in Arnie | 0.19.1 |
| [0.20.1](0.20.1.md) | Generated code quality | 0.20.0 |
| [0.21.0](0.21.0.md) | Native driver in Arnie | 0.20.1 |
| [0.22.0](0.22.0.md) | Formatter and diagnostics parity | 0.21.0 |
| [0.22.1](0.22.1.md) | Reproducible build manifests | 0.22.0 |
| [0.23.0](0.23.0.md) | Self-compilation proof | 0.22.1 |
| [0.23.1](0.23.1.md) | Self-hosted performance parity | 0.23.0 |
| [0.23.2](0.23.2.md) | Compiler component identity | 0.23.1 |
| [0.23.3](0.23.3.md) | Private driver calls | 0.23.2 |
| [0.23.4](0.23.4.md) | Module graphs in Arnie | 0.23.3 |
| [0.23.5](0.23.5.md) | Record and enum lowering | 0.23.4 |
| [0.23.6](0.23.6.md) | Multiple results and errors | 0.23.5 |
| [0.23.7](0.23.7.md) | Lists and iteration | 0.23.6 |
| [0.23.8](0.23.8.md) | Maps and lookup | 0.23.7 |
| [0.23.9](0.23.9.md) | Byte and string operations | 0.23.8 |
| [0.23.10](0.23.10.md) | Runtime library and tooling | 0.23.9 |
| [0.23.11](0.23.11.md) | Independent Arnie checker | 0.23.10 |
| [0.23.12](0.23.12.md) | Scanner translation | 0.23.11 |
| [0.23.13](0.23.13.md) | Driver translation | 0.23.12 |
| [0.23.14](0.23.14.md) | Independent compiler build | 0.23.13 |
| [0.23.15](0.23.15.md) | Independent fixed point | 0.23.14 |
| [0.24.0](0.24.0.md) | Uppercase identifiers in the C compiler | 0.23.15 |
| [0.25.0](0.25.0.md) | Named function values | 0.24.0 |
| [0.26.0](0.26.0.md) | Effect-aware callbacks and function composition | 0.25.0 |
| [0.27.0](0.27.0.md) | Explicit typed lambdas | 0.26.0 |
| [0.28.0](0.28.0.md) | Immutable closures | 0.27.0 |
| [0.29.0](0.29.0.md) | Collection chaining | 0.28.0 |
| [0.30.0](0.30.0.md) | Loop fusion | 0.29.0 |
| [0.31.0](0.31.0.md) | Ordered sets | 0.30.0 |
| [0.32.0](0.32.0.md) | Stable sorting and search | 0.31.0 |
| [0.33.0](0.33.0.md) | Numeric library | 0.32.0 |
| [0.34.0](0.34.0.md) | Decimal arithmetic | 0.33.0 |
| [0.35.0](0.35.0.md) | Unicode text | 0.34.0 |
| [0.36.0](0.36.0.md) | String operations | 0.35.0 |
| [0.37.0](0.37.0.md) | Pattern matching library | 0.36.0 |
| [0.38.0](0.38.0.md) | Binary codecs | 0.37.0 |
| [0.39.0](0.39.0.md) | Base encodings | 0.38.0 |
| [0.40.0](0.40.0.md) | Time and duration | 0.39.0 |
| [0.41.0](0.41.0.md) | Time zones | 0.40.0 |
| [0.42.0](0.42.0.md) | Random sources | 0.41.0 |
| [0.43.0](0.43.0.md) | Filesystem and paths | 0.42.0 |
| [0.44.0](0.44.0.md) | Streams and buffering | 0.43.0 |
| [0.45.0](0.45.0.md) | Processes and environment | 0.44.0 |
| [0.46.0](0.46.0.md) | CLI options | 0.45.0 |
| [0.47.0](0.47.0.md) | Structured logging | 0.46.0 |
| [0.48.0](0.48.0.md) | JSON values | 0.47.0 |
| [0.49.0](0.49.0.md) | Typed JSON | 0.48.0 |
| [0.50.0](0.50.0.md) | CSV streaming | 0.49.0 |
| [0.51.0](0.51.0.md) | Configuration files | 0.50.0 |
| [0.52.0](0.52.0.md) | Compression | 0.51.0 |
| [0.53.0](0.53.0.md) | Archives | 0.52.0 |
| [0.54.0](0.54.0.md) | Resource lifetimes | 0.53.0 |
| [0.55.0](0.55.0.md) | Task scopes | 0.54.0 |
| [0.56.0](0.56.0.md) | Cancellation and deadlines | 0.55.0 |
| [0.57.0](0.57.0.md) | Bounded workers | 0.56.0 |
| [0.58.0](0.58.0.md) | Task communication | 0.57.0 |
| [0.59.0](0.59.0.md) | Parallel memory safety | 0.58.0 |
| [0.60.0](0.60.0.md) | Scheduler observability | 0.59.0 |
| [0.61.0](0.61.0.md) | Network streams | 0.60.0 |
| [0.62.0](0.62.0.md) | URLs and queries | 0.61.0 |
| [0.63.0](0.63.0.md) | HTTP client | 0.62.0 |
| [0.64.0](0.64.0.md) | HTTP server | 0.63.0 |
| [0.65.0](0.65.0.md) | TLS integration | 0.64.0 |
| [0.66.0](0.66.0.md) | Routing and middleware | 0.65.0 |
| [0.67.0](0.67.0.md) | HTML templates | 0.66.0 |
| [0.68.0](0.68.0.md) | Database interfaces | 0.67.0 |
| [0.69.0](0.69.0.md) | Connection pooling | 0.68.0 |
| [0.70.0](0.70.0.md) | Service lifecycle | 0.69.0 |
| [0.71.0](0.71.0.md) | Module manifests | 0.70.0 |
| [0.72.0](0.72.0.md) | Version resolution | 0.71.0 |
| [0.73.0](0.73.0.md) | Dependency lockfiles | 0.72.0 |
| [0.74.0](0.74.0.md) | Vendoring and offline builds | 0.73.0 |
| [0.75.0](0.75.0.md) | Documentation generator | 0.74.0 |
| [0.76.0](0.76.0.md) | Language server core | 0.75.0 |
| [0.76.1](0.76.1.md) | String and byte prefix and suffix checks | 0.76.0 |
| [0.76.2](0.76.2.md) | Buffered line reads | 0.76.1 |
| [0.77.0](0.77.0.md) | Semantic navigation | 0.76.2 |
| [0.77.1](0.77.1.md) | Exact reads and bounded stream copies | 0.77.0 |
| [0.77.2](0.77.2.md) | Lexical file paths | 0.77.1 |
| [0.78.0](0.78.0.md) | Safe fixes | 0.77.2 |
| [0.78.1](0.78.1.md) | Deterministic directory walks | 0.78.0 |
| [0.78.2](0.78.2.md) | Environment lookup | 0.78.1 |
| [0.79.0](0.79.0.md) | Static analysis | 0.78.2 |
| [0.79.1](0.79.1.md) | Scoped temporary files and directories | 0.79.0 |
| [0.79.2](0.79.2.md) | Child process deadlines | 0.79.1 |
| [0.80.0](0.80.0.md) | Property testing | 0.79.2 |
| [0.80.1](0.80.1.md) | Duration text | 0.80.0 |
| [0.80.2](0.80.2.md) | Cancellable timers | 0.80.1 |
| [0.81.0](0.81.0.md) | Coverage reporting | 0.80.2 |
| [0.81.1](0.81.1.md) | Signed variable-length integers | 0.81.0 |
| [0.81.2](0.81.2.md) | Streaming JSON values | 0.81.1 |
| [0.82.0](0.82.0.md) | Deterministic test environments | 0.81.2 |
| [0.82.1](0.82.1.md) | IP addresses and networks | 0.82.0 |
| [0.82.2](0.82.2.md) | Ordered form query fields | 0.82.1 |
| [0.83.0](0.83.0.md) | Profiling | 0.82.2 |
| [0.83.1](0.83.1.md) | HTTP requests and responses | 0.83.0 |
| [0.83.2](0.83.2.md) | Outbound HTTPS requests | 0.83.1 |
| [0.84.0](0.84.0.md) | Execution tracing | 0.83.2 |
| [0.84.1](0.84.1.md) | Streaming multipart forms | 0.84.0 |
| [0.84.2](0.84.2.md) | HTTP handler tests | 0.84.1 |
| [0.85.0](0.85.0.md) | Build cache resilience | 0.84.2 |
| [0.85.1](0.85.1.md) | Streaming XML tokens | 0.85.0 |
| [0.85.2](0.85.2.md) | Reproducible embedded assets | 0.85.1 |
| [0.86.0](0.86.0.md) | Apple silicon deployment | 0.85.2 |
| [0.86.1](0.86.1.md) | Checked integer text conversions | 0.86.0 |
| [0.86.2](0.86.2.md) | Unicode whitespace and fields | 0.86.1 |
| [0.87.0](0.87.0.md) | Restricted native bindings | 0.86.2 |
| [0.87.1](0.87.1.md) | Single-pass string cuts | 0.87.0 |
| [0.87.2](0.87.2.md) | Byte search and splitting | 0.87.1 |
| [0.88.0](0.88.0.md) | Portable runtime contract | 0.87.2 |
| [0.88.1](0.88.1.md) | Incremental UTF-8 decoding | 0.88.0 |
| [0.88.2](0.88.2.md) | Repeated regular expression matches | 0.88.1 |
| [0.89.0](0.89.0.md) | Optimised release builds | 0.88.2 |
| [0.89.1](0.89.1.md) | Quoted string conversions | 0.89.0 |
| [0.89.2](0.89.2.md) | Aligned text tables | 0.89.1 |
| [0.90.0](0.90.0.md) | Large project scaling | 0.89.2 |
| [0.90.1](0.90.1.md) | Integer bit operations | 0.90.0 |
| [0.90.2](0.90.2.md) | Stable priority queues | 0.90.1 |
| [0.91.0](0.91.0.md) | Long-running reliability | 0.90.2 |
| [0.91.1](0.91.1.md) | Filesystem glob patterns | 0.91.0 |
| [0.91.2](0.91.2.md) | In-memory filesystem fixtures | 0.91.1 |
| [0.92.0](0.92.0.md) | Independent reference workloads | 0.91.2 |
| [0.92.1](0.92.1.md) | Zlib streams | 0.92.0 |
| [0.92.2](0.92.2.md) | MIME media types | 0.92.1 |
| [0.93.0](0.93.0.md) | Compatibility tooling | 0.92.2 |
| [0.93.1](0.93.1.md) | Quoted-printable streams | 0.93.0 |
| [0.93.2](0.93.2.md) | Mailbox address lists | 0.93.1 |
| [0.94.0](0.94.0.md) | Migration assistant | 0.93.2 |
| [0.94.1](0.94.1.md) | HTTP cookie parsing | 0.94.0 |
| [0.94.2](0.94.2.md) | Raster image values | 0.94.1 |
| [0.95.0](0.95.0.md) | Distribution artifacts | 0.94.2 |
| [0.95.1](0.95.1.md) | PNG image I/O | 0.95.0 |
| [0.95.2](0.95.2.md) | Image composition | 0.95.1 |
| [0.96.0](0.96.0.md) | Release provenance | 0.95.2 |
| [0.97.0](0.97.0.md) | Conformance suite | 0.96.0 |
| [0.98.0](0.98.0.md) | Release candidate one | 0.97.0 |
| [0.99.0](0.99.0.md) | Release candidate two | 0.98.0 |
| [0.99.1](0.99.1.md) | Loop discard bindings | 0.99.0 |
| [0.99.2](0.99.2.md) | SQLite schema changes | 0.99.1 |
| [0.99.3](0.99.3.md) | TCP listener restart | 0.99.2 |
| [0.99.4](0.99.4.md) | Formatting nested modules | 0.99.3 |
| [0.99.5](0.99.5.md) | Multiline expressions | 0.99.4 |
| [0.99.6](0.99.6.md) | Explicit exit statements | 0.99.5 |
| [0.99.7](0.99.7.md) | Named constants | 0.99.6 |
| [0.99.8](0.99.8.md) | Escaping handle diagnostics | 0.99.7 |
| [0.99.9](0.99.9.md) | Short-circuit error guards | 0.99.8 |
| [0.99.10](0.99.10.md) | Explicit result forwarding | 0.99.9 |
| [0.99.11](0.99.11.md) | Stable error matching | 0.99.10 |
| [0.99.12](0.99.12.md) | Explicit failure messages | 0.99.11 |
| [0.99.13](0.99.13.md) | Integer bit operations | 0.99.12 |
| [0.99.14](0.99.14.md) | Immutable list replacement | 0.99.13 |
| [0.99.15](0.99.15.md) | Unique map replacement | 0.99.14 |
| [0.99.16](0.99.16.md) | Shared task projections | 0.99.15 |
| [0.99.17](0.99.17.md) | Task stack safety | 0.99.16 |
| [0.99.18](0.99.18.md) | Concurrent trap reporting | 0.99.17 |
| [0.99.19](0.99.19.md) | Lists of maps | 0.99.18 |
| [0.99.20](0.99.20.md) | Short reads on live streams | 0.99.19 |
| [0.99.21](0.99.21.md) | Strict SQLite identifiers | 0.99.20 |
| [0.99.22](0.99.22.md) | SQLite connection policies | 0.99.21 |
| [0.99.23](0.99.23.md) | SQLite constraint reporting | 0.99.22 |
| [0.99.24](0.99.24.md) | SQLite typed values | 0.99.23 |
| [0.99.25](0.99.25.md) | Child process input | 0.99.24 |
| [0.99.26](0.99.26.md) | Repeated HTTP headers | 0.99.25 |
| [0.99.27](0.99.27.md) | Listener error recovery | 0.99.26 |
| [0.99.28](0.99.28.md) | HTTP error responses | 0.99.27 |
| [0.99.29](0.99.29.md) | Configurable body limits | 0.99.28 |
| [0.99.30](0.99.30.md) | Handler failure isolation | 0.99.29 |
| [0.99.31](0.99.31.md) | Bounded request concurrency | 0.99.30 |
| [0.99.32](0.99.32.md) | SHA-256 digests | 0.99.31 |
| [0.99.33](0.99.33.md) | HMAC authentication | 0.99.32 |
| [0.99.34](0.99.34.md) | Constant-time comparison | 0.99.33 |
| [0.99.35](0.99.35.md) | Password hashing and verification | 0.99.34 |
| [0.99.36](0.99.36.md) | File-local runtime diagnostics | 0.99.35 |
| [0.99.37](0.99.37.md) | Directory reader errors | 0.99.36 |
| [0.99.38](0.99.38.md) | Recursion diagnostics | 0.99.37 |
| [0.99.39](0.99.39.md) | Builtin call diagnostics | 0.99.38 |
| [0.99.40](0.99.40.md) | Compound optional proofs | 0.99.39 |
| [0.99.41](0.99.41.md) | Unconditional true loops | 0.99.40 |
| [0.99.42](0.99.42.md) | Pure interface implementations | 0.99.41 |
| [0.99.43](0.99.43.md) | Root project tests | 0.99.42 |
| [0.99.44](0.99.44.md) | UTC range handling | 0.99.43 |
| [0.99.45](0.99.45.md) | Large literal compilation | 0.99.44 |
| [0.99.46](0.99.46.md) | Constant list reuse | 0.99.45 |
| [0.99.47](0.99.47.md) | Collection updates across calls | 0.99.46 |
| [0.99.48](0.99.48.md) | Removing the last list item | 0.99.47 |
| [0.99.49](0.99.49.md) | Owned byte buffers | 0.99.48 |
| [0.99.50](0.99.50.md) | Read-only record arguments | 0.99.49 |
| [0.99.51](0.99.51.md) | Decimal float parsing | 0.99.50 |
| [0.99.52](0.99.52.md) | Shortest float text | 0.99.51 |
| [0.99.53](0.99.53.md) | Float bit conversion | 0.99.52 |
| [0.99.54](0.99.54.md) | Float math functions | 0.99.53 |
| [0.99.55](0.99.55.md) | Unicode scalar encoding | 0.99.54 |
| [0.99.56](0.99.56.md) | String ordering | 0.99.55 |
| [0.99.57](0.99.57.md) | Integer map keys | 0.99.56 |
| [0.99.58](0.99.58.md) | Structural equality | 0.99.57 |
| [0.99.59](0.99.59.md) | Immutable record updates | 0.99.58 |
| [0.99.60](0.99.60.md) | Partial variant inspection | 0.99.59 |
| [0.99.61](0.99.61.md) | Explicit child environments | 0.99.60 |
| [0.99.62](0.99.62.md) | PNG input compatibility | 0.99.61 |
| [0.99.63](0.99.63.md) | Numeric string keys | 0.99.62 |
| [0.99.64](0.99.64.md) | Small list growth | 0.99.63 |
| [0.99.65](0.99.65.md) | Append ownership traffic | 0.99.64 |
| [0.99.66](0.99.66.md) | Scalar list cleanup | 0.99.65 |
| [0.99.67](0.99.67.md) | List concatenation and filling | 0.99.66 |
| [0.99.68](0.99.68.md) | Map insertion work | 0.99.67 |
| [0.99.69](0.99.69.md) | Integer set lookup | 0.99.68 |
| [0.99.70](0.99.70.md) | Constant table literals | 0.99.69 |
| [0.99.71](0.99.71.md) | Repeated pure calls | 0.99.70 |
| [0.99.72](0.99.72.md) | Persistent list snapshots | 0.99.71 |
| [0.99.73](0.99.73.md) | Nested collection updates | 0.99.72 |
| [0.99.74](0.99.74.md) | Record field updates | 0.99.73 |
| [0.99.75](0.99.75.md) | Table deletion and set union | 0.99.74 |
| [0.99.76](0.99.76.md) | List front removal | 0.99.75 |
| [0.99.77](0.99.77.md) | Slice iteration | 0.99.76 |
| [0.99.78](0.99.78.md) | Adaptive sorting | 0.99.77 |
| [0.99.79](0.99.79.md) | Stream cleanup scope | 0.99.78 |
| [0.99.80](0.99.80.md) | Record iteration ownership | 0.99.79 |
| [0.99.81](0.99.81.md) | Shared list reads | 0.99.80 |
| [0.99.82](0.99.82.md) | Bounded task scheduling | 0.99.81 |
| [0.99.83](0.99.83.md) | Integer shifts and wrapping | 0.99.82 |
| [0.99.84](0.99.84.md) | Unchanged text results | 0.99.83 |
| [0.99.85](0.99.85.md) | Short string storage | 0.99.84 |
| [0.99.86](0.99.86.md) | Integer formatting | 0.99.85 |
| [0.99.87](0.99.87.md) | Byte and text search | 0.99.86 |
| [0.99.88](0.99.88.md) | Search from an offset | 0.99.87 |
| [0.99.89](0.99.89.md) | Single regex match | 0.99.88 |
| [0.99.90](0.99.90.md) | Buffered readers | 0.99.89 |
| [0.99.91](0.99.91.md) | Buffered output fragments | 0.99.90 |
| [0.99.92](0.99.92.md) | Stream write overhead | 0.99.91 |
| [0.99.93](0.99.93.md) | JSON encoding passes | 0.99.92 |
| [0.99.94](0.99.94.md) | Small allocation costs | 0.99.93 |
| [0.99.95](0.99.95.md) | Append and retain call overhead | 0.99.94 |
| [0.99.96](0.99.96.md) | JSON record decoding | 0.99.95 |
| [0.99.97](0.99.97.md) | Text case conversion | 0.99.96 |
| [0.99.98](0.99.98.md) | Constant string splitting | 0.99.97 |
| [0.99.99](0.99.99.md) | Streaming character iteration | 0.99.98 |
| [0.99.100](0.99.100.md) | Character slices | 0.99.99 |
| [0.99.101](0.99.101.md) | Reusable SQLite statements | 0.99.100 |
| [0.99.102](0.99.102.md) | File read memory usage | 0.99.101 |
| [0.99.103](0.99.103.md) | Listener burst capacity | 0.99.102 |
| [0.99.104](0.99.104.md) | Stack checks in nonrecursive helpers | 0.99.103 |
| [0.99.105](0.99.105.md) | HTTPS connection reuse | 0.99.104 |
| [0.99.106](0.99.106.md) | Shared field reads | 0.99.105 |
| [0.99.107](0.99.107.md) | Iteration over list literals | 0.99.106 |
| [0.99.108](0.99.108.md) | Zero-budget TCP reads | 0.99.107 |
| [0.99.109](0.99.109.md) | Stream handle lookup | 0.99.108 |
| [0.99.110](0.99.110.md) | Entropy call overhead | 0.99.109 |
| [0.99.111](0.99.111.md) | Bounded append loops | 0.99.110 |
| [0.99.112](0.99.112.md) | Bulk byte construction | 0.99.111 |
| [0.99.113](0.99.113.md) | Strict SQLite pools | 0.99.112 |
| [0.99.114](0.99.114.md) | Independent diagnostics | 0.99.113 |
| [0.99.115](0.99.115.md) | Diagnostic priority | 0.99.114 |
| [0.99.116](0.99.116.md) | Formatter stability at scale | 0.99.115 |
| [0.99.117](0.99.117.md) | Incremental import invalidation | 0.99.116 |
| [0.99.118](0.99.118.md) | Checked IR constant folding | 0.99.117 |
| [0.99.119](0.99.119.md) | Redundant bounds checks | 0.99.118 |
| [0.99.120](0.99.120.md) | ARC lifetime verification | 0.99.119 |
| [0.99.121](0.99.121.md) | Raster decode memory | 0.99.120 |
| [0.99.122](0.99.122.md) | Conformance coverage expansion | 0.99.121 |
| [0.99.123](0.99.123.md) | Prefixed map keys | 0.99.122 |
| [0.99.124](0.99.124.md) | Shortest decimal conversion | 0.99.123 |
| [0.99.125](0.99.125.md) | ASCII casing allocations | 0.99.124 |
| [0.99.126](0.99.126.md) | Unicode table footprint | 0.99.125 |
| [0.99.127](0.99.127.md) | SQLite lease queue scaling | 0.99.126 |
| [0.99.128](0.99.128.md) | Deadline failure diagnostics | 0.99.127 |
| [0.99.129](0.99.129.md) | Literal iteration verification | 0.99.128 |
| [1.0.0](1.0.0.md) | Stable language decision | 0.99.129 |

Follow the [C-led roadmap](../docs/roadmap.md) throughout the queue. Keep the mixed compiler and C bootstrap in production and the independent compiler opt-in. Shipping 1.0.0 requires a separate maintainer decision.

## Promotion

Use one branch named milestone/X.Y.Z. Preserve both earlier self-hosting branches as historical evidence. Test-only red commits and implementation commits travel together in one push. The CI release gate reads history, so preserve commits. A successful branch build allows a fast-forward of the same revision to main. The local coordinator verifies GitHub commit statuses and the exact main SHA before publishing. An existing release is never replaced. If publication fails, inspect the failure and retry the local checks on the same commit. Never queue another version while release or documentation checks are outstanding.

Local work depends on the Mac being awake and Codex available. GitHub hosts public PR checks and Pages. A fresh agent resumes from Git files and test evidence if a run is interrupted. End the queue after the last approved brief. Do not add speculative work.
