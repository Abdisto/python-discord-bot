# Fix Duplicate Local Music Tracks in Discord Bot

## Context

I'm developing a Python Discord music bot using Pycord, Pomice/Lavalink and PostgreSQL with `asyncpg`.

The bot has a local music library scanner that indexes audio files into a PostgreSQL table called `tracks`.

The database stores tracks approximately as follows:

| Column | Example |
|---|---|
| `id` | `/music/Artist/Album/music_name.mp3` |
| `title` | `music_name` |
| `weight` | `20` |

The library scanner is responsible for discovering local audio files and inserting them into the database.

The bot also has a playback cache in `cache.py`. This cache resolves user queries to existing track IDs using PostgreSQL fuzzy matching (`pg_trgm`).

When a user searches for a track using `/play`, the following happens:

1. The user enters a query, e.g. `music_name`.
2. `Cache.check_query()` searches the database for a matching track.
3. If a match exists, its `id` is returned.
4. Otherwise, the original query is returned and passed to Lavalink for external search.
5. The resolved track is played.
6. The playback implementation may call `Cache.data_parser()` to store the played track.

## Problem

When a local track has already been indexed by the library scanner, selecting it through `/play` can cause it to be inserted into the database again.

For example:

The library scanner has already registered:

```text
id:    /music/Artist/Album/music_name.mp3
title: music_name
```

The user searches for:

```text
music_name
```

The cache correctly resolves the query to the existing local file.

However, the playback/cache logic subsequently treats the resolved track as a newly discovered track and inserts it again, potentially using a different identifier such as:

```text
id: music_name.mp3
```

This creates duplicate database entries representing the same physical audio file.

## Desired Behaviour

Separate local library management from external playback caching.

### 1. Local library ownership

- The library scanner exclusively owns local file registration.
- Selecting an already-indexed local track must never create another database entry.
- Playing a local file must not cause `data_parser()` to register it again.
- The decision must be based on the actual local library identifier/path, not the track title.

### 2. External tracks

- Tracks discovered through external searches should still be eligible for insertion into the playback cache.
- Existing cache functionality and weight updates should continue working.
- Different recordings with identical titles must remain distinguishable.

### 3. MusicBrainz independence

MusicBrainz must NOT participate in deciding whether a track is a local library track.

It may continue enriching artist and album metadata for external tracks, but it must not determine:
- Whether a track belongs to the local library.
- Whether a track should be inserted into the cache.
- Whether two tracks represent the same physical file.

### 4. Path handling

Use reliable path-based identification.

The bot has a configured local music library path:

```python
self.bot.local_songs_path
```

Consider:
- Absolute versus relative paths.
- Path normalization.
- Symbolic links where appropriate.
- Ensuring that paths outside the configured library are not accidentally classified as local.
- Deleted files that still have database entries.

Do not rely exclusively on `os.path.isfile()`, since an indexed file might have been deleted after scanning.

## Implementation Requirements

1. Inspect the existing implementation before modifying anything.
2. Follow the existing architecture and coding conventions.
3. Inspect `cogs/music/play.py`, `cache.py`, `BotClass.py` and the library scanner.
4. Identify every location where `data_parser()` is called.
5. Trace how identifiers flow from `check_query()` through Lavalink resolution and into `data_parser()`.
6. Implement the fix at the appropriate layer, avoiding unnecessary changes to unrelated playback functionality.
7. Preserve existing database compatibility and avoid destructive migrations.
8. Do not introduce a unique constraint on track titles.
9. Do not use MusicBrainz metadata as a substitute for local file identification. (At least not yet since not reliable)
10. Avoid introducing duplicate database entries when the same local track is played repeatedly.

## Testing Requirements

Verify the following scenarios:

| Scenario | Expected result |
|---|---|
| Play an already-indexed local track | No additional database entry |
| Play the same local track repeatedly | No additional database entries |
| Play a local track with a different filename extension | Still recognized as local |
| Play an external YouTube track | Normal cache insertion |
| Play two external recordings with identical titles | Both remain distinguishable |
| Play a track outside the configured library | Not classified as a local library track |
| Play a deleted but previously indexed local track | No accidental re-registration |
| Play with MusicBrainz unavailable | Local track detection still works |

## Deliverables

- Implement the fix directly in the existing codebase.
- Explain the root cause.
- Explain which files were modified and why.
- Show the relevant before/after code.
- Confirm that all existing playback, library scanning and cache functionality remains intact.
- Add or update tests for the scenarios above.

**Important:** Do not simply add another title-based duplicate check. The solution must distinguish local library files from externally discovered tracks using their actual identifiers and the configured library path.

## TESTS (Only if feasable and not destructive since tokenless testing)
- Add Test to the codebase that will expose obious issues.
    - Checking if similarity exists with track_pgtrm.
    - Checking if database queries work.
    - Come up with further tests.
    - Add Pill in README.md to indicate the amount passing tests
        - For that add github actions if feasable
