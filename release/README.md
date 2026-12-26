# Spatial-Web SDK release

Spatial-Web publishes composition/projection artifacts only. Browser native and
Flatpak artifact producers live in PipeBrowser.

Projection admission requires the exact published PipeBrowser 0.2.0 identity in
`projection-dependencies.lock.json`. Its missing browser entry intentionally blocks
release. `pipebrowser.lock.json` is absent until native SDK publication succeeds;
the consumer matrix reports that gate and skips native qualification.
The existing SpatialPipe, Scene and ForgePipe pins remain unchanged. Once admitted,
`candidate.yml` fetches all checksum-pinned binary SDKs and runs the test workflow,
including installed and relocated consumer proof, before explicit publication.
No local build constitutes hosted or native interaction qualification.
