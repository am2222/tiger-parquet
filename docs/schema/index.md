<script setup>
import { withBase } from 'vitepress'
import { data } from './index.data'
</script>

# Schema Reference

Every dataset keeps the Census Bureau's columns: same names, same types, same values. Two columns are ours.

| Name | Type | Description |
|---|---|---|
| `geometry` | GEOMETRY | The shape, in NAD83 (EPSG:4269), longitude before latitude. |
| `bbox` | STRUCT (xmin, ymin, xmax, ymax) | The shape's bounding box, in degrees. Filter on it to read only the part of a file you need. |

Codes such as FIPS are text, so `01` keeps its zero.

## TIGER/Line

<table>
<thead><tr><th>Dataset</th><th>Description</th><th>Rows</th><th>Size</th></tr></thead>
<tbody>
<tr v-for="d in data.latest" :key="d.layer">
<td><a :href="withBase(`/schema/${d.product}/${d.layer}`)">{{ d.title }}</a></td><td>{{ d.description }}</td><td>{{ d.rows }}</td><td>{{ d.size }}</td>
</tr>
</tbody>
</table>
