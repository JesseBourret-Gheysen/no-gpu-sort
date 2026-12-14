# ADR 0002: Deletes go to ./delete-me/, not the system Trash

## Status
Accepted (2026-12-14)

## Context
Images are often sorted on large data drives. The freedesktop Trash for another drive either lives on that drive (`.Trash-1000`) or, when that is not possible, gets *copied* to the home drive, which may be much smaller. Hidden trash folders are also easy to forget.

## Decision
Space, Space moves the image into a `delete-me/` folder in the gallery folder: a same-drive rename, instant and visible. The user empties it whenever they choose. `delete-me` can never be a sort folder.

## Consequences
- Deleting never fills the home drive, and never erases anything.
- Undo works the same way for deletes as for sorts.
- Disk space is only freed when the user removes `delete-me/` themselves.
