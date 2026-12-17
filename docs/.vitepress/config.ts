import { defineConfig } from 'vitepress'
import { latest } from './datasets'

export default defineConfig({
  title: 'tiger-parquet',
  description: 'US Census TIGER/Line as cloud-optimized GeoParquet',
  base: '/tiger-parquet/',
  srcExclude: ['superpowers/**', 'aws/**'],
  lastUpdated: true,
  themeConfig: {
    nav: [
      { text: 'Getting Started', link: '/getting-data/' },
      { text: 'Schema Reference', link: '/schema/' },
      { text: 'Guides', link: '/guides/tiger' },
      { text: 'Releases', link: '/releases' },
    ],
    sidebar: [
      {
        text: 'Getting Started',
        items: [
          { text: 'Quickstart', link: '/getting-data/' },
          { text: 'DuckDB', link: '/getting-data/duckdb' },
          { text: 'Python', link: '/getting-data/python' },
        ],
      },
      {
        text: 'Schema Reference',
        items: [
          { text: 'Overview', link: '/schema/' },
          { text: 'TIGER/Line', items: latest.filter((d) => d.product === 'tiger').map((d) => ({ text: d.title, link: `/schema/tiger/${d.layer}` })) },
        ],
      },
      { text: 'Guides', items: [{ text: 'TIGER/Line', link: '/guides/tiger' }] },
      { text: 'Attribution and Licensing', link: '/attribution' },
      { text: 'Releases', link: '/releases' },
      { text: 'Add a Dataset', link: '/contributing' },
    ],
    search: { provider: 'local' },
    outline: [2, 3],
    socialLinks: [{ icon: 'github', link: 'https://github.com/am2222/tiger-parquet' }],
    editLink: { pattern: 'https://github.com/am2222/tiger-parquet/edit/main/docs/:path' },
    footer: { message: 'Not an official U.S. Census Bureau product.' },
  },
})
