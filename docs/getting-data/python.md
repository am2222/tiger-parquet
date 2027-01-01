# Python

GeoPandas 1.0 or later reads the files, and uses the bounding boxes to skip what you do not ask for.

```python
import geopandas as gpd

url = (
    "https://huggingface.co/datasets/hoja4090/TIGER2026/resolve/main/TRACT/state=28/tl_2026_28_tract.parquet"
)
tracts = gpd.read_parquet(url, bbox=(-90.35, 32.20, -90.05, 32.45))
```

The result is in NAD83. For web maps, convert it with `tracts.to_crs(4326)`.
