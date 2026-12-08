"""Thin async client for the MusicBrainz web service.

Used to resolve a free-text query to a canonical (artist, album) identity and,
when the server serves it, the album's ordered track list. MusicBrainz is the
authoritative source for "who made this and which album it belongs to" — that
metadata feeds the artists/albums/album_tracks tables.

This deployment's MusicBrainz mirror returns release metadata but does NOT
include the `media`/`tracks` arrays (and rejects `inc=recording`), so a resolved
album may come back with an empty track list. The playback layer (cogs/music/play.py)
handles that by falling back to a Lavalink/YouTube search of the album.

MusicBrainz asks for a descriptive User-Agent and caps anonymous clients at ~1
request/second. All requests are serialised through one lock with 1.1s spacing
and retried with backoff on transient 'busy' responses.
"""

from __future__ import annotations

import asyncio
import json
import time
import urllib.parse

import aiohttp

# MusicBrainz wants a descriptive UA identifying the app and a contact.
_USER_AGENT = "python-discord-bot/1.0 ( personal music bot; contact: luftiy )"
_BASE = "https://musicbrainz.org/ws/2"
_MIN_SPACING_S = 1.1
_MAX_ATTEMPTS = 3
_BUSY_HINT = "busy"


class MusicBrainz:
    def __init__(self, session: aiohttp.ClientSession, logger) -> None:
        self._session = session
        self._logger = logger
        self._lock = asyncio.Lock()
        self._last_request: float = 0.0

    async def _get(self, path: str, params: dict) -> dict:
        """GET a MusicBrainz endpoint, throttled and retried on transient errors.

        ``path`` may be e.g. ``"release"`` or ``"release/{mbid}"``.  Any remaining
        ``params`` are appended as query-string parameters.
        """
        url = f"{_BASE}/{path.lstrip('/')}"
        if params:
            url = f"{url}?{urllib.parse.urlencode(params)}"

        last_error: Exception | None = None
        for attempt in range(_MAX_ATTEMPTS):
            async with self._lock:
                now = time.monotonic()
                wait = self._last_request + _MIN_SPACING_S - now
                if wait > 0:
                    await asyncio.sleep(wait)

                try:
                    async with self._session.get(
                        url,
                        headers={"User-Agent": _USER_AGENT},
                        timeout=aiohttp.ClientTimeout(total=15),
                    ) as resp:
                        body = await resp.text()
                        is_busy = _BUSY_HINT in body.lower()
                        if resp.status in (429, 503) or (resp.status == 400 and is_busy):
                            last_error = RuntimeError(f"MusicBrainz busy / rate limited (HTTP {resp.status})")
                            self._last_request = time.monotonic()
                            await asyncio.sleep(2.5 * (attempt + 1))
                            continue
                        if not (200 <= resp.status < 300):
                            last_error = RuntimeError(f"MusicBrainz HTTP {resp.status}: {body[:160]}")
                            self._last_request = time.monotonic()
                            if is_busy:
                                await asyncio.sleep(2.5 * (attempt + 1))
                                continue
                            break
                        try:
                            data = json.loads(body)
                        except Exception:
                            return {}
                        self._last_request = time.monotonic()
                        if isinstance(data, dict) and data.get("error"):
                            msg = str(data["error"])
                            if _BUSY_HINT in msg.lower():
                                await asyncio.sleep(2.5 * (attempt + 1))
                                last_error = RuntimeError(msg)
                                continue
                            self._logger.debug(f"MusicBrainz error: {msg}")
                            return {}
                        return data if isinstance(data, dict) else {}
                except asyncio.CancelledError:
                    raise
                except Exception as e:
                    last_error = e
                    self._last_request = time.monotonic()
                    await asyncio.sleep(2.0 * (attempt + 1))

        self._logger.debug(f"MusicBrainz request gave up after retries: {last_error}")
        return {}

    # -- public API ----------------------------------------------------------

    async def resolve_album(self, query: str, artist_hint: str | None = None) -> dict | None:
        """Resolve a free-text query to a canonical album identity.

        Returns a dict:
            {
              "artist":  "Queen",
              "album":   "A Day at the Races",
              "release_id": "f666...",
              "year":    "1976",          # may be None
              "tracks":  ["T1", "T2"],   # album order; MAY BE EMPTY on this mirror
              "source":  "release" | "release-group",
            }
        or None if nothing plausible was found.
        """
        if not query or not query.strip():
            return None
        query = query.strip()

        # Parse "Artist - Album" hint from the query string itself.
        parsed_hint = artist_hint
        parsed_album = query
        if ' - ' in query:
            parts = [p.strip() for p in query.split(' - ', 1)]
            if len(parts) == 2:
                parsed_hint = parts[0]
                parsed_album = parts[1]

        # Build the MB search query. MB's Lucene is order-sensitive: put the more
        # specific clause first. When we have an artist hint, use
        # "artist:X AND release:Y"; otherwise search the album title alone.
        if parsed_hint:
            rel_query = f"artist:{parsed_hint} AND release:{parsed_album}"
        else:
            # No hint — search album title; results will be broad but we rank them.
            rel_query = f"release:{parsed_album}"

        # 1) Release search.
        releases = await self._get("release", {"fmt": "json", "limit": "6", "query": rel_query})
        best = None
        best_score = -1
        for rel in releases.get("releases", []):
            if self._release_matches(rel, parsed_album, parsed_hint):
                score = self._score_release(rel, parsed_album, parsed_hint)
                if score > best_score:
                    best_score = score
                    best = rel
        if best is not None:
            shaped = await self._shape_release(best, parsed_album, parsed_hint)
            if shaped:
                return shaped

        # 2) Release-group search (canonical "album" entity) as a fallback.
        rg_params: dict = {"fmt": "json", "limit": "6"}
        rg_params["query"] = rel_query
        groups = await self._get("release-group", rg_params)
        for rg in groups.get("release-groups", []):
            title = (rg.get("title") or "").strip()
            if not title:
                continue
            artist = " ".join(a.get("name", "") for a in rg.get("artist-credit", [])).strip()
            if artist_hint and artist_hint.lower() not in artist.lower():
                continue
            return {
                "artist": artist or (artist_hint or "").strip(),
                "album": title,
                "release_id": rg.get("id"),
                "year": (rg.get("first-release", {}) or {}).get("date", "")[:4] or None,
                "tracks": [],
                "source": "release-group",
            }

        return None

    @staticmethod
    def _score_release(rel: dict, query: str, artist_hint: str | None) -> int:
        """Score a release hit against the user query. Higher = better match."""
        title = (rel.get("title") or "").strip().lower()
        q = query.lower()
        score = 0
        if q in title:
            score += 3
        if title in q:
            score += 2
        credit = " ".join(a.get("name", "") for a in rel.get("artist-credit", [])).lower()
        if artist_hint and artist_hint.lower() in credit:
            score += 2
        # Prefer official releases over bootlegs/promos.
        if (rel.get("status") or "").lower() == "official":
            score += 1
        return score

    @staticmethod
    def _release_matches(rel: dict, query: str, artist_hint: str | None) -> bool:
        title = (rel.get("title") or "").strip().lower()
        q = query.lower()
        if q not in title and title not in q:
            return False
        credit = " ".join(a.get("name", "") for a in rel.get("artist-credit", [])).lower()
        if artist_hint and artist_hint.lower() not in credit:
            return False
        return True

    async def _shape_release(self, rel: dict, query: str = "", artist_hint: str | None = None) -> dict | None:
        """Shape a release-search hit into our resolved-dict format.

        The search response already carries the artist-credit and date; we only
        re-fetch when ``inc=recordings`` is needed to get the track list, and then
        merge the artist back from the search hit (the by-id endpoint may omit it).
        """
        rid = rel.get("id")
        full = rel
        if rid:
            # MB expects /release/{id}?fmt=json&inc=recordings (id in path, not query)
            fetched = await self._get(f"release/{rid}", {"fmt": "json", "inc": "recordings"})
            if fetched:
                # Merge: prefer the search hit for artist-credit (it's richer there).
                if fetched.get("artist-credit") is None and rel.get("artist-credit") is not None:
                    fetched["artist-credit"] = rel["artist-credit"]
                full = fetched

        tracks: list[str] = []
        for medium in full.get("media", []):
            for track in medium.get("tracks", []):
                t = (track.get("title") or "").strip()
                if t:
                    tracks.append(t)

        artist = " ".join(a.get("name", "") for a in full.get("artist-credit", [])).strip()
        album = (full.get("title") or "").strip()
        if not album:
            return None

        return {
            "artist": artist,
            "album": album,
            "release_id": rid,
            "year": (full.get("date") or "")[:4] or None,
            "tracks": tracks,
            "source": "release",
        }
