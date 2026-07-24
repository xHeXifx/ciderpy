<div align="center">
<h1>ciderpy</h1>
<p>A python wrapper module for Apple Music client cider.sh</p>
</div>
 
## Installation
 
After making this project I came to realise theres already a pypi project called Cider.py so not on pypi and therefore cannot be installed via 
pip install ciderpy

Refer to Development for installation

## Docs
Docs can be found at 
https://xhexifx.github.io/ciderpy/

## Quick start
 
```python
from ciderpy import Cider
 
cider = Cider(api_key="your-app-token")
 
now = cider.now_playing
print(f"{now.name} — {now.artist_name}")
print(f"{now.current_playback_time:.0f}s / {now.duration_seconds:.0f}s")
 
cider.toggle_playback()
```
 
You can get `api_key` from Ciders **Settings > Connectivity > Manage External Application Access to Cider** menu. By default `ciderpy` connects to `http://127.0.0.1:10767`, which is where Cider's API listens.

# Quick Notes
AI was used to generate the triple string comments in this module, this is so sphinx can build the docs.
I dont usually comment code so to save myself going back and re-commenting it all its done by ai.

## Development
 
Clone the repo and install in editable mode with the dev extras (pytest, Sphinx):
 
```bash
git clone https://github.com/xHeXifx/ciderpy.git
cd ciderpy
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```
 
Cider API docs can be found at https://cider.gitbook.io/welcome-to-gitbook/docs/1.client/rpc
I believe this is a old copy but i couldnt find the orignal one i used before.
 
### Building the docs
 
Docs are built with Sphinx from the docstrings in `ciderpy/`:
 
```bash
sphinx-build -b html ciderpy/docs ciderpy/docs/_build/html
```
Then open `ciderpy/docs/_build/html/index.html` in a browser.
 
## Credits
 
[Cider!](https://cider.sh)
 
## License
 
MIT
