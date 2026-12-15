# Geographic maps (D3 choropleth)

## Principle

Never hand-draw coordinates or inline GeoJSON. Always fetch real topology data.

## Data sources

| Region | URL | Projection | Object key |
|---|---|---|---|
| US states | `cdn.jsdelivr.net/npm/us-atlas@3/states-10m.json` | `d3.geoAlbersUsa()` | `.states` |
| World countries | `cdn.jsdelivr.net/npm/world-atlas@2/countries-110m.json` | `d3.geoNaturalEarth1()` | `.countries` | 
| Country subdivisions | `cdn.jsdelivr.net/npm/datamaps@0.5.10/src/js/data/{iso3}.topo.json` | Country-specific | `.{iso3}` |

Before using any topology source, `web_fetch` the URL to read the actual `id` and `properties.name` fields. Map your data to those fields — never guess field names.

## Dark mode handling

```js
const dark = matchMedia('(prefers-color-scheme: dark)').matches;
const color = d3.scaleQuantize(
  [0, 100],
  dark ? d3.schemeBlues[5].slice().reverse() : d3.schemeBlues[5]
);
```

## Implementation pattern

```html
<div id="map" style="width:100%;"></div>
<script type="module">
import * as d3 from 'https://esm.sh/d3@7';
import * as topojson from 'https://esm.sh/topojson-client@3';

const dark = matchMedia('(prefers-color-scheme: dark)').matches;
const width = 680, height = 400;

const svg = d3.select('#map')
  .append('svg')
  .attr('width', '100%')
  .attr('viewBox', `0 0 ${width} ${height}`)
  .attr('role', 'img');

svg.append('title').text('Map title');
svg.append('desc').text('Map description');

// Fetch topology — verify field names from actual data
const us = await d3.json('https://cdn.jsdelivr.net/npm/us-atlas@3/states-10m.json');
const states = topojson.feature(us, us.objects.states);

const projection = d3.geoAlbersUsa().fitSize([width, height], states);
const path = d3.geoPath(projection);

const color = d3.scaleQuantize(
  [0, 100],
  dark ? d3.schemeBlues[5].slice().reverse() : d3.schemeBlues[5]
);

svg.selectAll('path')
  .data(states.features)
  .join('path')
  .attr('d', path)
  .attr('fill', d => color(d.properties.value || 0))
  .attr('stroke', dark ? '#2a2926' : '#e8e6df')
  .attr('stroke-width', 0.5);
</script>
```

Remember to:
- Add `<title>` and `<desc>` for accessibility
- Use `fitSize()` to auto-fit the projection
- Handle `null` geometries (Albers USA drops Alaska/Hawaii if they fall outside the projection)
- Include a color scale legend (HTML, not drawn in SVG)
