# renamebatch-cli

Plan numbered file renames before applying them. Files are sorted by path, then assigned a prefix and a zero-padded counter. The default mode prints a preview and leaves the directory untouched.

## Quick start

Preview a rename:

```sh
python -m src.renamebatch photos/ --prefix trip- --start 1
```

Apply the same plan:

```sh
python -m src.renamebatch photos/ --prefix trip- --start 1 --apply
```

## Options

| Flag | Default | Purpose |
| --- | --- | --- |
| `--prefix` | `file-` | Prefix for each new filename. |
| `--start` | `1` | First number in the sequence. |
| `--width` | `3` | Zero-pad width, from 1 to 9. |
| `--ext` | all files | Only rename files with this suffix, such as `.jpg`. |
| `--recursive` | off | Include files in subdirectories. |
| `--apply` | off | Rename files; omit for a dry-run preview. |

## Sample output

```text
$ python -m src.renamebatch photos/ --prefix trip- --start 7 --width 2
IMG_2041.jpg -> trip-07.jpg
IMG_2042.jpg -> trip-08.jpg
notes.txt -> trip-09.txt
dry run: 3 file(s) would be renamed
```

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Preview printed or files renamed. |
| `1` | Plan is unsafe because a target exists or targets collide. |
| `2` | Arguments or directory are invalid. |

## Safety checks

The tool refuses to apply a plan when any target already exists or two sources would map to the same target. Preview output still shows the proposed names, so you can adjust the prefix, start, or width before running with `--apply`.

## Tests

```sh
python -m unittest discover -s tests -v
```
