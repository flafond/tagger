# Design

## Manual Updates

### Write to Excel

#### Processing (Write to Excel)

All cells below the header are formatted as Text, so that values such as `01` or dates are kept as
typed.

#### UI (Write to Excel)

```text
  mexp [-p PATH] [--path PATH] [-f] [--force] EXCEL-FILE
```

* `EXCEL-FILE`: The spreadsheet to write. It has one sheet, `Tags`, with a row per FLAC file.
* `-p PATH`, `--path PATH`: The full path of the folder to export. Required if `MUSIC_LIBRARY`
  isn't set (see [Setup](#setup)).
* `-f`, `--force`: Overwrite `EXCEL-FILE` if it exists. Without `-f`, `mexp` asks whether to
  overwrite it, or fails with a message to use `--force` if it can't prompt (e.g. input is piped).
  Answering no leaves the file as it was.

The exit status is 0 if the file was written (or the user chose not to overwrite it), else 1.
Errors in the command line are reported before the library is read.

### Import from Excel

#### Processing (Import from Excel)

Once a file has been written to Excel, it may be manually edited and the results imported back
into the metadata of the music files. The following functionality is supported:

* **Create a new tag for a song**: Adding a value to a blank cell creates a new tag/value for the
  song.<sup>1</sup>
* **Create a new tag**: A new tag is created for songs when a new column is added and a song
  has a value in that column.<sup>2</sup>
* **Update a tag for a song**: Changing the value of cell will update the tag for the
  song.<sup>1</sup>
* "Update" means between the values in the spreadsheet and the current values in the music file
  tags.
* **Delete a tag for a song**: if the cell value is *"#delete"* (ignoring case), then the
  tag is deleted if it exists for the song. A blank cell leaves that song's tag unchanged rather
  than deleting it as a safety precaution.

1. All tag values are represented as lists. Lists are denoted by the `[` `]` braces. While the
   vast majority of tags have a single value, there are cases with multiple values. A good example
   is `genre` might have values *Jazz* and *Vocal*, which is written *['Jazz', 'Vocal']*.
   <br>**Note**: All values are strings even if they are all numeric digits. A value of *42* is
   converted to *['42']*. However it cannot know to convert *'Jazz', 'Vocal'* to
   *['Jazz', 'Vocal']*, so it's always best to use the correct format.
2. Tags are not removed if they don't appear in the spreadsheet.

Behavior:

* List order does matter - *['Jazz', 'Vocal']* will be changed to *['Vocal', 'Jazz']* if the order
  is changed in the spreadsheet cell.
* The importer expects a match between the songs in the spreadsheet and the music library.
  If there are `filename`s in the spreadsheet that don't exist in the music library, then the
  import is aborted. The spreadsheet need not contain all names in the library, but the ones it
  does contain must exist, be readable and appear only once. Names are relative to the library, with
  or without a leading `/`.
* Values are read from the `Tags` sheet, which must have a `filename` column. Tag names are
  case-insensitive, so *genre* and *Genre* are duplicates. Duplicate or invalid (non-ASCII or
  containing `=`) names, and columns with values but no name, abort the import.
* Renaming a column creates a new tag and leaves the old one. To move a tag, keep the old column and
  fill it with `#delete`.
* All values are treated either as strings or list of strings. So the value `01` is stored as `01`
  and not the integer `1`. Numeric cells are converted to text (`42` to *['42']*), and date cells to
  `YYYY-MM-DD`. Exported cells are formatted as Text so that the spreadsheet program doesn't convert
  what's typed (e.g. `01` to `1`, or `1989-11` to a full date). New columns and rows aren't, so
  either format them as Text or use *['01']* or *['1989-11']*. Formulas, booleans, times and
  spreadsheet errors (e.g. `#N/A`) are invalid.
* A cell that still matches the exported form of the tag's current value is unchanged, even if it
  would be invalid as a new value (e.g. *['']*).
* Quoted values use Python's escapes, as they do when exported, so a backslash is written `\\`.
  Non-quoted values are used as is.
* If Excel hides the leading `'` of a value that also ends with `'`, it is restored.
* Valid cell contents are:
  1. `<empty>` - tag is left unchanged for song
  2. `#delete` (ignoring case) - tag is removed from song
  3. `^([^\['\"].*)$` - non-quoted, not a list (e.g. `What's your name [edited]`)
     * Convert to `[$1]`
  4. `^('[^']+')$` - single-quoted string with no embedded `'`
      * Convert to `[$1]`
      * `''` not allowed
  5. `^(\"[^\"]+\")$` - double-quoted string with no embedded `"` - e.g. `"Keb' Mo'"`
      * Convert to `[$1]`
      * `""` not allowed
  6. `^(\[\s*('[^']+'|\"[^\"]+\")(\s*,\s*('[^']+'|\"[^\"]+\"))*\s*\])$` - a list of 1 or more #4
     or #5 separated by a `,` and optional whitespace
      * Convert to `$1`
