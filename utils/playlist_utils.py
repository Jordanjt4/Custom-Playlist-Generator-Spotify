import random
import requests
import os
import json
from dotenv import load_dotenv
from collections import Counter

LASTFM_ROOT = 'http://ws.audioscrobbler.com/2.0/'
MAX_PER_ARTIST = 4

invalid_tracks = []
invalid_tags = []
cache_similar_tracks = {}
cache_similar_tags = {}
cache_top_tags = {}
cache_tracks_from_tag = {}
cache_artist_top_tracks = {}
cache_similar_artists = {}
cache_top_moods = {}
cache_artists_from_tag = {}


load_dotenv()
api_id = os.getenv("API_KEY")

class CustomPlaylist:
    def __init__(self, tracks=None, duration=0):
        self.tracks = tracks if tracks is not None else []
        self.duration = duration

def get_lastfm(method, **extra_params):
    params = {
        "api_key" : api_id,
        "method" : method,
        "format" : "json",
        **extra_params
    }

    res = requests.get(LASTFM_ROOT, params=params)
    return res.json()

def get_similar_artists(artist):
    if artist not in cache_similar_artists:
        get_artists = get_lastfm(
            "artist.getSimilar",
            artist=artist,
            limit=5
        )
        # print(json.dumps(get_similar_artists, indent=4))
        artists = get_artists.get("similarartists", {}).get("artist", [])
        cache_similar_artists[artist] = artists
    artists = cache_similar_artists[artist]
    if artists:
        similar_artist = random.choice(artists).get("name")
        name, duration = get_artist_random_top_track(similar_artist)
        return name, similar_artist, duration
    else:
        return "", "", 0

def get_tracks_from_tag(tag, seed_artist=None):
    if tag not in cache_tracks_from_tag:
        get_similar_songs = get_lastfm(
            "tag.getTopTracks",
            tag=tag,
            limit=300
        )
        tracks = get_similar_songs.get("tracks", {}).get("track",[])
        cache_tracks_from_tag[tag] = tracks

    tracks = cache_tracks_from_tag[tag]

    if seed_artist:
        seed_norm = seed_artist.strip().lower()
        tracks = [
            t for t in tracks
            if t.get("artist", {}).get("name", "").strip().lower() != seed_norm
        ]

    if tracks:
        track = (random.choice(tracks))
        track_name = track.get("name", "")
        artist = track.get("artist", {}).get("name", "")

        get_info = get_lastfm(
            "track.getInfo",
            artist=artist,
            track=track_name
        )
        duration_ms = int(get_info.get("track", {}).get("duration", 0))
        duration = duration_ms / 60000

        return track_name, artist, duration
    else:
        return None

def get_artist_random_top_track(artist):
    if artist not in cache_artist_top_tracks:
        get_track = get_lastfm(
                "artist.getTopTracks",
                artist=artist,
                limit=200
            )
        tracks = get_track.get("toptracks", {}).get("track", [])
        cache_artist_top_tracks[artist] = tracks

    tracks = cache_artist_top_tracks[artist]
    if not tracks:
        return "", 0
    random_track = random.choice(tracks)
    
    name = random_track.get("name")

    # get the duration
    get_info = get_lastfm(
        "track.getInfo",
        artist=artist,
        track=name
    )
    duration_ms = int(get_info.get("track", {}).get("duration", 0))
    duration = duration_ms / 60000

    if duration > 0:
        return name, duration
    else:
        return "", 0
    
def fetch_similar_artists(artist):
    # get their own songs OR from similar artists OR get top songs from associated tags
    
    randomize = random.choices([1,2], weights=[0.3,0.7], k=1)[0]
    # get similar artists
    if randomize == 1:
        name, artist_name, duration = get_similar_artists(artist)
        if (name and duration): 
                return ({
                    "Track Name" : name,
                    "Artist Name" : artist_name,
                    "Duration" : duration
                    })
        
    # get a tag and get top songs from associated tags
    randomize = random.choices([1,2], weights=[0.7,0.3], k=1)[0]
    if randomize == 1:
        if artist not in cache_similar_tags:
            get_similar_tags = get_lastfm(
                "artist.getTopTags",
                artist=artist
            )
            cache_similar_tags[artist] = get_similar_tags
        
        res = cache_similar_tags[artist].get("toptags", {}).get("tag", [])
        if res:
            tags = res[:1] # choose the top 2 tags, which are most relevant
            tag = (random.choice(tags)).get("name", "")
            # getting top 200 songs under that tag
            res = get_tracks_from_tag(tag, artist)
            if res:
                track_name, artist, duration = res
                return ({
                    "Track Name" : track_name,
                    "Artist Name" : artist,
                    "Duration" : duration
                })

    # get their own songs
    name, duration = get_artist_random_top_track(artist)
    if (name and duration): 
        return ({
            "Track Name" : name,
            "Artist Name" : artist,
            "Duration" : duration
            })
    else:
        return None

