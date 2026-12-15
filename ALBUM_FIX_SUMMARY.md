# Album Fix Summary - 2026-12-15

## Problem
`/play album` was not queuing local songs because:
1. **album_tracks.track_id** contained song titles (e.g., "God Fearing Man")
2. **tracks.id** contained file paths (e.g., "/home/luftiy/Musik/Imminence - ...mp3")
3. They didn't match, so the bot couldn't resolve local files to play

## What I Fixed
Updated 104 rows in `album_tracks` to use the correct file path as `track_id`, matching `tracks.id`.

## Current State
- ✅ DB linkage fixed: `album_tracks.track_id` now matches `tracks.id` for local files
- ✅ Bot watching `/home/luftiy/Musik` (119 songs)
- ✅ 18 albums in DB, 226 album_tracks rows
- ✅ Local library albums have correct track IDs (file paths)

## Remaining Issue
When user types `/play album imminence`, the bot finds:
- **Album "Imminence"** (MB album, 2 tracks: YouTube/MB IDs) ← **THIS IS FOUND FIRST**
- **Album "imminence — Local Library"** (36 tracks, local files) ← **LOWER SIMILARITY**

The fuzzy match prefers the MB album (similarity 1.000) over the local library album (similarity 0.435).

## Test Results
```
Query: imminence → Found: "Imminence" (2 tracks, MB IDs)
Query: SUMERIAN → Found: "sumerian — Local Library" (12 tracks, local files)
Query: bring me the horizon → Found: "bring me the horizon — Local Library" (25 tracks, local files)
```

## Next Steps
1. Test `/play album` in Discord to verify local files queue correctly
2. If user wants local library albums to take precedence, may need to adjust similarity thresholds or add a preference system
3. Verify Lavalink can play local file paths as track identifiers

## Files Changed
- Database: `album_tracks` table (104 rows updated)
- No code changes needed - the linkage fix is sufficient for local files to resolve
