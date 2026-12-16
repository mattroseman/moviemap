# CLAUDE.md

## Style

- Format strings with single-quoted f-strings, like `f'use this {format_name} to format strings'`. This includes logging calls.
- Name database tables in the singular, matching what one record represents. A table where each record is a movie is called `movie`, not `movies`.
- Keep comments very limited.
    - If a method is a couple of lines and self-evident, leave out the docstring, or use a one-line docstring, e.g. `"""generates a unique hash ID, off a given set of hashable values"""`.
    - Before adding a comment, consider whether someone could easily infer what the line does without it.
- Follow these style guidelines even when breaking them would save a negligible amount of time or performance.
    - Security is the exception: when a different approach is safer, use it. For example, never build SQL with f-strings; pass values as query parameters (`?` or `:name` placeholders) so the database driver escapes them.