def fetch_similar_track(track, artist):
    global invalid_tracks
    # choose similar track OR get a top song OR get a top track from an associated tag
    randomize = random.choices([1,2], weights=[0.5, 0.5], k=1)[0]
    duration = 0
    pair = (track, artist)

    # choose a similar track
    if randomize == 1 and track not in invalid_tracks:
        # check if in the cache
        if pair not in cache_similar_tracks:
            get_track = get_lastfm(
                "track.getSimilar",
                artist=artist,
                track=track,
                limit=100
            )
            similar_tracks = get_track.get("similartracks", {}).get("track", [])
            cache_similar_tracks[pair] = similar_tracks 

        similar_tracks = cache_similar_tracks[pair]
        if similar_tracks:
            similar_track = random.choice(similar_tracks) # randomly choose one
            name = similar_track.get("name")
            similar_artist = similar_track.get("artist", {}).get("name")
            duration_secs = int(similar_track.get("duration", 0)) # stored as secs
            duration = duration_secs / 60 # convert to minutes
            return ({
                "Track Name" : name,
                "Artist Name" : similar_artist,
                "Duration" : duration
            })
            

    # fallback from no tracks found OR alternative 
    if (track not in invalid_tracks):
        if pair not in cache_top_tags:
            get_similar_tags = get_lastfm(
                "track.getTopTags",
                track=track,
                artist=artist
            )
            tags = get_similar_tags.get("toptags", {}).get("tag", [])
            if tags:
                tags = tags[:1] # choose the top 2 tags, which are most relevant
                tag = (random.choice(tags)).get("name", "")
                # getting top 200 songs under that tag
                res = get_tracks_from_tag(tag, artist)

                if res:
                    track_name, artist, duration = res
                    if artist and duration:
                        return ({
                            "Track Name" : track_name,
                            "Artist Name" : artist,
                            "Duration" : duration
                        })
    
    # no info about the song
    # maybe recommend the user should be more broad with their tags, so it defaulted to getting artist's songs
    randomize = random.choices([1,2], weights=[0.5, 0.5], k=1)[0]
    if randomize == 1:
        res = get_artist_random_top_track(artist)
        invalid_tracks.append(track)
        if res: 
            name, duration = res
            return ({
                "Track Name" : name,
                "Artist Name" : artist,
                "Duration" : duration
                })
        else:
            return None
    else: 
        name, artist_name, duration = get_similar_artists(artist)
        if (name and duration): 
                return ({
                    "Track Name" : name,
                    "Artist Name" : artist_name,
                    "Duration" : duration
                    })
        else:
            return None

def fetch_similar_moods(mood):
    global invalid_tags
    randomize = random.choice([1,2])

    if randomize == 1 and mood not in invalid_tags:
    # get top tracks with that tag
        res = get_tracks_from_tag(mood)
        if res:
            track_name, artist, duration = res
            if artist and duration:
                return ({
                    "Track Name" : track_name,
                    "Artist Name" : artist,
                    "Duration" : duration
                })
        else:
            invalid_tags.append(mood)

    # OR get top artists and one of their songs
    if mood not in cache_artists_from_tag and mood not in invalid_tags:
        get_artists = get_lastfm(
            "tag.getTopArtists",
            tag=mood,
            limit=50
        )
        cache_artists_from_tag[mood] = get_artists

    res = cache_artists_from_tag[mood]
    artists = res.get("topartists", "").get("artist", [])
    if artists:
        splice_artists = artists[10:] # get some of the lesser known artists
        artist = random.choice(splice_artists)
        artist_name = artist.get("name", "")
        name, duration = get_artist_random_top_track(artist_name)
        if (name, duration):
            return ({
                "Track Name" : name,
                "Artist Name" : artist_name,
                "Duration" : duration
                })
    else: 
        invalid_tags.append(mood)

    # if invalid tag, default to lofi
    res = get_tracks_from_tag("lofi")
    if res:
        track_name, artist, duration = res
        if artist and duration:
            return ({
                "Track Name" : track_name,
                "Artist Name" : artist,
                "Duration" : duration
            })

def build_playlist_from_track_tags(study_playlist, study_tracks, duration):
    store_duration = study_playlist.duration
    study_playlist.duration = 0
    while (study_playlist.duration < duration):
        # randomly select one track to get similar tracks from
        track = random.choice(study_tracks)
        track_name = track["Track Name"]
        artist_name = track["Artist Name"]

        new_track = fetch_similar_track(track_name, artist_name)

        if new_track in study_playlist.tracks:
            continue

        if new_track and (new_track["Duration"] != 0):
            # convert duration to string
            track_duration = new_track["Duration"]
            duration_minutes = int(track_duration)
            duration_seconds = int(round((track_duration - duration_minutes) * 60))

            if duration_seconds == 60:
                duration_minutes += 1
                duration_seconds = 0

            duration_string = f"{duration_minutes}:{duration_seconds:02d}"
            new_track["Duration String"] = duration_string

            study_playlist.tracks.append(new_track)
            study_playlist.duration += new_track["Duration"]

    study_playlist.duration += store_duration
    
