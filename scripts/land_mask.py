"""Rasterize the Natural Earth 1:110m land polygons into a one-degree occupancy mask."""
import base64
import json
from pathlib import Path
import sys

# Input: nvkelso/natural-earth-vector, geojson/ne_110m_land.geojson (public domain)
def encode(features):
    mask = bytearray(180*360//8)
    for feature in features:
        assert feature['geometry']['type']=='Polygon'
        rings=feature['geometry']['coordinates']
        for j in range(180):
            y=j-89.5
            xs=sorted(a+(y-b)*(c-a)/(d-b) for ring in rings
                      for (a,b),(c,d) in zip(ring,ring[1:]) if (b>y)!=(d>y))
            for x0,x1 in zip(xs[::2],xs[1::2]):
                for i in range(360):
                    if x0<=i-179.5<x1:
                        bit=j*360+i
                        mask[bit//8] |= 1<<(bit%8)
    return base64.b64encode(mask).decode()


if __name__=='__main__':
    print(encode(json.loads(Path(sys.argv[1]).read_text())['features']))
