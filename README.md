# Central News and Updates

**Live website: https://sharmashauryashaw.github.io/central-news-and-updates/**

A daily briefing dashboard: ten stories each on India, the world, business, and tech (cybersecurity and AI first), plus an interactive section on Indian shares.

## What it does

- **News**: 40 stories a day, each with a summary, a note on why it matters, and a link to the source. Search, topic filters and saved stories.
- **Markets**: index charts, a heat map of about 80 large NSE shares sized by value traded, a fixed 15-share watchlist with candle charts, moving averages and RSI, and a risk and return plot.
- **Cybersecurity companies**: twelve listed Indian firms, with the same charts, plus how easily each one trades and what to be careful about. A fixed rule ranks a top five at every close (3-month return, trend, steadiness, 1-month return and ease of trading), and the page shows how that rule would have done against the Nifty 50. `python3 scripts/cyber_top5.py` prints the ranking. Edit `CYBER` in `scripts/fetch_market.py` to change the companies.
- **Daily top 10**: a rule ranks shares on 3-month return (30%), 1-month return (25%), trend (20%), volume surge (15%) and the day's move (10%). A 60-session back-test compares it with the Nifty 50, whether or not the result is flattering.

## How it works

| File | Job |
|---|---|
| `site/index.html` | The whole interface: plain HTML, CSS and JavaScript, with charts drawn in SVG and no libraries |
| `site/market.js` | Price data, written by `scripts/fetch_market.py` (Yahoo Finance) |
| `site/news.js` | The day's stories |
| `site/img/`, `site/photos.js` | Freely licensed photos from Wikimedia Commons, with credits |
| `scripts/find_photos.py` | Finds free photos for new stories and adds them, with licence, host and size limits |
| `scripts/fetch_photos.py` | Downloads and resizes the photos listed in `data/photo_picks.json` |
| `scripts/fetch_headlines.py` | Collects headlines from public RSS feeds |
| `scripts/read_articles.py` | Prints article openings for fact-checking |
| `scripts/check_news.py` | Checks the edition before it goes out |
| `scripts/serve.py` | Local copy with prices refreshed every 5 minutes |

Claude chooses and writes the stories from the collected headlines at 9 am and 9 pm. Prices update at the same times, and every hour on weekdays while the NSE is open.

The public website is hosted on GitHub Pages. `.github/workflows/pages.yml` checks the edition, fetches fresh prices and publishes `site/`. It runs on every upload and hourly on weekdays in market hours; GitHub can start scheduled runs late.

## Photos

Each news update looks for a fitting photo for every story, reusing the library first and adding new ones from Wikimedia Commons when needed. The choice is stored as `img` in `news.js`. Stories without one get a photo by matching its title and tag against the `RULES` and `TECH` lists in `site/index.html`. Technology stories that match nothing get a general AI or cybersecurity photo. A photo appears once per page; a story with no match gets a text card. To force one, add `"img": "port"` (a file name in `site/img` without `.jpg`) to the story in `news.js`. Photos illustrate the topic and do not show the event.

## Run the live copy

    python3 scripts/serve.py

Then open http://localhost:8765. It needs Python 3 and nothing else.

To change the watchlist, edit `WATCH` at the top of `scripts/fetch_market.py`.

## Credits

Photos come from Wikimedia Commons under the licences listed at the foot of the website and in `site/photos.js`; they keep those licences. Story summaries are written for this project and link to the original reporting. Prices come from Yahoo Finance.

## Limits

Prices may be delayed. The back-test leaves out costs and uses today's large shares, which flatters the past slightly. The stock lists are for learning and are not investment advice.
