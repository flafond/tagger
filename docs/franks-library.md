# Frank's Library

Notes specific to my music library, not the application in general.

## Tags in my library

| Tag | Delete? | Notes |
| --- | ------- | ----- |
| acoustid_fingerprint |  |  |
| acoustid_id |  |  |
| album |  |  |
| album artist | Y |  |
| album_artist | Y |  |
| album_artists | Y |  |
| albumartist |  |  |
| albumartist_credit | Y |  |
| albumartists |  |  |
| albumartists_credit | Y |  |
| albumartists_sort | Y |  |
| albumartistsort |  |  |
| arranger |  |  |
| artist |  |  |
| artist_credit | Y |  |
| artists |  |  |
| artists_credit | Y |  |
| artists_sort | Y |  |
| artistsort |  |  |
| asin |  |  |
| barcode |  |  |
| bpm |  |  |
| buycdurl | Y |  |
| catalognumber |  |  |
| comment | Y |  |
| compilation |  |  |
| composer |  |  |
| composersort |  |  |
| conductor |  |  |
| custom | Y |  |
| date |  |  |
| disc | Y |  |
| disc # |  |  |
| discc | Y |  |
| discnumber |  |  |
| discsubtitle | Y |  |
| disctotal |  |  |
| dynamic range (dr) |  |  |
| dynamic range (r128) |  |  |
| encodedby | Y |  |
| encoder | Y |  |
| engineer |  |  |
| ensemble |  |  |
| genre |  |  |
| grouping | Y |  |
| isrc |  |  |
| label |  |  |
| language |  |  |
| lyricist |  |  |
| lyrics | Y | But this could be put to good use |
| media |  |  |
| mixer |  |  |
| musicbrainz_albumartistid |  |  |
| musicbrainz_albumcomment | Y |  |
| musicbrainz_albumid |  |  |
| musicbrainz_albumstatus | Y |  |
| musicbrainz_albumtype | Y |  |
| musicbrainz_artistid |  |  |
| musicbrainz_composerid |  |  |
| musicbrainz_releasegroupid |  |  |
| musicbrainz_releasetrackid |  |  |
| musicbrainz_trackid |  |  |
| musicbrainz_workid |  |  |
| organization |  |  |
| originaldate |  |  |
| originalyear |  |  |
| peak level (r128) |  |  |
| peak level (sample) |  |  |
| performer |  |  |
| producer |  |  |
| publisher |  |  |
| rating |  |  |
| releasecountry |  |  |
| releasedate |  |  |
| releasestatus |  |  |
| releasetype |  |  |
| remixer |  |  |
| replaygain_album_gain |  |  |
| replaygain_album_peak |  |  |
| replaygain_track_gain |  |  |
| replaygain_track_peak |  |  |
| script |  |  |
| title |  |  |
| tool name |  |  |
| tool version |  |  |
| totaldiscs |  |  |
| totaltracks |  |  |
| track | Y |  |
| trackc | Y |  |
| tracknumber |  |  |
| tracktotal |  |  |
| volume level (r128) |  |  |
| volume level (replaygain) |  |  |
| work |  |  |
| writer |  |  |
| year |  |  |

## Tags to remove

```python
REMOVE_TAGS = [
    'album_artist',
    'album_artists',
    'albumartist_credit',
    'albumartists_credit',
    'albumartists_sort',
    'artist_credit',
    'artists_credit',
    'artists_sort',
    'buycdurl',
    'comment',
    'custom',
    'disc',
    'discc',
    'discsubtitle',
    'encodedby',
    'encoder',
    'grouping',
    'lyrics',
    'musicbrainz_albumcomment',
    'musicbrainz_albumstatus',
    'musicbrainz_albumtype',
    'track',
    'trackc',
]
```

## Functionality

**These are just ideas I'm thinking about, nothing baked yet**

* `rm TAG[,...] [FILES] [--condition EXPR] [--quiet]`: remove tag(s) entirely for the specified file(s),
  optionally conditionally
* `echo TAG[,...] [FILES] [--condition EXPR] [--quiet]`: display tag(s) for the specified file(s),
  optionally conditionally
* `set TAG=VALUE[,...] [FILES] [--condition EXPR] [--quiet]`: set `TAG` to `VALUE` for the file(s),
  optionally conditionally
* `report FILE.xlsx [TAGS] [FILES]`: export Excel report for the tags/files

Fields:

* `TAG` - glob matching tags (e.g. 'artist', 'musicbrainz_*'), '*' for all tags
* `FILES` - glob matching files to operate on.
  * `*` - match all music files (*.flac, *.wav, *.mp3)
  * `**/*.flac` - match all .flac files
  * `Santana/**` - match all "Santana" music files

Options:

* `--quiet` (`-q`) - quiet mode - modify without preview. **USE WITH CAUTION**.
* `--condition` (`-c`) - Execute command conditionally.

### Conditional expressions

**TODO** - explain "language" for conditional expressions
