# Frank's Library

Notes specific to my music library, not the application in general.

## Summary of Work for My Personal Library

My current library has several metadata issues to resolve:

## Incorrect Tag Values

### Tag values of ['']

* arranger
* asin
* barcode
* lyricist
* genre


__*__ - while none of these are useful, this could be a useful field?

FYI: All the 27s are a few Frank Zappa albums. Go figure!

### Tags to move & delete

| From & delete | To           |
| ------------- | --           |
| album artist  | albumartist  |
| album_artists | albumartists |

## Files Missing Essential Tags

| Tag                       | Count | Comments                                   |
| ---                       | ----- | --------                                   |
| artistsort                | 834   | More to populate?                          |
| compilation               | 55    | Not complete                               |
| composersort              | 463   | Each `composer` should have `composersort` |
| discnumber                | 1231  | Some to add                                |
| musicbrainz_albumartistid | 802   | populate more?                             |
| musicbrainz_albumid       | 746   | populate more?                             |
| musicbrainz_artistid      | 791   | populate more?                             |
| musicbrainz_composerid    | 463   | populate more?                             |
| musicbrainz_trackid       | 768   | populate more?                             |
| musicbrainz_workid        | 512   | populate more?                             |
| title                     | 8751  | Missing 2                                  |
| tracknumber               | 8750  | Missing 3                                  |

## Names in non-Latin languages

| Tag             | Count | Comments                                         |
| ---             | ----- | --------                                         |
| artists         | 766   | A few to English                                 |
| composer        | 484   | some non-English                                 |
| conductor       | 199   | 1 non-English                                    |

## Non-ASCII characters

All files with `tool name = "Media Center"` and `tool version <= 15` have virtually
every field ending with `\x00`. Fix all of these - 952 files total

## Tags Requiring Research

| Tag             | Count | Comments                                         |
| ---             | ----- | --------                                         |
| album           | 8751  | 3 missing, some illegal chars                    |
| albumartist     | 2309  | Some updates needed                              |
| albumartistsort | 834   | Decide on pop order, populate++                  |
| artist          | 8751  | Updates/adds                                     |
| date            | 8718  | vs `originaldate`, `releasedate`?                |
| disctotal       | 789   | Is this for box set? Same as `totaldiscs`        |
| label           | 795   | Capitalize HM, add more if useful                |
| language        | 329   | zxx vs eng?                                      |
| media           | 771   | Check non-CD media - likely bad musicbrainz IDs  |
| originaldate    | 789   | Move to `originalyear` if only year?             |
| rating          | 175   | If this were populated, is it useful?            |
| script          | 737   | What is this?                                    |
| totaldiscs      | 789   | Is this for box set? Same as `disctotal`         |
| totaltracks     | 789   | same as `tracktotal` - keep both?                |
| tracktotal      | 789   | same as `totaltracks` - keep both?               |
| year            | 42    | Different than `originalyear` or  `releasedate`? |

## References

[List of ID3v1 genres](https://en.wikipedia.org/wiki/List_of_ID3v1_genres)

## Cover Art

TODO

## Tags in my library

| Tag | Delete? | Get? | Notes |
| --- | ------- | ----- | ---- |
| acoustid_fingerprint |  | Y | 27 |
| acoustid_id |  | ? | 227 |
| album |  | Y |  |
| album artist | to `albumartist` |  |  |
| album_artist | to `albumartist` |  | 27 |
| album_artists | to `albumartists` |  |  |
| albumartist |  | Y* | Possible copy from artist |
| albumartist_credit | to `??` |  | 27 |
| albumartists |  | Y | 789 |
| albumartists_credit | Y |  | 27 |
| albumartists_sort | to `albumartistsort` |  | 27 |
| albumartistsort |  | Y |  |
| arranger |  | Y |  |
| artist |  | Y |  |
| artist_credit | Y |  |  |
| artists |  | Y |  |
| artists_credit | Y |  |  |
| artists_sort | to `artistsort` |  | 27 |
| artistsort |  | Y | Populate all to get `last, first` |
| asin | Y |  |  |
| barcode |  | N |  |
| bpm |  | N |  |
| buycdurl | Y |  | 44 |
| catalognumber |  | Y | 703 |
| comment | Y |  | 6776 |
| compilation |  | Y |  |
| composer |  | Y |  |
| composersort |  | Y | Build from Composer if needed |
| conductor |  | Y |  |
| custom | Y |  |  |
| date |  | Y? | Different than other dates? |
| disc | to `discnumber` |  |  |
| disc # | to `discnumber` |  | 15 |
| discc | to `disctotal` |  | 27 |
| discnumber |  | Y |  |
| discsubtitle | Y? |  | Is this useful for sets? |
| disctotal |  | Y |  |
| dynamic range (dr) |  | N | 495 |
| dynamic range (r128) |  | N | 495 |
| encodedby | Y |  | 27 |
| encoder | Y |  | 62 |
| engineer |  | Y | 201 |
| ensemble |  | Y? | 76; How is this different than `artist`? |
| genre |  | Y |  |
| grouping | Y |  | 27 |
| isrc |  | Y | 399 |
| label |  | Y |  |
| language |  | Y |  |
| lyricist |  | Y |  |
| lyrics | Y |  | 27,  But this could be put to good use |
| media |  | Y | If not CD, then fetch is likely wrong |
| mixer |  | Y | 138 |
| musicbrainz_albumartistid |  | Y |  |
| musicbrainz_albumcomment | Y |  | 27 |
| musicbrainz_albumid |  | Y |  |
| musicbrainz_albumstatus | Y |  | 27 |
| musicbrainz_albumtype | Y |  | 27 |
| musicbrainz_artistid |  | Y |  |
| musicbrainz_composerid |  | Y |  |
| musicbrainz_releasegroupid |  | Y | 746 |
| musicbrainz_releasetrackid |  | Y | 768 |
| musicbrainz_trackid |  | Y |  |
| musicbrainz_workid |  | Y |  |
| organization |  | ? | 635; What is this? |
| originaldate |  | Y |  |
| originalyear |  | Y | 789 |
| peak level (r128) |  | N | 495 |
| peak level (sample) |  | N | 495 |
| performer |  | Y | 497 |
| producer |  | Y | 352 |
| publisher |  | Y | 42 |
| rating |  | N | Can MA make any use of this? |
| releasecountry |  | N | 748 |
| releasedate |  | Y | 13 |
| releasestatus |  | N | 789 |
| releasetype |  | N | 767 |
| remixer |  | N | 1 |
| replaygain_album_gain |  | N | 3 |
| replaygain_album_peak |  | N | 3 |
| replaygain_track_gain |  | N | 498 |
| replaygain_track_peak |  | N | 498 |
| script |  | ? | What is this? |
| title |  | Y |  |
| tool name |  | N |  |
| tool version |  | N |  |
| totaldiscs |  | Y |  |
| totaltracks |  | Y |  |
| track | Y |  | 27 |
| trackc | Y |  | 27 |
| tracknumber |  | Y |  |
| tracktotal |  | Y |  |
| volume level (r128) |  | N | 495 |
| volume level (replaygain) |  | N | 495 |
| work |  | N | 512 |
| writer |  | Y? | 31; How is this different than `composer`? |
| year |  | Y? | How is this different from `date` with a year? |

FYI: All the 27s are a few Frank Zappa albums. Go figure!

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
    'asin',
    'buycdurl',
    'comment',
    'custom',
    'disc',
    'disc #',
    'discc',
    #'discsubtitle',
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
