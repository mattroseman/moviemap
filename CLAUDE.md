# CLAUDE.md

## Style

- Format strings with single-quoted f-strings, like `f'use this {format_name} to format strings'`. This includes logging calls.
- Follow these style guidelines even when breaking them would save a negligible amount of time or performance.
    - Security is the exception: when a different approach is safer, use it. For example, never build SQL with f-strings; pass values as query parameters (`?` or `:name` placeholders) so the database driver escapes them.
