---
title: Standard library expansion
section: ROADMAP
---
# Standard library expansion

What can you run today? Check the [release history](./history.html) and [language specification](./spec.html) for shipped calls. The table below lists release targets. Each version links to its test plan.

## What these releases unlock

* **Process a log larger than memory.** Read one line at a time, distinguish blank records from EOF and reject oversized input. Stream JSON values without loading the entire file.
* **Build a command-line tool.** Walk a directory in a repeatable order, look up configuration, manage temporary files and stop a child process on a deadline.
* **Test a web service offline.** Exercise methods, headers, uploads and response bodies with local fixtures. Keep outbound HTTPS explicit.
* **Handle binary data.** Read variable-length integers, work with compressed streams and compose images with memory limits.

## Release order

Two library releases follow each minor version from 0.76 through 0.95. The [full queue](https://github.com/kludw/arnie/blob/main/milestones/README.md) also includes tooling, optimisation and reliability work. The Go links describe reference behaviour. Arnie keeps its existing types, explicit effects and checked errors. No Go installation is required.

| Target | Feature | First use | Go reference |
|---|---|---|---|
| [0.76.1](https://github.com/kludw/arnie/blob/main/milestones/0.76.1.md) | String and byte prefix and suffix checks | Check both ends of a string or byte sequence without copying. | [strings](https://pkg.go.dev/strings) and [bytes](https://pkg.go.dev/bytes) |
| [0.76.2](https://github.com/kludw/arnie/blob/main/milestones/0.76.2.md) | Buffered line reads | Read one bounded byte line from an existing reader. | [bufio](https://pkg.go.dev/bufio) |
| [0.77.1](https://github.com/kludw/arnie/blob/main/milestones/0.77.1.md) | Exact reads and bounded stream copies | Read exactly N bytes or copy up to a caller limit between borrowed streams. | [io](https://pkg.go.dev/io) |
| [0.77.2](https://github.com/kludw/arnie/blob/main/milestones/0.77.2.md) | Lexical file paths | Clean macOS paths and compute base name, extension and relative path without filesystem access. | [path/filepath](https://pkg.go.dev/path/filepath) |
| [0.78.1](https://github.com/kludw/arnie/blob/main/milestones/0.78.1.md) | Deterministic directory walks | Walk a directory tree in byte order with depth and entry limits and explicit subtree skipping. | [io/fs](https://pkg.go.dev/io/fs) |
| [0.78.2](https://github.com/kludw/arnie/blob/main/milestones/0.78.2.md) | Environment lookup | Read one named variable as an effect and distinguish an absent key from an empty value. | [os](https://pkg.go.dev/os) |
| [0.79.1](https://github.com/kludw/arnie/blob/main/milestones/0.79.1.md) | Scoped temporary files and directories | Create private temporary files and directories exclusively under a chosen parent. | [os](https://pkg.go.dev/os) |
| [0.79.2](https://github.com/kludw/arnie/blob/main/milestones/0.79.2.md) | Child process deadlines | Extend explicit child execution with cancellation, bounded capture and a monotonic deadline. | [os/exec](https://pkg.go.dev/os/exec) |
| [0.80.1](https://github.com/kludw/arnie/blob/main/milestones/0.80.1.md) | Duration text | Parse signed compound durations and format a canonical spelling in exact integer milliseconds. | [time](https://pkg.go.dev/time) |
| [0.80.2](https://github.com/kludw/arnie/blob/main/milestones/0.80.2.md) | Cancellable timers | Wait for one monotonic timer within an existing task scope. | [time](https://pkg.go.dev/time) |
| [0.81.1](https://github.com/kludw/arnie/blob/main/milestones/0.81.1.md) | Signed variable-length integers | Encode signed int values using ZigZag varints. | [encoding/binary](https://pkg.go.dev/encoding/binary) |
| [0.81.2](https://github.com/kludw/arnie/blob/main/milestones/0.81.2.md) | Streaming JSON values | Decode successive JSON values from a bounded reader with explicit EOF, depth and value size limits. | [encoding/json](https://pkg.go.dev/encoding/json) |
| [0.82.1](https://github.com/kludw/arnie/blob/main/milestones/0.82.1.md) | IP addresses and networks | Parse and format IPv4 and IPv6 addresses and test membership in CIDR prefixes without DNS. | [net/netip](https://pkg.go.dev/net/netip) |
| [0.82.2](https://github.com/kludw/arnie/blob/main/milestones/0.82.2.md) | Ordered form query fields | Decode and encode ordered form fields including repeated keys. | [net/url](https://pkg.go.dev/net/url) |
| [0.83.1](https://github.com/kludw/arnie/blob/main/milestones/0.83.1.md) | HTTP requests and responses | Extend loopback serving with methods, bounded bodies, request headers and explicit response status and headers. | [net/http](https://pkg.go.dev/net/http) |
| [0.83.2](https://github.com/kludw/arnie/blob/main/milestones/0.83.2.md) | Outbound HTTPS requests | Add explicit outbound HTTPS methods, headers and bodies with platform certificate and hostname verification, deadline and response bounds. | [net/http](https://pkg.go.dev/net/http) |
| [0.84.1](https://github.com/kludw/arnie/blob/main/milestones/0.84.1.md) | Streaming multipart forms | Read multipart fields and binary uploads incrementally with explicit part, header and total limits. | [mime/multipart](https://pkg.go.dev/mime/multipart) |
| [0.84.2](https://github.com/kludw/arnie/blob/main/milestones/0.84.2.md) | HTTP handler tests | Run the existing handler contract against in-memory requests and record status, ordered headers and body without opening a socket. | [net/http/httptest](https://pkg.go.dev/net/http/httptest) |
| [0.85.1](https://github.com/kludw/arnie/blob/main/milestones/0.85.1.md) | Streaming XML tokens | Read bounded UTF-8 XML start, end and text tokens with qualified names. | [encoding/xml](https://pkg.go.dev/encoding/xml) |
| [0.85.2](https://github.com/kludw/arnie/blob/main/milestones/0.85.2.md) | Reproducible embedded assets | Include explicitly listed project files as immutable bytes in a native executable. | [embed](https://pkg.go.dev/embed) |
| [0.86.1](https://github.com/kludw/arnie/blob/main/milestones/0.86.1.md) | Checked integer text conversions | Parse and format signed integers in explicit bases 2 through 36 with a documented ASCII digit policy. | [strconv](https://pkg.go.dev/strconv) |
| [0.86.2](https://github.com/kludw/arnie/blob/main/milestones/0.86.2.md) | Unicode whitespace and fields | Split text on runs of Unicode whitespace using the existing Unicode version. | [strings](https://pkg.go.dev/strings) |
| [0.87.1](https://github.com/kludw/arnie/blob/main/milestones/0.87.1.md) | Single-pass string cuts | Split at the first or last occurrence of a literal delimiter and report absence explicitly. | [strings](https://pkg.go.dev/strings) |
| [0.87.2](https://github.com/kludw/arnie/blob/main/milestones/0.87.2.md) | Byte search and splitting | Search arbitrary bytes for the first or last subsequence and split without text decoding. | [bytes](https://pkg.go.dev/bytes) |
| [0.88.1](https://github.com/kludw/arnie/blob/main/milestones/0.88.1.md) | Incremental UTF-8 decoding | Decode one scalar on chunk boundaries with explicit consumed length and distinct incomplete and malformed outcomes. | [unicode/utf8](https://pkg.go.dev/unicode/utf8) |
| [0.88.2](https://github.com/kludw/arnie/blob/main/milestones/0.88.2.md) | Repeated regular expression matches | Return successive nonoverlapping matches with capture ranges and an explicit result limit. | [regexp](https://pkg.go.dev/regexp) |
| [0.89.1](https://github.com/kludw/arnie/blob/main/milestones/0.89.1.md) | Quoted string conversions | Quote and unquote a single Arnie string literal using the same escapes as the compiler. | [strconv](https://pkg.go.dev/strconv) |
| [0.89.2](https://github.com/kludw/arnie/blob/main/milestones/0.89.2.md) | Aligned text tables | Render rows of plain text as aligned columns with a specified width rule, padding and output bound. | [text/tabwriter](https://pkg.go.dev/text/tabwriter) |
| [0.90.1](https://github.com/kludw/arnie/blob/main/milestones/0.90.1.md) | Integer bit operations | Provide population count, leading and trailing zero counts and rotation over the existing int bit pattern without new numeric types. | [math/bits](https://pkg.go.dev/math/bits) |
| [0.90.2](https://github.com/kludw/arnie/blob/main/milestones/0.90.2.md) | Stable priority queues | Offer a bounded min-priority queue of integer IDs with integer priorities and stable insertion order for ties. | [container/heap](https://pkg.go.dev/container/heap) |
| [0.91.1](https://github.com/kludw/arnie/blob/main/milestones/0.91.1.md) | Filesystem glob patterns | Match a single path and enumerate matching directory entries in deterministic order with explicit traversal limits. | [path/filepath](https://pkg.go.dev/path/filepath) |
| [0.91.2](https://github.com/kludw/arnie/blob/main/milestones/0.91.2.md) | In-memory filesystem fixtures | Provide test-only file trees and deterministic read failures for library tests using the existing stream contracts. | [testing/fstest](https://pkg.go.dev/testing/fstest) |
| [0.92.1](https://github.com/kludw/arnie/blob/main/milestones/0.92.1.md) | Zlib streams | Add zlib-wrapped compression and decompression to existing raw DEFLATE and gzip stream support with explicit expansion limits. | [compress/zlib](https://pkg.go.dev/compress/zlib) |
| [0.92.2](https://github.com/kludw/arnie/blob/main/milestones/0.92.2.md) | MIME media types | Parse and format media types with quoted parameters, canonical names and deterministic parameter order. | [mime](https://pkg.go.dev/mime) |
| [0.93.1](https://github.com/kludw/arnie/blob/main/milestones/0.93.1.md) | Quoted-printable streams | Encode and decode arbitrary MIME body bytes incrementally with a clear line-ending policy. | [mime/quotedprintable](https://pkg.go.dev/mime/quotedprintable) |
| [0.93.2](https://github.com/kludw/arnie/blob/main/milestones/0.93.2.md) | Mailbox address lists | Parse a documented subset of mailbox lists and render display names safely. | [net/mail](https://pkg.go.dev/net/mail) |
| [0.94.1](https://github.com/kludw/arnie/blob/main/milestones/0.94.1.md) | HTTP cookie parsing | Parse request Cookie and response Set-Cookie fields separately, preserving duplicate names and explicit attributes. | [net/http](https://pkg.go.dev/net/http) |
| [0.94.2](https://github.com/kludw/arnie/blob/main/milestones/0.94.2.md) | Raster image values | Represent bounded rectangular RGBA pixels with immutable bytes and checked dimensions, cropping and row access. | [image](https://pkg.go.dev/image) |
| [0.95.1](https://github.com/kludw/arnie/blob/main/milestones/0.95.1.md) | PNG image I/O | Decode and encode a documented PNG subset through bounded streams using the raster contract. | [image/png](https://pkg.go.dev/image/png) |
| [0.95.2](https://github.com/kludw/arnie/blob/main/milestones/0.95.2.md) | Image composition | Composite source-over RGBA rectangles with clipping and explicit integer rounding. | [image/draw](https://pkg.go.dev/image/draw) |
