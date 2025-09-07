from dotenv import load_dotenv
import os
import json
import spotipy
from spotipy.oauth2 import SpotifyOAuth
from flask import Flask, render_template, redirect, request, session, url_for
from utils.tags_utils import categorize_tags, split_buckets, find_track
from utils.render_utils import get_user_info
from utils.playlist_utils import CustomPlaylist, build_playlist_from_track_tags, build_playlist_from_artist_tags, build_playlist_from_mood_tags, build_pomodoro_playlist

app = Flask(__name__)
playlist_name = None
final_playlist = CustomPlaylist()

# load the variables from .env into the environment
load_dotenv()
client_id = os.getenv("CLIENT_ID")
client_secret = os.getenv("CLIENT_SECRET")
secret_key = os.getenv("SECRET_KEY")

app.secret_key = secret_key

API_BASE = 'https://accounts.spotify.com'
SCOPE = "user-read-recently-played user-read-private playlist-modify-public playlist-modify-private"

# sp = spotipy.Spotify(auth_manager=SpotifyOAuth(scope=scope))
# this is only good if you can pause execution
# but websites can't pause execution and must redirect you to a link/html, so it gets the url 

def create_spoauth():
    sp_oauth = SpotifyOAuth(
        client_id=client_id, 
        client_secret=client_secret, 
        scope=SCOPE, 
        redirect_uri="http://127.0.0.1:3000/callback",
        show_dialog="true")
    return sp_oauth

def get_sp():
    toke = session["toke"]
    if not toke:
        return None
    return spotipy.Spotify(auth=toke["access_token"]) # trade in the token for access to user info

def render_home(error):
    sp = get_sp()
    if not sp:
        return redirect(url_for("index"))
    username, user_id, profile_pic = get_user_info(sp)
    user = {"id": user_id, "username": username, "profile pic": profile_pic}
    session["user"] = user
    # return me.get('display_name')
    return render_template(
        'home.html',
        name = username,
        profile_pic = profile_pic,
        error = error
    )

@app.route("/")
def index():
    return render_template('index.html')

@app.route("/login")
def login():
    return redirect(create_spoauth().get_authorize_url())

@app.route("/callback")
def callback():
    session.clear()
    code = request.args.get('code')
    toke = create_spoauth().get_access_token(code)
    session["toke"] = toke
    return redirect(url_for("home"))

@app.route("/home")
def home():
    return render_home(error=None)

