# Glossary

**Gallery folder**: the folder being sorted. Only images directly inside it are shown; subfolders are never scanned.

**Image**: a file in the gallery folder whose extension is an image format (`media.IMAGE_EXTENSIONS`). Hidden files are ignored.

**Sort key**: one of the eight keys ← → ↑ ↓ A D S W, handed out in that order.

**Sort folder**: the destination bound to a sort key. A relative name is a subfolder of the gallery folder; an absolute path is used as is. It is created on the first move.

**Binding**: the pairing of a sort key with a sort folder. All bindings of a gallery folder are stored in its settings file.

**Settings file**: `.no-gpu-sort.json` in the gallery folder: the bindings plus the last image viewed. A folder without a valid one *needs setup*.

**Sort**: moving the current image into the sort folder of the pressed key.

**Pending delete**: the state after one Space press. A second Space confirms; any other key cancels and does nothing else.

**Delete folder**: `delete-me/` inside the gallery folder. A confirmed delete moves the image there; nothing is ever erased or sent to the system Trash (see ADR 0002).

**Undo**: puts the most recently moved image (sorted or deleted) back in the gallery folder. Undo history lasts for one session.

**Session**: `SortSession`, one run of the app on one gallery folder; it owns every file operation.