* Specific invalid contents:
  * `^\[\]$` - use `#delete` if the intent is to remove the tag for the song.
  * `^\[[^'\"].*\]$` - any list values **must** be quoted.
* Leading and trailing whitespace *that isn't quoted* is trimmed. So `'  No trim here  '` keeps the
  whitespace before and after, `  Trim here  ` does not.
* Malformed values abort the entire update so as to avoid confusion. The return value of the
  function is a list of (file, tag, error message) tuples. Therefore an empty list means the update
  was successful; a non-empty list means it aborted. The whole spreadsheet is validated before any
  file is updated. If saving a file fails, the import stops, but earlier files remain updated.

#### UI (Import from Excel)

```text
  mimp [-p PATH] [--path PATH] [-f] [--force] EXCEL-FILE
```

* `EXCEL-FILE`: The spreadsheet to read, e.g. one written by `mexp` and then edited.
* `-p PATH`, `--path PATH`: The full path of the folder to update. Required if `MUSIC_LIBRARY`
  isn't set (see [Setup](#setup)). Filenames in the spreadsheet are relative to it.
* `-f`, `--force`: Update the music files without prompting. Without `-f`, `mimp` fails with a
  message to use `--force` if it can't prompt (e.g. input is piped).

The whole spreadsheet is validated first. If there are issues, they are listed and nothing is
changed. Otherwise every update is listed, as with `msed --dry-run`, and `mimp` asks whether to
continue (unless `--force` is given, or there is nothing to update):

```text
$ mimp edited.xlsx

Music library: /home/frank/Music

Songs in spreadsheet: 10,423
Songs to update: 1
Updates (3):

| ------------------------------------------- | ------- | ----------- | ----------------- |
| song                                        | tag     | old         | new               |
| ------------------------------------------- | ------- | ----------- | ----------------- |
| Uakti       /Mapa        /Alua        .flac | mood    |             | calm              |
| Uakti       /Mapa        /Alua        .flac | genre   | Alternative | ['Jazz', 'Vocal'] |
| Uakti       /Mapa        /Alua        .flac | comment | FLAC+MAREO  | #delete           |

Continue (y/N)?
```

* "Songs in spreadsheet" counts the rows that name a music file; songs whose values would not
  change aren't updated.
* An empty "old" value means the song doesn't have the tag yet; `#delete` means the tag is removed.
* Unlike `msed`, an import isn't recorded, so it can't be undone with `msed --undo`.

The exit status is 0 if the files were updated, there was nothing to update, or the user chose not
to continue, else 1. Errors in the command line are reported before the library is read.

## Automated Updates (Curated)

Much of my library is missing large amounts of metadata. Picard is useful for adding this, but it
has become slow (for me) editing, as I want fine-grained control over each field. The goal is to
make bulk changes easier / faster.

### Processing (Automated Updates)

***TODO***

(These are pasted notes from Google chat)

To combine text search, audio fingerprinting, cover art, and pagination safely within API rate
limits, install musicbrainzngs and pyacoustid alongside fpcalc (from Chromaprint) and an audio
decoder like ffmpeg.

```bash
uv add musicbrainzngs pyacoustid
```

1. Setup & Rate Limits

* **MusicBrainz Limit**: Strict 1 request per second per IP. musicbrainzngs automatically throttles
  requests to 1 req/sec as long as you set a descriptive User-Agent.
* **AcoustID Limit: 3 requests per second** per API key/IP. Add a small delay (time.sleep(0.35))
  when batch-processing files.

2. Combined Pipeline Example

