# ClipStash

A lightweight clipboard history manager for Windows. Copy anything while you work -
text, links, screenshots, images, files - and ClipStash keeps it so you can grab it
again later.

## Features
- Automatically saves everything you copy: **text, links, images, copied file paths**
- Searchable history with filters: All / Text / Links / Images / Pinned
- **Pin** items so they never expire
- Double-click or press **Enter** to copy an item back to your clipboard
- Image preview, and images copy back as real pictures
- "Always on top" mode so it stays beside your work
- Remembers history between sessions (stored in `%APPDATA%\ClipStash`)
- No account, no internet, everything stays on your PC

## Run it
Requires Python 3.9+ on Windows.

```
pip install -r requirements.txt
python -m clipstash
```

## Make a .exe
Double-click `build_exe.bat`. The app appears in `dist\ClipStash.exe`.

## Shortcuts
| Key | Action |
| --- | --- |
| Enter / double-click | Copy selected item |
| Delete | Remove selected item |
| Ctrl+F | Focus the search box |

## Privacy
History is saved locally and unencrypted. Use **Clear unpinned**, or avoid copying
passwords while ClipStash is running.

## Tests
```
pip install pytest
pytest
```

## License
MIT
