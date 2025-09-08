## Custom Spotify Playlist Generator
Web app that allows you to personalize a spotify playlist with tags (artists, tracks, and genres).

### Features
- Refine playlist with user-input tags
- Generate with a Pomodoro study cycle. User may customize their study and break songs, and the algorithm will automatically build a playlist alternating cycles
- Control playlist length with hours and minutes
- Add generated playlist directly to Spotify account

### Built With
- Backend: Python (Flask)
- APIs: Spotify (Spotipy) and Last.fm 
- Frontend: HTML, CSS, Tagify
- Design: Fully designed myself in Canva

### Installation and Usage
1. Create a virtual Python environment
```
python3 -m venv myenv
source myenv/bin/activate
```
2. Clone the repository
```
git clone https://github.com/Jordanjt4/Custom-Playlist-Generator-Spotify.git
```
Then cd into the folder

3. Install dependencies.
```
pip install python-dotenv spotipy flask
```

4. Create a .env folder in the main environment. You must have Spotify and Last.fm API keys.

```
CLIENT_ID= your_spotify_client_id
CLIENT_SECRET= your_spotify_secret
SECRET_KEY= your_flask_secret_key

API_KEY= your_last-fm_key
API_SECRET= your_last-fm_secret
```
You may generate a custom Flask secret key with:
```
os.urandom(12).hex()
```

5. Run the app.
```
export FLASK_APP=main.py
export FLASK_RUN_PORT=3000
flask run
```
