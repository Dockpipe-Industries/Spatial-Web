# Spatial-Web

Spatial-Web owns spatial content discovery, composition, projection, and the
standalone Spatial Browser shell. The ordinary browser implementation lives in
PipeBrowser and is consumed only as an installed binary SDK.

- Required: PipeBrowser 0.2.0, CMake package `PipeBrowser`, target `PipeBrowser::Browser`.
- `SpatialWebComposition` 0.1.0 exports `SpatialWeb::Composition`.
- `SpatialWebProjection` 0.1.0 exports `SpatialWeb::Projection`.
- `spatial-web` builds the ordinary and spatial browser shell.

Supply the installed PipeBrowser and Qt 6.10.3 prefixes through `CMAKE_PREFIX_PATH`.
Composition additionally requires SpatialPipe 0.1.0; projection requires
SpatialPipeScene 0.1.0 and its ForgePipe dependency. Use the retained pinned
Dockpipe CLI with `--workflow-file workflows/build/config.yml` or
`--workflow-file workflows/test/config.yml`. An ordinary shell build sets
`-DSPATIAL_WEB_BUILD_COMPOSITION=OFF -DSPATIAL_WEB_BUILD_PROJECTION=OFF`.
`SPATIAL_WEB_VARIANT=browser` selects this shell-only workflow test mode; Browser
unit tests and Browser SDK publication belong to PipeBrowser.

The composition and projection SDKs remain independently installable CMake
packages. Their installed consumer proof resolves PipeBrowser from the installed
prefix, including after the Spatial-Web SDK is relocated. Legacy
`SpatialWeb/Browser/...` includes remain part of the PipeBrowser compatibility
contract; no browser implementation is retained here.

Release gate: `release/pipebrowser.lock.json` is intentionally absent until the
PipeBrowser native release completes. The browser entry is likewise absent from
`release/projection-dependencies.lock.json`. Native and Projection CI admission
report the missing published identity and skip qualification; release remains
blocked. Commit the actual archive URL, checksum and owning source revision after
publication, then qualify the installed consumer matrix before landing this PR.
The native release tag and platform archive names must match the matrix exactly.
Projection must bind the same Linux URL, checksum and source as that matrix. Both
consumer paths verify SHA-256 and GitHub publisher attestation for the exact source,
`browser-sdk.yml` workflow and `refs/heads/dev` before extraction. Malformed locks
fail admission; only the deliberately missing browser release is pending.
Local prefixes establish local compatibility only. No pending identity can be
published by the Projection release workflow.

Native, cross-platform, and hosted qualification remain separate from local
builds and offscreen tests. The extracted Flatpak Browser producer belongs to
PipeBrowser and is not a substitute for this native Qt 6.10.3 consumer contract.
See [composition boundaries](docs/composition-boundary.md), LICENSE, NOTICE, and
retained extraction provenance.