def build_playlist_from_artist_tags(study_playlist, study_artists, duration):
    count_artists = Counter()
    store_duration = study_playlist.duration
    # reset the duration temporarily because it already has duration from before
    study_playlist.duration = 0
    while (study_playlist.duration < duration):
        artist = random.choice(study_artists)
        new_track = fetch_similar_artists(artist)
        if not new_track:
            continue
        if new_track in study_playlist.tracks:
            continue

        if count_artists[new_track.get("Artist Name")] >= MAX_PER_ARTIST:
            continue

        if new_track and (new_track["Duration"] != 0):
            # convert duration to string
            track_duration = new_track["Duration"]
            duration_minutes = int(track_duration)
            duration_seconds = int(round((track_duration - duration_minutes) * 60))

            if duration_seconds == 60:
                duration_minutes += 1
                duration_seconds = 0

            duration_string = f"{duration_minutes}:{duration_seconds:02d}"
            new_track["Duration String"] = duration_string

            study_playlist.tracks.append(new_track)
            study_playlist.duration += new_track["Duration"]
            count_artists[new_track.get("Artist Name")] += 1
    
    # restore the duration
    study_playlist.duration += store_duration
    # print(json.dumps(study_playlist.tracks, indent=4, ensure_ascii=False))
    # print (study_playlist.duration)
    
def build_playlist_from_mood_tags(study_playlist, study_moods, duration):
    count_artists = Counter()
    store_duration = study_playlist.duration
    # reset the duration temporarily because it already has duration from before
    study_playlist.duration = 0
    while (study_playlist.duration < duration):
        mood = random.choice(study_moods)
        new_track = fetch_similar_moods(mood)
        
        if not new_track:
            continue
        if new_track in study_playlist.tracks:
            continue

        if count_artists[new_track.get("Artist Name")] >= MAX_PER_ARTIST:
            continue

        if new_track and (new_track["Duration"] != 0):
            # convert duration to string
            track_duration = new_track["Duration"]
            duration_minutes = int(track_duration)
            duration_seconds = int(round((track_duration - duration_minutes) * 60))

            if duration_seconds == 60:
                duration_minutes += 1
                duration_seconds = 0

            duration_string = f"{duration_minutes}:{duration_seconds:02d}"
            new_track["Duration String"] = duration_string

            study_playlist.tracks.append(new_track)
            study_playlist.duration += new_track["Duration"]
            count_artists[new_track.get("Artist Name")] += 1

    # print(json.dumps(study_playlist.tracks, indent=4, ensure_ascii=False))
    # restore the duration
    study_playlist.duration += store_duration

def build_one_session(
        final_playlist,
        artists, tracks, moods,
        session_length,
        default_mood
):
    if session_length <= 0:
        return
    
    buckets = 0
    if artists:
        buckets += 1
    if tracks:
        buckets += 1
    if moods:
        buckets += 1
    
    study_length_per_available_tag = (session_length / buckets) if buckets > 0 else 0

    if study_length_per_available_tag == 0:
        moods.append("lofi")
        study_length_per_available_tag = session_length

    if study_length_per_available_tag:
        if tracks:
            build_playlist_from_track_tags(final_playlist, tracks, study_length_per_available_tag)
        if artists:
            build_playlist_from_artist_tags(final_playlist, artists, study_length_per_available_tag)
        if moods:
            build_playlist_from_mood_tags(final_playlist, moods, study_length_per_available_tag)

def build_pomodoro_playlist(
        final_playlist,
        study_artists, study_tracks, study_moods,
        break_artists, break_tracks, break_moods,
        study_length,
        break_length,
        total_playlist_length
):
    cycles = max(1, int(total_playlist_length / (study_length + break_length) or 1))

    # divide into "sessions"
    # add one session at a time
    for i in range(cycles):
        if final_playlist.duration < total_playlist_length:
            session_minutes = min(study_length, total_playlist_length - final_playlist.duration)
            build_one_session(
                final_playlist,
                study_artists, study_tracks, study_moods,
                session_minutes,
                default_mood="lofi"
            )
        
        if final_playlist.duration < total_playlist_length:
            session_minutes = min(break_length, total_playlist_length - final_playlist.duration)
            build_one_session(
                final_playlist,
                break_artists, break_tracks, break_moods,
                session_minutes,
                default_mood="lofi"
            )