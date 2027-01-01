<script setup>
import { withBase } from 'vitepress'
import { data } from './schema/index.data'
</script>

# Releases

A release is a TIGER/Line year, with a Hugging Face dataset of its own, such as
[TIGER2026](https://huggingface.co/datasets/hoja4090/TIGER2026). We check the Census Bureau's files every day and rebuild
a file in place when it is reissued. "Census files dated" shows the newest source file in each one.

<table>
<thead><tr><th>Year</th><th>Dataset</th><th>Files</th><th>Rows</th><th>Census files dated</th><th>Built</th></tr></thead>
<tbody>
<tr v-for="d in data.all" :key="d.year + d.layer">
<td>{{ d.year }}</td><td><a :href="withBase(`/schema/tiger/${d.layer}`)">{{ d.title }}</a></td><td>{{ d.files }}</td><td>{{ d.rows }}</td><td>{{ d.source }}</td><td>{{ d.built }}</td>
</tr>
</tbody>
</table>
