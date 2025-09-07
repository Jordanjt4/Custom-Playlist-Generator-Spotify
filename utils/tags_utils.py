from difflib import SequenceMatcher
import json

def is_similar(artist_name, tag):
    s1 = artist_name.lower().replace(" ", "")
    s2 = tag.lower().replace(" ", "")
    ratio = SequenceMatcher(None, s1, s2).ratio()

    return ratio >= 0.8

def is_artist(tag, sp):
    # print(tag)

    res = sp.search(q=tag, type='artist', limit=5, market="US")
    items = res.get("artists", {}).get("items", [])
    if (items):
        artist = items[0]
        artist_name = artist.get("name", "")
        popularity = artist.get("popularity", 0)
    else:
        artist_name = ""
        popularity = 0
    # print(f"followers is: {followers}")
    # print(f"popularity is: {popularity}")
    # print(f"Artist name is: {artist_name}")

    if (is_similar(artist_name, tag) and popularity >= 45):
        return artist_name
    else:
        return ""

def is_track(tag, sp):
    res = sp.search(q=tag, type='track', limit=5, market="US")
    items = res.get("tracks", {}).get("items", [])
    if (items):
        track = items[0]
        track_name = track.get("name", "")
        artist_name = track.get("artists", [{}])[0].get("name", "")
        duration = track.get("duration_ms", 0)
    # print(json.dumps(track, indent=2))
        popularity = track.get("popularity", 0)
    else:
        popularity = 0
    
    if is_similar(tag, track_name) and (popularity >= 60):
        return track_name, artist_name, duration
    else:
        return "", "", 0

def find_track(sp, track, artist):
    q = f'track:{track} artist:{artist}'
    res = sp.search(q=q, type='track', limit=10)
    items = res.get("tracks", {}).get("items", [])

    if items:
        uri = items[0]["uri"]
        return uri
    else: 
        return None

def categorize_tags(study_tags, sp):
    artists = []
    tracks = []
    moods = []
    for tag in study_tags:
        artist = is_artist(tag, sp)
        if artist:
            artists.append(artist)
        else:
            track, artist, duration = is_track(tag, sp)
            if track: 
                duration_mins = duration / 60000
                tracks.append({
                    "Track Name": track,
                    "Artist Name": artist,
                    "Duration": duration_mins
                })
            else:
                moods.append(tag)
    
    return artists, tracks, moods
### 

def split_buckets(study_artists, study_tracks, study_moods):
    total = 0
    if study_artists:
        total += 1
    if study_tracks:
        total += 1
    if study_moods:
        total += 1
    return total