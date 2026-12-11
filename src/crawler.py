import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import io
import zstandard as zstd
import chess.pgn
import json

TARGET = 500

buckets = {
    "400 - 600": [],
    "600 - 800": [],
    "800 - 1000": [],
    "1000 - 1200": [],
    "1200 - 1400": [],
    "1400 - 1600": [],
    "1600 - 1800": [],
    "1800 - 2000": [],
    "2000 - 2200": []
    }

url = (
    "https://database.lichess.org/"
    )

response = requests.get(
    url,
    timeout = (15, 120)
    )

response.raise_for_status()

print("Connected to Lichess")
print("Status:", response.status_code)

soup = BeautifulSoup(response.text, "html.parser")

for a_tag in soup.find_all("a", href=True):
    link = a_tag["href"]
    if "2026-11" in link and "standard" in link and link.endswith(".pgn.zst"):
        full_url = urljoin("https://database.lichess.org/", link)
        print("Found it:", full_url)
        break
if full_url:
    def get_bucket(white_elo, black_elo):
        if 400 <= white_elo and black_elo >= 400 and 600 >= white_elo and black_elo <= 600:
            return "400 - 600"
        elif 600 <= white_elo and black_elo >= 600 and 800 >= white_elo and black_elo <= 800:
            return "600 - 800"
        elif 800 <= white_elo and black_elo >= 800 and 1000 >= white_elo and black_elo <= 1000:
            return "800 - 1000"
        elif 1000 <= white_elo and black_elo >= 1000 and 1200 >= white_elo and black_elo <= 1200:
            return "1000 - 1200"
        elif 1200 <= white_elo and black_elo >= 1200 and 1400 >= white_elo and black_elo <= 1400:
            return "1200 - 1400"
        elif 1400 <= white_elo and black_elo >= 1400 and 1600 >= white_elo and black_elo <= 1600:
            return "1400 - 1600"
        elif 1600 <= white_elo and black_elo >= 1600 and 1800 >= white_elo and black_elo <= 1800:
            return "1600 - 1800"
        elif 1800 <= white_elo and black_elo >= 1800 and 2000 >= white_elo and black_elo <= 2000:
            return "1800 - 2000"
        elif 2000 <= white_elo and black_elo >= 2000 and 2200 >= white_elo and black_elo <= 2200:
            return "2000 - 2200"
        else:
            return None    
    with requests.get(full_url, stream = True, timeout = (15, 120)) as stream_resp:
        dctx = zstd.ZstdDecompressor()
        stream_reader = dctx.stream_reader(stream_resp.raw)
        text_stream = io.TextIOWrapper(stream_reader, encoding = "utf-8")
        while any(len(games) < TARGET for games in buckets.values()):
            game = chess.pgn.read_game(text_stream)
            if game == None:
                break
            tc = game.headers.get("TimeControl", "")
            try:
                base_time = int(tc.split("+")[0])
                if base_time < 300:
                    continue
            except ValueError:
                continue
            try:
                w_elo = int(game.headers.get("WhiteElo", 0))
                b_elo = int(game.headers.get("BlackElo", 0))
            except ValueError:
                continue

            bucket = get_bucket(w_elo, b_elo)
            if bucket is not None and len(buckets[bucket]) < TARGET:
                moves = [move.uci() for move in game.mainline_moves()]
                if len(moves) >= 10:
                    buckets[bucket].append({
                        "elo_bracket": bucket,
                        "white_elo": w_elo,
                        "black_elo": b_elo,
                        "result": game.headers.get("Result"),
                        "moves": moves
                    })
                    
                    # Print live progress every 250 games saved
                    total_saved = sum(len(g) for g in buckets.values())
                    if total_saved % 250 == 0:
                        counts = {k: len(v) for k, v in buckets.items()}
                        print(f"Saved {total_saved} games | Progress: {counts}")
                
output_file = "lichess_2026_11_dataset.jsonl"
with open("lichess_2026_11_dataset.jsonl", "w", encoding = "utf-8") as f:
    for bracket_list in buckets.values():
        for match in bracket_list:
            f.write(json.dumps(match) + "\n")
            
    


