🎴 TCG Stream Suite v5.0

A professional-grade, browser-based overlay system for TCG live streams. This suite handles score tracking, prize counts, penalty marking, and real-time card lookups with auto-scaling and word-wrap capabilities.
📁 File Structure

    controller.html: The "Master Control." Keep this open in a Chrome/Edge tab.

    scoreboard.html: The main visual bar (Names, Scores, Prizes, Round Info).

    card-viewer.html: The popup overlay for showing high-resolution card art.

    settings.html: Global configuration (Set rotation and player colors).

🚀 Setup Instructions
1. Initial Configuration

    Open settings.html in your browser.

    Select the Active Rotation Sets (e.g., Paldean Fates, Temporal Forces). This limits your search results to relevant cards.

    Choose your Player Colors (P1 Blue / P2 Red are defaults).

    Click Save Configuration.

2. OBS Setup

Add the following as Browser Sources in OBS:

    Scoreboard:

        URL: Local File -> scoreboard.html

        Width: 1200 | Height: 200

    Card Viewer:

        URL: Local File -> card-viewer.html

        URL Player append: added ?player=p1 to the end of URL for player 1, ?player=p2 for player 2

        Width: 1920 | Height: 1080 (Set to full canvas size).
        

3. Operation

    Open controller.html.

    Enter player names and records (Format: W-L-D).

    Use the Search Bar to find cards. Click a card to preview it, then click Push to Stream to show it on the card-viewer.html source.

    Click Update Scoreboard whenever you change scores or prizes.

⚡ Key Features
🏆 Smart Scoreboard

    Auto-Scaling Names: Player names will automatically shrink in font size to fit their containers.

    Word Wrap: Long names will wrap into two lines before shrinking further, ensuring maximum legibility.

    Mirrored Prize Tracks:

        P1 (Left): Fills from right to left.

        P2 (Right): Fills from left to right.

    Metallic Round Info: A high-contrast, polished metallic gradient for the center divider, supporting multi-line round titles.

⚠️ Penalty System

    The Penalties field (0–3) converts the corresponding number of prize balls into Solid Glowing Red markers.

    These markers override the "Taken" prize state to ensure judges and viewers can always see active penalties.

🃏 Integrated Card Search

    Powered by the TCGDex API.

    Fade Timers: Set cards to auto-hide after 15 or 30 seconds to avoid cluttering the stream.

    High-Res Art: Previews low-res for speed, but pushes high-res art to the stream.

🛠 Troubleshooting

    Scores aren't updating: Ensure all HTML files are in the same folder. This system uses localStorage, which requires the files to share the same "origin" (folder).

    Search is empty: Make sure you have selected at least one set in settings.html and clicked Save.

    Names look cut off: Check that your OBS Browser Source width is set to at least 1100px.