```python
import time
import acoustid
import musicbrainzngs

# Required: MusicBrainz blocks generic User-Agents
musicbrainzngs.set_useragent("MyTaggerApp", "1.0", "contact@example.com")
ACOUSTID_API_KEY = "YOUR_ACOUSTID_API_KEY"


def identify_by_fingerprint(file_path):
    """Matches an audio file using Chromaprint + AcoustID."""
    try:
        # acoustid.match handles fingerprinting via fpcalc and API lookup
        matches = acoustid.match(ACOUSTID_API_KEY, file_path)
        for score, recording_id, title, artist in matches:
            if score > 0.85:
                # Fetch full recording details (including release IDs for cover art)
                return musicbrainzngs.get_recording_by_id(
                    recording_id, includes=["artists", "releases"]
                )
    except acoustid.AcoustidError as e:
        print(f"AcoustID error: {e}")
    finally:
        time.sleep(0.35)  # Respect AcoustID's 3 req/sec limit
    return None


def search_releases_paginated(artist, release, max_results=50):
    """Searches releases with offset-based pagination."""
    all_releases = []
    limit = 25  # MusicBrainz default is 25, max is 100
    offset = 0

    while len(all_releases) < max_results:
        # musicbrainzngs enforces the 1 req/sec rate limit automatically
        res = musicbrainzngs.search_releases(
            artist=artist, release=release, limit=limit, offset=offset
        )
        batch = res.get("release-list", [])
        if not batch:
            break

        all_releases.extend(batch)
        offset += limit

        if offset >= res.get("release-count", 0):
            break

    return all_releases[:max_results]


def fetch_front_cover(release_mbid, output_path="cover.jpg"):
    """Downloads the front cover image from the Cover Art Archive."""
    try:
        # Fetches binary image data directly (or use get_image_list for URLs)
        image_data = musicbrainzngs.get_image_front(release_mbid)
        with open(output_path, "wb") as f:
            f.write(image_data)
        return True
    except musicbrainzngs.ResponseError as e:
        # 404 is common if no cover art has been uploaded for that specific release
        print(f"No cover art found for {release_mbid}: {e}")
        return False


# --- Usage Flow ---
# 1. Try fingerprint match first, fall back to text search
recording = identify_by_fingerprint("track.mp3")
if recording:
    releases = recording["recording"].get("release-list", [])
else:
    releases = search_releases_paginated("Radiohead", "OK Computer", max_results=25)

# 2. Grab cover art from the first matched release
if releases:
    release_id = releases[0]["id"]
    fetch_front_cover(release_id, "folder.jpg")
```

### Practical Caveats

* **Cover Art 404s:** MusicBrainz separates different pressings/editions of an album into distinct
  Release MBIDs, and not every edition has cover art uploaded. If `get_image_front(release_id)`
  fails, try iterating through other releases in release-list or fall back to the Release Group
  cover via `musicbrainzngs.get_release_group_image_front(release_group_id)`.
* **Retry Logic:** Transient `503 Service Unavailable` errors happen during peak MusicBrainz
  traffic. Wrap `musicbrainzngs` calls in an exponential backoff retry loop (e.g., using the
  `tenacity` library).

## CLI Interface

The command line interface takes some of its design cues from the Linux tool `sed`, though
certainly not a copy. Since it modifies music files, let's call it `msed`. By default, `msed`
does the following:

