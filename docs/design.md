# Design

## Manual Updates

### Write to Excel

#### Processing (Write to Excel)

All cells below the header are formatted as Text, so that values such as `01` or dates are kept as
typed.

#### UI (Write to Excel)

***TODO***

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

***TODO***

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

### UI (Automated Updates)

***TODO***