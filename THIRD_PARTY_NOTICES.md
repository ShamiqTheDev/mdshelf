# Third-party notices

mdshelf bundles these files unmodified in `src/mdshelf/static/vendor/` so it works offline.
Full licence texts are in [`licenses/`](licenses/).

| Component | Version | Licence | File |
|---|---|---|---|
| [marked](https://github.com/markedjs/marked) | 12.0.2 | MIT | `marked-12.0.2.min.js` |
| [mermaid](https://github.com/mermaid-js/mermaid) | 10.9.1 | MIT | `mermaid-10.9.1.min.js` |
| [Inter](https://github.com/rsms/inter) (variable, latin subset) | via `@fontsource-variable/inter` 5.0.19 | SIL OFL 1.1 | `inter-latin-wght-normal.woff2` |
| [JetBrains Mono](https://github.com/JetBrains/JetBrainsMono) (variable, latin subset) | via `@fontsource-variable/jetbrains-mono` 5.0.19 | SIL OFL 1.1 | `jetbrains-mono-latin-wght-normal.woff2` |

To upgrade a script: `npm pack <name>@<version>`, check the integrity against
`npm view <name>@<version> dist.integrity`, copy the file in under a new versioned name, update the
`<script>` tag in `src/mdshelf/static/index.html`, and update this table.
