<script setup>
import { withBase } from 'vitepress'
import { data } from './index.data'
</script>

# Schema Reference

Every dataset keeps the Census Bureau's columns: same names, same types, same values. We add one, `bbox`, and the
shape is in `geometry`.

| Name | Type | Description |
|---|---|---|
| `geometry` | GEOMETRY | The shape, in NAD83 (EPSG:4269), longitude before latitude. |
| `bbox` | STRUCT (xmin, ymin, xmax, ymax) | The shape's bounding box, in degrees. Filter on it to read only the part of a file you need. |

Codes such as FIPS are text, so `01` keeps its zero. Tables without shapes, such as `ADDR`, have neither column.

Files are in folders named `state=28` and `county=049`. Query tools read those as two more columns, `state` and `county`.

## TIGER/Line

<table>
<thead><tr><th>Dataset</th><th>Folder</th><th>Description</th><th>Files</th><th>Rows</th><th>Size</th></tr></thead>
<tbody>
<tr v-for="d in data.latest" :key="d.layer">
<td><a :href="withBase(`/schema/tiger/${d.layer}`)">{{ d.title }}</a></td><td><code>{{ d.layer }}</code></td><td>{{ d.description }}</td><td>{{ d.files }}</td><td>{{ d.rows }}</td><td>{{ d.size }}</td>
</tr>
</tbody>
</table>