@app.route("/generate", methods=["POST"])
def generate_playlist():
    global playlist_name
    sp = get_sp()

    # parse_break_tags = json.loads(get_break_tags)(request.form.to_dict())
    # tagify stores them as a list of dicts, "value" : "song name"
    playlist_name = request.form.get("playlistName", "").strip()
    form_playlist_hours = int(request.form.get("playlistHours") or 0)
    form_playlist_mins = int(request.form.get("playlistMins") or 0)
    form_study_hours = int(request.form.get("studyHours") or 0)
    form_study_mins = int(request.form.get("studyMins") or 0)
    form_break_hours = int(request.form.get("breakHours") or 0)
    form_break_mins = int(request.form.get("breakMins") or 0)
    get_study_tags = request.form.get("study-tags", "")

    # convert all times to minutes
    total_playlist_length = (form_playlist_hours * 60) + form_playlist_mins
    study_length = ((form_study_hours * 60) + form_study_mins)
    break_length = ((form_break_hours * 60) + form_break_mins)

    error = None
    if (total_playlist_length < study_length + break_length):
        error = "Invalid duration lengths! Study + break duration must not exceed total playlist duration"
    if (total_playlist_length <= 0):
        error = "Please enter a total playlist duration"
    if (study_length <= 0):
        error = "Please enter a total study duration"
    
    if error:
        return render_home(error)

    if get_study_tags:
        parse_study_tags = json.loads(get_study_tags) # turns this string that looks like JSON into a list
    else:
        parse_study_tags = ""
    get_break_tags = request.form.get("break-tags", "")
    if get_break_tags:
        parse_break_tags = json.loads(get_break_tags)
    else:
        parse_break_tags = ""
    
    # parse out the tags into lists
    study_tags = []
    for tag in parse_study_tags:
        study_tags.append(tag["value"]) # study_tags += tag["value"] adds it one char at a time because it's iterable

    break_tags = []
    for tag in parse_break_tags:
        break_tags.append(tag["value"]) 

    # sort study tags
    study_artists, study_tracks, study_moods, break_artists, break_tracks, break_moods = [], [], [], [], [], []
    if (study_tags):
        study_artists, study_tracks, study_moods = categorize_tags(study_tags, sp)
    if (break_tags):
        break_artists, break_tracks, break_moods = categorize_tags(break_tags, sp)

    # build spotify playlist

    build_pomodoro_playlist(
        final_playlist,
        study_artists, study_tracks, study_moods,
        break_artists, break_tracks, break_moods,
        study_length,
        break_length,
        total_playlist_length
    )

    # print("final playlist: ")
    # print(json.dumps(final_playlist.tracks, indent=4))
    print(final_playlist.duration)

    username = session.get("user", {}).get("username", "")
    profile_pic = session.get("user", {}).get("profile pic", "")
    
    return render_template('results.html', 
        tracks = final_playlist.tracks, 
        playlist_name = playlist_name,
        name = username,
        profile_pic = profile_pic,
        successful_save = 0
    )

    # below are test tracks when you need to update the "generated playlists" page without waiting for loads every time
    """
    tracks = [
        {"Track Name" : "Castle in Hollywood", "Artist Name" : "Laufey", "Duration" : 2.33},
        {"Track Name" : "Valentine", "Artist Name" : "Laufey", "Duration" : 3.5},
        {"Track Name" : "betty", "Artist Name" : "Taylor Swift", "Duration" : 4.55},
        {"Track Name" : "Castle in Hollywood", "Artist Name" : "Laufey", "Duration" : 2.33},
        {"Track Name" : "Valentine", "Artist Name" : "Laufey", "Duration" : 3.5},
        {"Track Name" : "betty", "Artist Name" : "Taylor Swift", "Duration" : 4.55},
        {"Track Name" : "Castle in Hollywood", "Artist Name" : "Laufey", "Duration" : 2.33},
        {"Track Name" : "Valentine", "Artist Name" : "Laufey", "Duration" : 3.5},
        {"Track Name" : "betty", "Artist Name" : "Taylor Swift", "Duration" : 4.55},
        {"Track Name" : "Castle in Hollywood", "Artist Name" : "Laufey", "Duration" : 2.33},
        {"Track Name" : "Valentine", "Artist Name" : "Laufey", "Duration" : 3.5},
        {"Track Name" : "betty", "Artist Name" : "Taylor Swift", "Duration" : 4.55},
        {"Track Name" : "Castle in Hollywood", "Artist Name" : "Laufey", "Duration" : 2.33},
        {"Track Name" : "Valentine", "Artist Name" : "Laufey", "Duration" : 3.5},
        {"Track Name" : "betty", "Artist Name" : "Taylor Swift", "Duration" : 4.55},
        {"Track Name" : "Castle in Hollywood", "Artist Name" : "Laufey", "Duration" : 2.33},
        {"Track Name" : "Valentine", "Artist Name" : "Laufey", "Duration" : 3.5},
        {"Track Name" : "betty", "Artist Name" : "Taylor Swift", "Duration" : 4.55},
        {"Track Name" : "Castle in Hollywood", "Artist Name" : "Laufey", "Duration" : 2.33},
        {"Track Name" : "Valentine", "Artist Name" : "Laufey", "Duration" : 3.5},
        {"Track Name" : "betty", "Artist Name" : "Taylor Swift", "Duration" : 4.55},
        {"Track Name" : "Castle in Hollywood", "Artist Name" : "Laufey", "Duration" : 2.33},
        {"Track Name" : "Valentine", "Artist Name" : "Laufey", "Duration" : 3.5},
        {"Track Name" : "betty", "Artist Name" : "Taylor Swift", "Duration" : 4.55},
        {"Track Name" : "Castle in Hollywood", "Artist Name" : "Laufey", "Duration" : 2.33},
        {"Track Name" : "Valentine", "Artist Name" : "Laufey", "Duration" : 3.5},
        {"Track Name" : "betty", "Artist Name" : "Taylor Swift", "Duration" : 4.55}
    ]

    return render_template('results.html', 
        tracks = tracks, 
        playlist_name = "My Wonderful Playlist",
        name = username,
        profile_pic = profile_pic
    )
"""

@app.route("/save", methods=["POST"])
def save_playlist():
    sp = get_sp()

    user_id = session.get("user", {}).get("id", "")

    playlist = sp.user_playlist_create(user_id, playlist_name, public=False)
    playlist_id = playlist.get("id", "")

    track_uris = []
    for t in final_playlist.tracks:
        track = t["Track Name"]
        artist = t["Artist Name"]
        uri = find_track(sp, track, artist)
        if uri:
            track_uris.append(uri)
    
    sp.playlist_add_items(playlist_id, track_uris)
    
    username = session.get("user", {}).get("username", "")
    profile_pic = session.get("user", {}).get("profile pic", "")
    
    return render_template('results.html', 
        tracks = final_playlist.tracks, 
        playlist_name = playlist_name,
        name = username,
        profile_pic = profile_pic,
        successful_save = 1
    )