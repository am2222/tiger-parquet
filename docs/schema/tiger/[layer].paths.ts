import { hf, https, cell, latest, size, type Dataset } from '../../.vitepress/datasets'

/** An example that reads one area only: a place on the map, a county's table, or the whole of a small file. */
function query(d: Dataset): string {
  const file = d.files[0], county = file.area.length === 5, state = file.area !== 'us'
  const from = state
    ? `read_parquet('${hf(d.year)}/${d.glob}', hive_types_autocast = false)`
    : `'${hf(d.year)}/${d.glob}'`
  const where = state ? `\nWHERE state = '${file.area.slice(0, 2)}'${county ? ` AND county = '${file.area.slice(2)}'` : ''}` : ''
  const shape = d.columns.some((c) => c.name === 'geometry') ? ', geometry' : ''
  return `SELECT ${d.key.join(', ')}${shape}\nFROM ${from}${where};`
}

export default {
  watch: ['../../metadata/**/*.json'],
  paths: () => latest.map((d) => ({
    params: { layer: d.layer, title: d.title },
    content: `${d.description}

| | |
|---|---|
| Census folder | [${d.layer}](${d.source}) |
| Year | ${d.year} |
| Files | ${d.files.length === d.expected_files ? d.expected_files : `${d.files.length} of ${d.expected_files}`} |
| Rows | ${d.rows.toLocaleString('en-US')} |
| Size | ${size(d.bytes)} |
| Identifier | ${d.key.map((k) => `\`${k}\``).join(', ')} |

## Data access

\`\`\`text
${https(d.year)}/${d.files[0].path}
\`\`\`

\`\`\`sql
LOAD spatial;

${query(d)}
\`\`\`

## Fields

| Name | Type | Description |
|---|---|---|
${d.columns.map((c) => `| \`${c.name}\` | ${cell(c.type.replace(/^GEOMETRY.*/, 'GEOMETRY').replace(/^STRUCT.*/, 'STRUCT (xmin, ymin, xmax, ymax)'))} | ${cell(c.description)} |`).join('\n')}

Definitions are the Census Bureau's own, from the metadata in each source file. \`geometry\` and \`bbox\` are described by this project.

## Example

| Column | Value |
|---|---|
${Object.entries(d.example).map(([k, v]) => `| \`${k}\` | ${v === null ? '*null*' : cell(v)} |`).join('\n')}
`,
  })),
}
