---
title: Manifesto
---
# The Arnie manifesto

A programmer opens a file halfway through a project. A coding assistant sees one function and a few signatures. Both should be able to tell what the function reads, what it changes and how it can fail.

## Make the joke earn its place

`TAKE IT BACK` returns a value. A reader can learn that phrase once and recognise it everywhere. Adding two numbers takes a single `+`. When a phrase gets in the way of understanding an expression, keep the expression simple.

## Put the important decisions on the page

Values start immutable. Mutation needs `LIQUID METAL`. Functions start pure. External effects need `DO IT`. Errors are returned to the caller. A reader should see the decision to recover, return or discard a result.

## Give every rule a useful diagnostic

An error should point to the smallest relevant piece of source and say what would make it valid. When a result is unsafe to read, show the check that's missing. An automatic fix must never quietly discard a failure.

## Share one source of truth

The compiler, formatter, editor and coding agent should agree on names, types and grammar. A machine-readable error and its terminal rendering should describe the same problem. Examples should run in tests.

## Measure the cost

Track allocations and runtime alongside tokens, repair attempts and first-pass correctness. Pay for slow analysis when it prevents a mistake. Publish measurements before making performance claims.

## Keep the language small

Before adding a feature, write the smallest program that needs it. Try to express it with existing rules. If a library solves the problem cleanly, put it there. Keep one spelling and one formatter.