* Reads metadata from each music file under the library root (can be overridden with `-p`)
* Determines what the script would do if applied to the tag(s)
* Displays a summary of what will happen if applied
* Executes the script if the user gives approval to continue (or with `-y`)
* Records the old and new values so that the run can be undone (see [Undo](#msed-undo))

### Setup

Since the music library will almost never move, it's strongly suggested an environment variable
`MUSIC_LIBRARY` is set to the root. Otherwise `--path` must be specified on each run or an error
is displayed and the app exits. The value of `--path` (or `MUSIC_LIBRARY`) is the first line of
output for each run.

### `msed` substitute syntax

```bash
  msed 's/PATTERN/REPLACEMENT/FLAGS' TARGET-TAG [SRC-TAG]
       [-p PATH] [--path PATH] [-o] [--overwrite] [-y] [--yes] [-n] [--dry-run]
  msed --history
  msed --undo [N] [-y] [--yes] [-n] [--dry-run]
```

* `s` - `s` is for "substitute".
* `PATTERN`: A Python regular expression used to match tag values
* `REPLACEMENT`: The string to replace `PATTERN` with. May contain `$0` to `$9`, where `$1` to `$9`
  are the match groups in the `PATTERN` and `$0` is the whole match. Only one digit is read, so
  `$10` is group 1 followed by `0`.
* `FLAGS`: Zero or more of:
  * `g`: replace all occurrences within a value (default: first occurrence only)
  * `G`: apply to all values in the tag's list (default: first matching value only)
  * `i`: ignore case when matching (default: case-sensitive)
  * `s`: The `.` character matches newline (default: it doesn't)
* `TARGET-TAG` - The tag to be updated. Use `'*'` (quoted, so the shell doesn't expand it) to apply
  the script to every text tag of each file. `'*'` cannot be used with `SRC-TAG`.
  * If a `SRC-TAG` is NOT supplied then:
    * If the `PATTERN` does NOT match a `TARGET-TAG` value then skip to the next file. A missing
      tag never matches, so no tag is ever created.
    * Else (the `PATTERN` does match):
      * Apply substitution directly to `TARGET-TAG`.
      * Substitution is always applied (`--overwrite` is redundant)
  * If a `SRC-TAG` is supplied then:
    * If the `PATTERN` does NOT match a `SRC-TAG` value, then skip to the next file
    * Else (the `PATTERN` does match):
      * If `TARGET-TAG` has no value<sup>1</sup> or `--overwrite` is specified, then the whole
        `SRC-TAG` list is copied to `TARGET-TAG`, with the substitution applied to its values
        (following the `G` flag). If no `TARGET-TAG` exists for the file, one is created.
      * If `TARGET-TAG` has a value and `--overwrite` has NOT been specified, then no substitution
        is made for that file/tag.
* `SRC-TAG`: See `TARGET-TAG`
* `-p PATH`, `--path PATH`: The full path of the folder to process. (default: `MUSIC_LIBRARY`)
* `-o`, `--overwrite`: When `SRC-TAG` is given, also replace `TARGET-TAG` in files where it already
  has a value
* `-y`, `--yes`: Apply edits without prompting to continue (**Use with great caution!**). The
  summary is still printed. Without `-y`, `msed` stops if it can't prompt (e.g. input is piped).
* `-n`, `--dry-run`: Print the summary, listing every update, and stop without changing any file.
  Pipe it to `less` or redirect it to a file to review a long list.
* `--history`: List the recorded runs, newest first
* `--undo [N]`: Undo the last `N` runs (default: 1). See [Undo](#msed-undo).

1. "No value" is one of:
   * a missing tag
   * the zero-length string `''`
   * the empty list `[]`
   * a list of one zero-length string `['']`

Tag names are case-insensitive, so *Genre* and *genre* are the same tag, and must be ASCII without
`=`, as for [Import from Excel](#processing-import-from-excel).

`msed` handles the list notation and quotes automatically. For example the pattern `^abc$` actually
matches `['abc']`. For lists with multiple elements, the script is applied to the first matching
value, or to all values with the `G` flag. Within a value, the `g` flag replaces all occurrences.
Examples:

Tag: `['abcc', 'cdc']`

| Script     | Result            | Explanation                                                      |
| ---------- | ----------------- | ---------------------------------------------------------------- |
| `s/c/x/`   | `['abxc', 'cdc']` | first occurrence in the first matching value only                |
| `s/c/x/g`  | `['abxx', 'cdc']` | with `g`, all occurrences in the first matching value            |
| `s/c/x/G`  | `['abxc', 'xdc']` | with `G`, the first occurrence in every value                    |
| `s/c/x/gG` | `['abxx', 'xdx']` | with `gG`, all occurrences in every value                        |
| `s/d/x/`   | `['abcc', 'cxc']` | no match in the first value; only the second is modified         |
| `s/^c/x/G` | `['abcc', 'xdc']` | `^` says the value must start with a `'c'`; only the second does |

A value the script reduces to `''` is removed from the list, and a tag left with no values is
deleted. For example, on `['abcc', 'cdc']` the script `s/^c.*//` gives `['abcc']`, and
`s/.*//G` deletes the tag. `msed` never stores an empty value.

Always put the script in single quotes `'`. Inside double quotes `"` the shell replaces `$1` with
its own value and treats `\` specially, so the script `msed` receives isn't the one typed.

Within the script, `\` is the escape character:

* `\/` is a `/` that doesn't end the `PATTERN` or `REPLACEMENT`, e.g. `s/AC\/DC/AC-DC/`
* In the `REPLACEMENT`, `\$` is a `$` that isn't a group (e.g. `\$10`) and `\\` is a single `\`.
  Any other `\` in the `REPLACEMENT` is an error.
* In the `PATTERN`, every other `\` is passed to Python's regular expressions as is (e.g. `\s`, and
  `\$` for a literal `$`)

As in Python, a `PATTERN` that can match nothing also matches at the end of a value, so
`s/.*/X/g` gives `XX`. Leave out `g`, or use `^.*$`.

### Supported formats and tag names

`msed` reads and writes `.flac`, `.mp3` and `.wav` files; other files are ignored.

* FLAC tags (Vorbis comments) use the tag name as is.
* MP3 and WAV tags (ID3) map well-known names to their standard frames in the same way as
  mutagen's `EasyID3` (e.g. `artist` is `TPE1`, `artistsort` is `TSOP`). Any other name is stored
  as a user-defined `TXXX` frame with that name as its description. With `'*'`, every `EasyID3`
  name and every `TXXX` frame is included.

### `msed` substitute examples

* Remove the terminating null bytes from all tags in all files created by very old versions of
  J River:

```bash
  msed 's/\x00$//' '*'
```

* For the `artistsort` tag, make sure the definite article "The" is last, not first, for all of
  John Adams' recordings/songs (`~` isn't expanded inside quotes, so it stays outside them):

```bash
  msed 's/^\s*The\s+(.+?)\s*$/$1, The/i' artistsort --path ~/'Music/John Adams'
```

* Remove the `description` tag, for all files (`G` empties every value of a multi-valued tag):

```bash
  msed 's/.*//G' description
```

* Remove every `comment` value starting with "X", deleting the tag if no other value is left:

```bash
  msed 's/^X.*//G' comment
```

* Set `artistsort` to "last, first" for all 2 word "first last" in `artist` (not perfect, but a
  good start)

```bash
  # ^\s*  - optional starting white space ignored
  # (\S+) - first word, stored as $1
  # \s+   - one or more white space characters
  # (\S+) - second word, stored as $2
  # \s*$  - optional ending white space ignored
  msed 's/^\s*(\S+)\s+(\S+)\s*$/$2, $1/' artistsort artist
```

### `msed` summary and prompting

The summary report displayed to allow the user to decide if their command will have the intended
consequences will look similar to:

```perl
$ msed 's/^\s*(\S+)[^,]\s+(\S+)\s*$/$2, $1/' artistsort artist

Music library: /home/frank/Music

Songs identified: 10,423  # under --path or MUSIC_LIBRARY
Songs with "artist" populated: 10,419
Songs with "artist" matching "^\s*(\S+)\s+(\S+)\s*$": 857
Songs with "artistsort" currently populated: 422
Songs with overlap: 122
Songs with "artistsort" populated final: 1,157  # 857 + 422 - 122
Songs matched but unchanged: 3
Songs to update: 732  # 857 - 122 - 3
Example updates (20):

| ------------------------------------------- | ----------- | ------------ |
| song                                        | artist      | artistsort   |
| ------------------------------------------- | ----------- | ------------ |
| John Adams  /Harmo...ehre/Short...Mach.flac | John Adams  | Adams, John  |
| Johnny Cash /At...Pris   /Folso...Blue.flac | Johnny Cash | Cash, Johnny |
# ...18 more; use -n to list every update...

Continue (y/N)?
```

* Before prompting, at most 20 updates are shown, so the question stays on screen. With
  `--dry-run`, every update is listed under "Updates (N):".
* Songs are shown with paths relative to the library, shortened to fit.
* Files whose values would not change are counted as "matched but unchanged" and are not saved.
* With `--overwrite`, the overlap songs are also updated, and the table adds an "old" column with
  the `TARGET-TAG` value being replaced.
* Without `SRC-TAG`, the counts are the songs with `TARGET-TAG` populated, matching, unchanged and
  to update.
* If any file can't be read, or a tag name is invalid, the problems are listed and nothing is
  changed. If saving a file fails, `msed` stops, but earlier files remain updated, as with
  [Import from Excel](#processing-import-from-excel). The changes that were saved are still
  recorded so they can be undone.

### `msed` undo

Each run that changes files records a *changeset*: the command, the time, and for each changed
file and tag the old value and the new value (absolute paths). Changesets are JSON files in
`$XDG_STATE_HOME/msed`, which is `~/.local/state/msed` when `XDG_STATE_HOME` isn't set.

* `msed --history` lists the changesets, newest first, with the number of files changed.
* `msed --undo 3` puts back the old values of the last 3 changesets, newest first, so changes
  can be rolled back a step at a time. It shows a summary and prompts like any other run.
* Before changing anything, undo checks that every file still has the values the changesets
  recorded. If a file has changed since (e.g. by another `msed` run that isn't being undone, or by
  another program), nothing is undone and the conflicts are listed.
* An undone changeset is moved to `undone/` in the same folder, so it isn't undone twice.

Only the tags that a run changed are recorded. To keep a full copy of every tag, write the library
to Excel (see [Write to Excel](#write-to-excel)); it can be imported back later.
