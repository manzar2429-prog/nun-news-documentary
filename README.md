# NUN NEWS Urdu documentary starter
Use the accompanying Word roadmap. Upload ONLY these starter code files to GitHub; keep production assets in your own Google Drive.
1. Open Documentary_Studio.ipynb from your GitHub repository via Google Colab.
2. Enter your GitHub username in cell 2; follow cells in order.
3. Generate and watch the 30-second synthetic test. The test patterns and tones are not documentary content.
4. Create a Drive project, fill its visuals/ and audio/ folders and replace scenes.csv with all scene rows in playback order. Optional: logo.png and music.mp3 in the project root.
5. Render a preview, then the full video. Upload separately prepared UTF-8 subtitles.srt to YouTube.
The renderer animates photos, fits video clips by cropping/looping, ignores original clip audio, adds brief fades, layers an optional logo and mixes optional music. It does not create footage, narration, subtitles or research automatically. A scene's duration is its narration clip duration rounded up to a 24 FPS frame. Do not run two renders of the same project concurrently. Cache is stored with the project; retain until final review.
Requirements: Python 3.9+ and FFmpeg/ffprobe with libx264; CPU only. No API keys.
