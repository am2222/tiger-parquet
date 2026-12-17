import { BASE, cell, latest, size } from '../../.vitepress/datasets'

export default {
  watch: ['../../metadata/**/*.json'],
  paths: () => latest.filter((d) => d.product === 'tiger').map((d) => ({
    params: { layer: d.layer, title: d.title },
    content: `${d.description}

| | |
|---|---|
| Year | ${d.year} |
| Rows | ${d.rows.toLocaleString('en-US')} |
| Size | ${size(d.bytes)} |
| Identifier | \`${d.id}\` |
| Census source | [${d.sources.length === 1 ? d.sources[0].name : `${d.sources.length} files`}](${d.sources[0].url.replace(/[^/]+$/, '')}) |

## Data access

\`\`\`text
${BASE}/${d.key}
\`\`\`

\`\`\`sql
LOAD spatial;

SELECT ${d.id}, geometry
FROM '${BASE}/${d.key}'
WHERE bbox.xmin <= -90.05 AND bbox.xmax >= -90.35   -- Jackson, Mississippi
  AND bbox.ymin <= 32.45 AND bbox.ymax >= 32.20;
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
